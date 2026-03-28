from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse
from models.domain import (
    PricingRequest, PricingResult, CartItem, Promotion,
    PercentOffPromotion, FixedOffPromotion, BXGYPromotion
)
from models.api import APIPricingRequest, APIPricingResult
from models.errors import (
    PricingError, ProductNotFoundError, InvalidQuantityError,
    CurrencyMismatchError, InvalidPromotionError, TaxRegionNotFoundError
)
from services.pricing_service import PricingService
from decimal import Decimal
import logging
import time
import os
from config.settings import settings

# Configure logging
logging.basicConfig(level=getattr(logging, settings.log_level))
logger = logging.getLogger(__name__)

# Create FastAPI app
app = FastAPI(
    title="Pricing & Promotions Optimizer",
    description="A service for pricing shopping carts with taxes and promotions",
    version="1.0.0"
)

# Initialize services
pricing_service = PricingService()

# TODO: add proper metrics collection (Prometheus, etc.)
# For now, simple request counting
request_count = 0
error_count = 0

# debug mode
debug_mode = True  # TODO: make this configurable


def convert_api_to_domain_request(api_request: APIPricingRequest) -> PricingRequest:
    """Convert API request to domain request - assignment parsing logic"""
    # Convert cart items
    items = [CartItem(sku=item.sku, qty=item.qty) for item in api_request.items]
    
    # Convert promotions - this is where the assignment gets tricky
    # assignment gives us JSON but we need to figure out the types
    promotions = []
    for api_promo in api_request.promotions:
        if api_promo.type == "percent_off":
            promo = PercentOffPromotion(
                type="percent_off",
                id=api_promo.id,
                percent=api_promo.percent,
                min_cart_total=api_promo.min_cart_total,
                exclusion_group=api_promo.exclusion_group
            )
        elif api_promo.type == "fixed_off":
            promo = FixedOffPromotion(
                type="fixed_off",
                id=api_promo.id,
                amount=api_promo.amount,
                min_cart_total=api_promo.min_cart_total,
                exclusion_group=api_promo.exclusion_group
            )
        elif api_promo.type == "bxgy":
            promo = BXGYPromotion(
                type="bxgy",
                id=api_promo.id,
                sku=api_promo.sku,
                buy=api_promo.buy,
                get=api_promo.get,
                min_cart_total=api_promo.min_cart_total,
                exclusion_group=api_promo.exclusion_group
            )
        else:
            raise InvalidPromotionError(api_promo.id, f"Unsupported promotion type: {api_promo.type}")
        
        promotions.append(promo)
    
    return PricingRequest(
        currency=api_request.currency,
        items=items,
        promotions=promotions,
        tax_region=api_request.tax_region
    )


def convert_domain_to_api_result(domain_result: PricingResult) -> APIPricingResult:
    """Convert domain result to API result"""
    discounts_applied = [
        {"id": discount.id, "amount": float(discount.amount)}
        for discount in domain_result.discounts_applied
    ]
    
    return APIPricingResult(
        currency=domain_result.currency,
        subtotal=float(domain_result.subtotal),
        discounts_applied=discounts_applied,
        tax=float(domain_result.tax),
        total=float(domain_result.total),
        explanations=domain_result.explanations
    )


@app.exception_handler(PricingError)
async def pricing_error_handler(request: Request, exc: PricingError):
    """Handle domain-specific pricing errors - assignment wants robust error handling"""
    global error_count
    error_count += 1
    
    if debug_mode:
        print(f"DEBUG: Pricing error: {exc.code} - {exc.message}")
    
    logger.warning(f"Pricing error: {exc.code} - {exc.message}")
    
    error_response = {
        "error": {
            "code": exc.code,
            "message": exc.message,
            "details": exc.details
        }
    }
    
    # Map error types to appropriate HTTP status codes
    # assignment says: input validation -> 400, unknown SKU -> 400, etc.
    if isinstance(exc, (ProductNotFoundError, InvalidQuantityError, 
                       CurrencyMismatchError, InvalidPromotionError, 
                       TaxRegionNotFoundError)):
        status_code = 400
    else:
        status_code = 400  # Default to 400 for pricing errors
    
    return JSONResponse(
        status_code=status_code,
        content=error_response
    )


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """Handle unexpected errors - assignment says no stack trace leakage"""
    global error_count
    error_count += 1
    
    if debug_mode:
        print(f"DEBUG: Unexpected error: {str(exc)}")
    
    logger.error(f"Unexpected error: {str(exc)}", exc_info=True)
    
    error_response = {
        "error": {
            "code": "INTERNAL_ERROR",
            "message": "An unexpected error occurred",
            "details": None
        }
    }
    
    return JSONResponse(
        status_code=500,
        content=error_response
    )


@app.get("/health")
async def health_check():
    """Health check endpoint - assignment wants GET /health"""
    return {
        "status": "ok",
        "timestamp": time.time(),
        "version": "1.0.0",
        "debug": settings.debug
    }


@app.get("/metrics")
async def metrics():
    """Simple metrics endpoint - TODO: implement proper metrics"""
    return {
        "requests_total": request_count,
        "errors_total": error_count,
        "error_rate": error_count / max(request_count, 1),
        "uptime": time.time()  # FIXME: should be actual uptime
    }


@app.post("/price", response_model=APIPricingResult)
async def calculate_pricing(request: APIPricingRequest):
    """
    Calculate pricing for a shopping cart with promotions and taxes.
    
    This is the main assignment endpoint. The assignment wants us to:
    1. Compute subtotal from catalog
    2. Apply selected promotions (we choose which ones to apply)
    3. Compute tax on the discounted subtotal
    
    The service will:
    1. Validate the request
    2. Calculate initial subtotal
    3. Find the optimal combination of promotions
    4. Apply promotions (respecting compatibility rules)
    5. Calculate tax based on the tax region
    6. Return the final pricing breakdown
    """
    global request_count
    request_count += 1
    
    start_time = time.time()
    
    if debug_mode:
        print(f"DEBUG: Processing pricing request for {len(request.items)} items")
        print(f"DEBUG: {len(request.promotions)} promotions, tax region: {request.tax_region}")
    
    try:
        # Basic validation - assignment wants robust error handling
        if len(request.items) > settings.max_cart_items:
            if debug_mode:
                print(f"DEBUG: Too many cart items: {len(request.items)}")
            raise InvalidPromotionError("VALIDATION", f"Too many cart items: {len(request.items)}")
        
        # Convert API request to domain request
        domain_request = convert_api_to_domain_request(request)
        
        if debug_mode:
            print(f"DEBUG: Converted to domain request")
        
        # Calculate pricing using domain service
        # this is where the assignment logic lives
        domain_result = pricing_service.calculate_pricing(domain_request)
        
        if debug_mode:
            print(f"DEBUG: Pricing calculation completed")
        
        # Convert domain result to API result
        api_result = convert_domain_to_api_result(domain_result)
        
        # Log performance metrics
        processing_time = time.time() - start_time
        
        if debug_mode:
            print(f"DEBUG: Request processed in {processing_time:.3f}s")
            print(f"DEBUG: Final total: ${api_result.total}")
        
        logger.info(f"Pricing request processed in {processing_time:.3f}s")
        
        # TODO: add proper metrics collection
        if processing_time > 1.0:  # FIXME: magic number
            logger.warning(f"Slow pricing request: {processing_time:.3f}s")
        
        return api_result
    except Exception as e:
        # This should be caught by the exception handlers above
        # but just in case, we log and re-raise
        if debug_mode:
            print(f"DEBUG: Error in pricing calculation: {str(e)}")
        logger.error(f"Error in pricing calculation: {str(e)}")
        raise


@app.on_event("startup")
async def startup_event():
    """Application startup - TODO: add health checks"""
    if debug_mode:
        print("DEBUG: Starting Pricing Service...")
    
    logger.info("Starting Pricing Service...")
    logger.info(f"Debug mode: {settings.debug}")
    logger.info(f"Max promotions: {settings.max_promotions}")
    logger.info(f"Max cart items: {settings.max_cart_items}")
    
    # TODO: add database connection check
    # TODO: add external service health checks
    # TODO: add configuration validation


@app.on_event("shutdown")
async def shutdown_event():
    """Application shutdown - TODO: add cleanup"""
    if debug_mode:
        print("DEBUG: Shutting down Pricing Service...")
    
    logger.info("Shutting down Pricing Service...")
    # TODO: close database connections
    # TODO: flush metrics
    # TODO: cleanup resources


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
