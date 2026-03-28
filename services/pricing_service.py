from typing import Dict, List
from decimal import Decimal
from models.domain import (
    PricingRequest, PricingResult, DiscountApplied, CartItem, Promotion,
    round_decimal
)
from models.errors import (
    ProductNotFoundError, InvalidQuantityError, CurrencyMismatchError,
    InvalidPromotionError, TaxRegionNotFoundError
)
from services.catalog_service import CatalogService
from services.promotion_optimizer import PromotionOptimizer
from strategies.tax_strategy import TaxStrategyFactory


class PricingService:
    """Main service - this is where the assignment logic lives"""
    
    def __init__(self):
        self.catalog_service = CatalogService()
        self.promotion_optimizer = PromotionOptimizer()
        # TODO: add caching layer
        self._cache = {}  # simple dict cache, should use Redis
        
        # debug mode (configurable)
        self.debug = False
    
    def calculate_pricing(self, request: PricingRequest) -> PricingResult:
        """
        Main pricing logic - assignment wants us to:
        1. Compute subtotal from catalog
        2. Apply selected promotions (we choose which ones)
        3. Compute tax on discounted subtotal
        """
        try:
            if self.debug:
                print(f"DEBUG: Starting pricing calculation for {len(request.items)} items")
            
            # step 1: validate everything
            self._validate_request(request)
            
            # step 2: convert cart items to dict for easier processing
            cart_items = {item.sku: item.qty for item in request.items}
            
            if self.debug:
                print(f"DEBUG: Cart items: {cart_items}")
            
            # step 3: calculate initial subtotal (assignment step 1)
            subtotal = self.catalog_service.calculate_subtotal(
                cart_items, request.currency
            )
            
            if self.debug:
                print(f"DEBUG: Initial subtotal: ${subtotal}")
            
            # step 4: find optimal promotion combination (assignment step 2)
            # this is the hard part - assignment wants us to pick the best set
            selected_promotions, total_discount, explanations = (
                self.promotion_optimizer.find_optimal_promotions(
                    request.promotions, request.items, subtotal
                )
            )
            
            if self.debug:
                print(f"DEBUG: Selected {len(selected_promotions)} promotions")
                print(f"DEBUG: Total discount: ${total_discount}")
                print(f"DEBUG: Explanations: {explanations}")
            
            # step 5: apply promotions and get final subtotal
            # assignment order: subtotal -> bxgy -> percent_off/fixed_off -> tax
            final_subtotal = self._apply_promotions_to_subtotal(
                selected_promotions, cart_items, subtotal
            )
            
            if self.debug:
                print(f"DEBUG: Final subtotal after promotions: ${final_subtotal}")
            
            # step 6: calculate tax (assignment step 3)
            tax_strategy = TaxStrategyFactory.get_strategy(request.tax_region)
            tax_amount = tax_strategy.calculate_tax(final_subtotal)
            
            if self.debug:
                print(f"DEBUG: Tax for {request.tax_region}: ${tax_amount}")
            
            # add tax explanation
            tax_rate = tax_strategy.get_tax_rate()
            explanations.append(f"Tax {tax_rate * 100}% for {request.tax_region}")
            
            # step 7: calculate final total
            total = final_subtotal + tax_amount
            
            if self.debug:
                print(f"DEBUG: Final total: ${total}")
            
            # step 8: create discount breakdown
            discounts_applied = self._create_discounts_applied(
                selected_promotions, cart_items, subtotal, final_subtotal
            )
            
            if self.debug:
                print(f"DEBUG: Discounts applied: {[d.id for d in discounts_applied]}")
            
            return PricingResult(
                currency=request.currency,
                subtotal=round_decimal(subtotal),
                discounts_applied=discounts_applied,
                tax=round_decimal(tax_amount),
                total=round_decimal(total),
                explanations=explanations
            )
            
        except (ProductNotFoundError, InvalidQuantityError, CurrencyMismatchError,
                InvalidPromotionError, TaxRegionNotFoundError) as e:
            # re-raise domain errors as-is
            if self.debug:
                print(f"DEBUG: Domain error: {e}")
            raise
        except Exception as e:
            # wrap unexpected errors
            if self.debug:
                print(f"DEBUG: Unexpected error: {e}")
            raise InvalidPromotionError("UNKNOWN", f"Unexpected error: {str(e)}")
    
    def _validate_request(self, request: PricingRequest) -> None:
        """Validate the pricing request - assignment wants robust error handling"""
        if self.debug:
            print(f"DEBUG: Validating request...")
        
        # validate cart items
        for item in request.items:
            # check if product exists
            self.catalog_service.get_product(item.sku)
            
            # check quantity - assignment says no negative/zero qty
            if item.qty <= 0:
                if self.debug:
                    print(f"DEBUG: Invalid quantity for {item.sku}: {item.qty}")
                raise InvalidQuantityError(item.sku, item.qty)
        
        # validate promotions
        for promotion in request.promotions:
            if promotion.type not in ['percent_off', 'fixed_off', 'bxgy']:
                if self.debug:
                    print(f"DEBUG: Unsupported promotion type: {promotion.type}")
                raise InvalidPromotionError(
                    promotion.id, f"Unsupported promotion type: {promotion.type}"
                )
        
        # validate tax region
        try:
            TaxStrategyFactory.get_strategy(request.tax_region)
        except ValueError:
            if self.debug:
                print(f"DEBUG: Unknown tax region: {request.tax_region}")
            raise TaxRegionNotFoundError(request.tax_region)
        
        if self.debug:
            print(f"DEBUG: Request validation passed")
    
    def _apply_promotions_to_subtotal(
        self,
        promotions: List[Promotion],
        cart_items: Dict[str, int],
        subtotal: Decimal
    ) -> Decimal:
        """Apply promotions to subtotal - assignment order matters here"""
        if not promotions:
            return subtotal
        
        if self.debug:
            print(f"DEBUG: Applying {len(promotions)} promotions to subtotal ${subtotal}")
        
        # assignment says: subtotal -> bxgy -> percent_off/fixed_off -> tax
        # so do BXGY first (they affect quantities)
        bxgy_promotions = [p for p in promotions if p.type == 'bxgy']
        updated_cart = cart_items.copy()
        
        if bxgy_promotions:
            if self.debug:
                print(f"DEBUG: Processing {len(bxgy_promotions)} BXGY promotions first")
            
            for promo in bxgy_promotions:
                if promo.type == 'bxgy':
                    # calculate how many items are actually charged
                    current_qty = updated_cart.get(promo.sku, 0)
                    if current_qty >= promo.buy:
                        # assignment example: buy 2 get 1 free
                        # so if you have 3, you pay for 2
                        free_sets = current_qty // (promo.buy + promo.get)
                        free_items = free_sets * promo.get
                        charged_qty = current_qty - free_items
                        updated_cart[promo.sku] = charged_qty
                        
                        if self.debug:
                            print(f"DEBUG: BXGY {promo.id}: {current_qty} -> {charged_qty} (free: {free_items})")
        
        # recalculate subtotal after BXGY effects
        # this is crucial - BXGY changes what we charge for
        final_subtotal = self.catalog_service.calculate_subtotal(
            updated_cart, 'USD'  # FIXME: hardcoded USD, should be configurable
        )
        
        if self.debug:
            print(f"DEBUG: Subtotal after BXGY: ${subtotal} -> ${final_subtotal}")
        
        # now do percentage and fixed amount promotions
        other_promotions = [p for p in promotions if p.type in ['percent_off', 'fixed_off']]
        if other_promotions:
            if self.debug:
                print(f"DEBUG: Processing {len(other_promotions)} other promotions")
            
            for promo in other_promotions:
                if promo.type == 'percent_off':
                    discount = final_subtotal * (promo.percent / Decimal('100'))
                    final_subtotal -= discount
                    
                    if self.debug:
                        print(f"DEBUG: {promo.id}: {promo.percent}% off = -${discount}")
                        
                elif promo.type == 'fixed_off':
                    discount = min(promo.amount, final_subtotal)
                    final_subtotal -= discount
                    
                    if self.debug:
                        print(f"DEBUG: {promo.id}: ${promo.amount} off = -${discount}")
        
        # don't go below zero
        final_subtotal = max(final_subtotal, Decimal('0'))
        
        if self.debug:
            print(f"DEBUG: Final subtotal after all promotions: ${final_subtotal}")
        
        return final_subtotal
    
    def _create_discounts_applied(
        self,
        promotions: List[Promotion],
        cart_items: Dict[str, int],
        original_subtotal: Decimal,
        final_subtotal: Decimal
    ) -> List[DiscountApplied]:
        """Create list of applied discounts - assignment wants this breakdown"""
        if not promotions:
            return []
        
        if self.debug:
            print(f"DEBUG: Creating discount breakdown...")
        
        discounts = []
        
        # handle BXGY promotions separately - they give free items
        bxgy_promotions = [p for p in promotions if p.type == 'bxgy']
        for promo in bxgy_promotions:
            if promo.type == 'bxgy':
                current_qty = cart_items.get(promo.sku, 0)
                if current_qty >= promo.buy:
                    # calculate discount from free items
                    free_sets = current_qty // (promo.buy + promo.get)
                    free_items = free_sets * promo.get
                    
                    # get product price to calculate discount
                    product = self.catalog_service.get_product(promo.sku)
                    discount_amount = product.price * free_items
                    
                    if self.debug:
                        print(f"DEBUG: BXGY {promo.id}: {free_items} free items = ${discount_amount}")
                    
                    discounts.append(DiscountApplied(
                        id=promo.id,
                        amount=round_decimal(discount_amount)
                    ))
        
        # handle other promotions
        other_promotions = [p for p in promotions if p.type in ['percent_off', 'fixed_off']]
        if other_promotions:
            # calculate remaining discount after BXGY
            bxgy_discount = sum(d.amount for d in discounts)
            remaining_discount = (original_subtotal - final_subtotal) - bxgy_discount
            
            if remaining_discount > 0:
                # distribute remaining discount among other promotions
                # FIXME: this is a simple distribution, should be more sophisticated
                discount_per_promo = remaining_discount / len(other_promotions)
                
                if self.debug:
                    print(f"DEBUG: Distributing ${remaining_discount} among {len(other_promotions)} promotions")
                
                for promo in other_promotions:
                    discounts.append(DiscountApplied(
                        id=promo.id,
                        amount=round_decimal(discount_per_promo)
                    ))
        
        if self.debug:
            print(f"DEBUG: Total discounts: ${sum(d.amount for d in discounts)}")
        
        return discounts
    
    def get_cache_stats(self) -> Dict[str, int]:
        """Get cache statistics - TODO: implement proper cache metrics"""
        return {
            "cache_size": len(self._cache),
            "cache_hits": 0,  # FIXME: implement hit counting
            "cache_misses": 0  # FIXME: implement miss counting
        }
