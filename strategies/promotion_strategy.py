from abc import ABC, abstractmethod
from decimal import Decimal
from typing import Dict, List, Tuple
from models.domain import Promotion, PercentOffPromotion, FixedOffPromotion, BXGYPromotion, round_decimal


class PromotionStrategy(ABC):
    """Base class for promotion strategies - TODO: consider if we really need this"""
    
    @abstractmethod
    def can_apply(self, promotion: Promotion, cart_items: Dict[str, int], subtotal: Decimal) -> bool:
        """Check if promotion can be applied"""
        pass
    
    @abstractmethod
    def apply(self, promotion: Promotion, cart_items: Dict[str, int], subtotal: Decimal) -> Tuple[Decimal, Dict[str, int], str]:
        """Apply promotion and return (discount_amount, updated_cart_items, explanation)"""
        pass


class PercentOffStrategy(PromotionStrategy):
    """Strategy for percentage off promotions"""
    
    def can_apply(self, promotion: Promotion, cart_items: Dict[str, int], subtotal: Decimal) -> bool:
        if promotion.type != "percent_off":
            return False
        return subtotal >= promotion.min_cart_total
    
    def apply(self, promotion: Promotion, cart_items: Dict[str, int], subtotal: Decimal) -> Tuple[Decimal, Dict[str, int], str]:
        if promotion.type != "percent_off":
            raise ValueError("Invalid promotion type for PercentOffStrategy")
        
        # Cast to proper type for access to percent field
        if not isinstance(promotion, PercentOffPromotion):
            raise ValueError("Invalid promotion instance for PercentOffStrategy")
        
        discount_amount = subtotal * (promotion.percent / Decimal('100'))
        discount_amount = round_decimal(discount_amount)
        
        explanation = f"Applied {promotion.percent}% off"
        return discount_amount, cart_items.copy(), explanation


class FixedOffStrategy(PromotionStrategy):
    """Strategy for fixed amount off promotions"""
    
    def can_apply(self, promotion: Promotion, cart_items: Dict[str, int], subtotal: Decimal) -> bool:
        if promotion.type != "fixed_off":
            return False
        return subtotal >= promotion.min_cart_total
    
    def apply(self, promotion: Promotion, cart_items: Dict[str, int], subtotal: Decimal) -> Tuple[Decimal, Dict[str, int], str]:
        if promotion.type != "fixed_off":
            raise ValueError("Invalid promotion type for FixedOffStrategy")
        
        # Cast to proper type for access to amount field
        if not isinstance(promotion, FixedOffPromotion):
            raise ValueError("Invalid promotion instance for FixedOffStrategy")
        
        # Fixed amount off, but don't go below zero
        discount_amount = min(promotion.amount, subtotal)
        discount_amount = round_decimal(discount_amount)
        
        explanation = f"Applied ${promotion.amount} off"
        return discount_amount, cart_items.copy(), explanation


class BXGYStrategy(PromotionStrategy):
    """Strategy for Buy X Get Y free promotions"""
    
    def can_apply(self, promotion: Promotion, cart_items: Dict[str, int], subtotal: Decimal) -> bool:
        if promotion.type != "bxgy":
            return False
        return promotion.sku in cart_items and cart_items[promotion.sku] >= promotion.buy
    
    def apply(self, promotion: Promotion, cart_items: Dict[str, int], subtotal: Decimal) -> Tuple[Decimal, Dict[str, int], str]:
        if promotion.type != "bxgy":
            raise ValueError("Invalid promotion type for BXGYStrategy")
        
        # Cast to proper type for access to buy/get fields
        if not isinstance(promotion, BXGYPromotion):
            raise ValueError("Invalid promotion instance for BXGYStrategy")
        
        if promotion.sku not in cart_items:
            return Decimal('0'), cart_items.copy(), ""
        
        current_qty = cart_items[promotion.sku]
        if current_qty < promotion.buy:
            return Decimal('0'), cart_items.copy(), ""
        
        # Calculate how many free items can be given
        free_sets = current_qty // (promotion.buy + promotion.get)
        free_items = free_sets * promotion.get
        
        # Calculate discount amount (this will be calculated in the main service)
        # For now, we just return the number of free items
        updated_cart = cart_items.copy()
        updated_cart[promotion.sku] = current_qty - free_items
        
        explanation = f"Buy {promotion.buy} Get {promotion.get} free on {promotion.sku}"
        return Decimal('0'), updated_cart, explanation


class PromotionStrategyFactory:
    """Factory for creating promotion strategies - TODO: consider if this is overkill"""
    
    _strategies: Dict[str, PromotionStrategy] = {
        'percent_off': PercentOffStrategy(),
        'fixed_off': FixedOffStrategy(),
        'bxgy': BXGYStrategy(),
    }
    
    @classmethod
    def get_strategy(cls, promotion_type: str) -> PromotionStrategy:
        """Get promotion strategy for the specified type"""
        if promotion_type not in cls._strategies:
            raise ValueError(f"Unsupported promotion type: {promotion_type}")
        return cls._strategies[promotion_type]
    
    @classmethod
    def get_supported_types(cls) -> list[str]:
        """Get list of supported promotion types"""
        return list(cls._strategies.keys())
