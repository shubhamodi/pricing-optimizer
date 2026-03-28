from typing import Optional, Any, Dict
from pydantic import BaseModel


class ErrorDetail(BaseModel):
    """Error detail information"""
    code: str
    message: str
    details: Optional[Dict[str, Any]] = None


class ErrorResponse(BaseModel):
    """Standard error response format"""
    error: ErrorDetail


class PricingError(Exception):
    """Base exception for pricing-related errors"""
    def __init__(self, code: str, message: str, details: Optional[Dict[str, Any]] = None):
        self.code = code
        self.message = message
        self.details = details
        super().__init__(message)


class ProductNotFoundError(PricingError):
    """Raised when a product SKU is not found in catalog"""
    def __init__(self, sku: str):
        super().__init__(
            code="PRODUCT_NOT_FOUND",
            message=f"Product with SKU '{sku}' not found in catalog",
            details={"sku": sku}
        )


class InvalidQuantityError(PricingError):
    """Raised when item quantity is invalid"""
    def __init__(self, sku: str, qty: int):
        super().__init__(
            code="INVALID_QUANTITY",
            message=f"Invalid quantity {qty} for SKU '{sku}'",
            details={"sku": sku, "quantity": qty}
        )


class CurrencyMismatchError(PricingError):
    """Raised when currency doesn't match product currency"""
    def __init__(self, requested_currency: str, product_currency: str):
        super().__init__(
            code="CURRENCY_MISMATCH",
            message=f"Currency mismatch: requested {requested_currency}, product uses {product_currency}",
            details={"requested": requested_currency, "product": product_currency}
        )


class InvalidPromotionError(PricingError):
    """Raised when promotion data is invalid"""
    def __init__(self, promotion_id: str, reason: str):
        super().__init__(
            code="INVALID_PROMOTION",
            message=f"Invalid promotion '{promotion_id}': {reason}",
            details={"promotion_id": promotion_id, "reason": reason}
        )


class TaxRegionNotFoundError(PricingError):
    """Raised when tax region is not supported"""
    def __init__(self, tax_region: str):
        super().__init__(
            code="TAX_REGION_NOT_FOUND",
            message=f"Tax region '{tax_region}' not supported",
            details={"tax_region": tax_region}
        )
