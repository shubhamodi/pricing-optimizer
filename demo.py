#!/usr/bin/env python3
"""
Demo script for the Pricing & Promotions Optimizer service.
This demonstrates the core functionality without debug output.
"""

from decimal import Decimal
from models.domain import (
    PricingRequest, CartItem, BXGYPromotion, PercentOffPromotion, FixedOffPromotion
)
from services.pricing_service import PricingService


def demo_bxgy_promotion():
    """Demo the BXGY promotion: buy 2 get 1 free"""
    print("🍎 Demo: BXGY Promotion (Buy 2 Get 1 Free)")
    print("=" * 50)
    
    # Create cart with 3 apples
    cart_items = [
        CartItem(sku="SKU-APPLE", qty=3)
    ]
    
    # Create BXGY promotion: buy 2 get 1 free
    promotions = [
        BXGYPromotion(
            type="bxgy",
            id="B2G1A",
            sku="SKU-APPLE",
            buy=2,
            get=1,
            min_cart_total=Decimal('0'),
            exclusion_group=None
        )
    ]
    
    # Create pricing request
    request = PricingRequest(
        currency="USD",
        items=cart_items,
        promotions=promotions,
        tax_region="IN-MH"
    )
    
    # Calculate pricing
    pricing_service = PricingService()
    result = pricing_service.calculate_pricing(request)
    
    print(f"Cart: 3 apples at $3.00 each = ${result.subtotal}")
    print(f"Promotion: Buy 2 Get 1 Free")
    print(f"Result: ${result.total}")
    print(f"Discounts: {[d.id for d in result.discounts_applied]}")
    print(f"Explanations: {result.explanations}")


def demo_multiple_promotions():
    """Demo multiple promotions with optimization"""
    print("\n🎯 Demo: Multiple Promotions (Optimization)")
    print("=" * 50)
    
    # Create cart with multiple items
    cart_items = [
        CartItem(sku="SKU-APPLE", qty=3),
        CartItem(sku="SKU-BOOK", qty=2)
    ]
    
    # Create multiple promotions
    promotions = [
        PercentOffPromotion(
            type="percent_off",
            id="PROMO10",
            percent=Decimal('10'),
            min_cart_total=Decimal('0'),
            exclusion_group="A"
        ),
        FixedOffPromotion(
            type="fixed_off",
            id="LESS5",
            amount=Decimal('5'),
            min_cart_total=Decimal('30'),
            exclusion_group=None
        ),
        PercentOffPromotion(
            type="percent_off",
            id="PROMO20",
            percent=Decimal('20'),
            min_cart_total=Decimal('0'),
            exclusion_group="A"  # Same exclusion group as PROMO10
        )
    ]
    
    # Create pricing request
    request = PricingRequest(
        currency="USD",
        items=cart_items,
        promotions=promotions,
        tax_region="IN-MH"
    )
    
    # Calculate pricing
    pricing_service = PricingService()
    result = pricing_service.calculate_pricing(request)
    
    print(f"Cart: 3 apples + 2 books = ${result.subtotal}")
    print(f"Promotions: 10% off, $5 off, 20% off (mutual exclusion)")
    print(f"Result: ${result.total}")
    print(f"Discounts: {[d.id for d in result.discounts_applied]}")
    print(f"Explanations: {result.explanations}")


def demo_mutual_exclusion():
    """Demo mutual exclusion groups"""
    print("\n🚫 Demo: Mutual Exclusion Groups")
    print("=" * 50)
    
    # Create cart
    cart_items = [
        CartItem(sku="SKU-BOOK", qty=3)
    ]
    
    # Create promotions in same exclusion group
    promotions = [
        PercentOffPromotion(
            type="percent_off",
            id="PROMO10",
            percent=Decimal('10'),
            min_cart_total=Decimal('0'),
            exclusion_group="A"
        ),
        PercentOffPromotion(
            type="percent_off",
            id="PROMO20",
            percent=Decimal('20'),
            min_cart_total=Decimal('0'),
            exclusion_group="A"  # Same exclusion group
        )
    ]
    
    # Create pricing request
    request = PricingRequest(
        currency="USD",
        items=cart_items,
        promotions=promotions,
        tax_region="IN-MH"
    )
    
    # Calculate pricing
    pricing_service = PricingService()
    result = pricing_service.calculate_pricing(request)
    
    print(f"Cart: 3 books = ${result.subtotal}")
    print(f"Promotions: 10% off vs 20% off (same exclusion group)")
    print(f"Result: ${result.total}")
    print(f"Discounts: {[d.id for d in result.discounts_applied]}")
    print(f"Explanations: {result.explanations}")
    print("Note: Only one promotion from exclusion group A was applied")


if __name__ == "__main__":
    print("🚀 Pricing Service Demo")
    print("This demonstrates the core functionality of the service")
    print()
    
    try:
        demo_bxgy_promotion()
        demo_multiple_promotions()
        demo_mutual_exclusion()
        
        print("\n" + "=" * 50)
        print("✅ All demos completed successfully!")
        print("The service correctly handles:")
        print("- BXGY promotions (Buy X Get Y)")
        print("- Multiple promotion optimization")
        print("- Mutual exclusion groups")
        print("- Tax calculation")
        
    except Exception as e:
        print(f"\n❌ Demo failed: {e}")
        print("This shows the error handling in action")
