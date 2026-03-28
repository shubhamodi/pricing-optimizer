#!/usr/bin/env python3
"""
Command Line Interface for the Pricing & Promotions Optimizer

"""

import argparse
import json
import sys
from decimal import Decimal
from pathlib import Path
from models.domain import (
    PricingRequest, CartItem, BXGYPromotion, PercentOffPromotion, FixedOffPromotion
)
from services.pricing_service import PricingService


def parse_cart_items(items_str: str) -> list[CartItem]:
    """Parse cart items from string format: SKU:qty,SKU:qty"""
    cart_items = []
    
    if not items_str:
        return cart_items
    
    for item_str in items_str.split(','):
        try:
            sku, qty_str = item_str.strip().split(':')
            qty = int(qty_str)
            cart_items.append(CartItem(sku=sku.strip(), qty=qty))
        except ValueError:
            print(f"Error: Invalid cart item format '{item_str}'. Use format: SKU:qty")
            sys.exit(1)
    
    return cart_items


def parse_promotions(promotions_str: str) -> list:
    """Parse promotions from string format"""
    if not promotions_str:
        return []
    
    promotions = []
    
    for promo_str in promotions_str.split(';'):
        try:
            promo_parts = promo_str.strip().split(',')
            promo_type = promo_parts[0].strip()
            
            if promo_type == 'percent_off':
                if len(promo_parts) < 4:
                    print(f"Error: percent_off requires id,percent,min_cart_total,exclusion_group")
                    sys.exit(1)
                
                promo = PercentOffPromotion(
                    type="percent_off",
                    id=promo_parts[1].strip(),
                    percent=Decimal(promo_parts[2].strip()),
                    min_cart_total=Decimal(promo_parts[3].strip()),
                    exclusion_group=promo_parts[4].strip() if len(promo_parts) > 4 else None
                )
                
            elif promo_type == 'fixed_off':
                if len(promo_parts) < 4:
                    print(f"Error: fixed_off requires id,amount,min_cart_total,exclusion_group")
                    sys.exit(1)
                
                promo = FixedOffPromotion(
                    type="fixed_off",
                    id=promo_parts[1].strip(),
                    amount=Decimal(promo_parts[2].strip()),
                    min_cart_total=Decimal(promo_parts[3].strip()),
                    exclusion_group=promo_parts[4].strip() if len(promo_parts) > 4 else None
                )
                
            elif promo_type == 'bxgy':
                if len(promo_parts) < 5:
                    print(f"Error: bxgy requires id,sku,buy,get,min_cart_total")
                    sys.exit(1)
                
                promo = BXGYPromotion(
                    type="bxgy",
                    id=promo_parts[1].strip(),
                    sku=promo_parts[2].strip(),
                    buy=int(promo_parts[3].strip()),
                    get=int(promo_parts[4].strip()),
                    min_cart_total=Decimal(promo_parts[5].strip()) if len(promo_parts) > 5 else Decimal('0'),
                    exclusion_group=promo_parts[6].strip() if len(promo_parts) > 6 else None
                )
            else:
                print(f"Error: Unknown promotion type '{promo_type}'")
                sys.exit(1)
            
            promotions.append(promo)
            
        except (ValueError, IndexError) as e:
            print(f"Error: Invalid promotion format '{promo_str}': {e}")
            sys.exit(1)
    
    return promotions


def format_currency(amount: Decimal) -> str:
    """Format decimal amount as currency"""
    return f"${amount:.2f}"


def print_pricing_result(result, show_details: bool = False):
    """Print pricing result in a formatted way"""
    print("\n" + "="*60)
    print("🎯 PRICING RESULT")
    print("="*60)
    
    print(f"Currency: {result.currency}")
    print(f"Subtotal: {format_currency(result.subtotal)}")
    print(f"Tax: {format_currency(result.tax)}")
    print(f"Total: {format_currency(result.total)}")
    
    if result.discounts_applied:
        print(f"\n💰 Discounts Applied:")
        total_discount = sum(d.amount for d in result.discounts_applied)
        print(f"Total Savings: {format_currency(total_discount)}")
        
        for discount in result.discounts_applied:
            print(f"  • {discount.id}: {format_currency(discount.amount)}")
    
    if show_details and result.explanations:
        print(f"\n📝 Explanations:")
        for explanation in result.explanations:
            print(f"  • {explanation}")


def interactive_mode():
    """Interactive mode for building cart and promotions"""
    print("🛒 Interactive Pricing Calculator")
    print("="*40)
    
    # Get cart items
    print("\nEnter cart items (format: SKU:qty,SKU:qty)")
    print("Example: SKU-APPLE:3,SKU-BOOK:2")
    items_input = input("Cart items: ").strip()
    
    cart_items = parse_cart_items(items_input)
    if not cart_items:
        print("No cart items provided. Exiting.")
        return
    
    # Get promotions
    print("\nEnter promotions (format: type,id,param1,param2,...;type2,id2,...)")
    print("Examples:")
    print("  percent_off,PROMO10,10,0,A")
    print("  fixed_off,LESS5,5,30,")
    print("  bxgy,B2G1A,SKU-APPLE,2,1,0")
    print("Separate multiple promotions with semicolon (;)")
    
    promotions_input = input("Promotions: ").strip()
    promotions = parse_promotions(promotions_input)
    
    # Get tax region
    print("\nAvailable tax regions: IN-MH, US-CA, US-NY")
    tax_region = input("Tax region (default: IN-MH): ").strip() or "IN-MH"
    
    # Calculate pricing
    try:
        request = PricingRequest(
            currency="USD",
            items=cart_items,
            promotions=promotions,
            tax_region=tax_region
        )
        
        pricing_service = PricingService()
        result = pricing_service.calculate_pricing(request)
        
        print_pricing_result(result, show_details=True)
        
    except Exception as e:
        print(f"❌ Error calculating pricing: {e}")


def batch_mode(input_file: str):
    """Process multiple pricing requests from a JSON file"""
    try:
        with open(input_file, 'r') as f:
            requests_data = json.load(f)
        
        if not isinstance(requests_data, list):
            print("Error: Input file should contain a list of pricing requests")
            return
        
        pricing_service = PricingService()
        
        print(f"📊 Processing {len(requests_data)} pricing requests...")
        print("="*60)
        
        for i, request_data in enumerate(requests_data, 1):
            try:
                print(f"\n🔄 Processing request {i}/{len(requests_data)}")
                
                # Parse request data
                cart_items = [CartItem(**item) for item in request_data.get('items', [])]
                promotions = []
                
                for promo_data in request_data.get('promotions', []):
                    promo_type = promo_data['type']
                    if promo_type == 'percent_off':
                        promotions.append(PercentOffPromotion(**promo_data))
                    elif promo_type == 'fixed_off':
                        promotions.append(FixedOffPromotion(**promo_data))
                    elif promo_type == 'bxgy':
                        promotions.append(BXGYPromotion(**promo_data))
                
                request = PricingRequest(
                    currency=request_data.get('currency', 'USD'),
                    items=cart_items,
                    promotions=promotions,
                    tax_region=request_data.get('tax_region', 'IN-MH')
                )
                
                result = pricing_service.calculate_pricing(request)
                print_pricing_result(result, show_details=False)
                
            except Exception as e:
                print(f"❌ Error processing request {i}: {e}")
                continue
        
        print(f"\n✅ Completed processing {len(requests_data)} requests")
        
    except FileNotFoundError:
        print(f"Error: Input file '{input_file}' not found")
    except json.JSONDecodeError:
        print(f"Error: Invalid JSON in input file '{input_file}'")
    except Exception as e:
        print(f"Error: {e}")


def main():
    parser = argparse.ArgumentParser(
        description="Pricing & Promotions Optimizer CLI",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Interactive mode
  python cli.py --interactive
  
  # Single pricing calculation
  python cli.py --cart "SKU-APPLE:3,SKU-BOOK:2" --promotions "percent_off,PROMO10,10,0,A;fixed_off,LESS5,5,30," --tax-region "IN-MH"
  
  # Batch processing from file
  python cli.py --batch requests.json
  
  # Show help for promotion formats
  python cli.py --help-promotions
        """
    )
    
    parser.add_argument(
        '--interactive', '-i',
        action='store_true',
        help='Run in interactive mode'
    )
    
    parser.add_argument(
        '--cart', '-c',
        type=str,
        help='Cart items in format: SKU:qty,SKU:qty'
    )
    
    parser.add_argument(
        '--promotions', '-p',
        type=str,
        help='Promotions in format: type,id,param1,param2,...;type2,id2,...'
    )
    
    parser.add_argument(
        '--tax-region', '-t',
        type=str,
        default='IN-MH',
        help='Tax region (default: IN-MH)'
    )
    
    parser.add_argument(
        '--batch', '-b',
        type=str,
        help='Process multiple requests from JSON file'
    )
    
    parser.add_argument(
        '--help-promotions', '-hp',
        action='store_true',
        help='Show detailed help for promotion formats'
    )
    
    parser.add_argument(
        '--verbose', '-v',
        action='store_true',
        help='Show detailed explanations'
    )
    
    args = parser.parse_args()
    
    if args.help_promotions:
        print("📋 Promotion Format Help")
        print("="*40)
        print("""
Promotion formats (separate multiple with semicolon):

1. Percent Off:
   percent_off,ID,PERCENT,MIN_CART_TOTAL,EXCLUSION_GROUP
   Example: percent_off,PROMO10,10,0,A

2. Fixed Amount Off:
   fixed_off,ID,AMOUNT,MIN_CART_TOTAL,EXCLUSION_GROUP
   Example: fixed_off,LESS5,5,30,

3. Buy X Get Y:
   bxgy,ID,SKU,BUY,GET,MIN_CART_TOTAL,EXCLUSION_GROUP
   Example: bxgy,B2G1A,SKU-APPLE,2,1,0,

Notes:
- EXCLUSION_GROUP is optional (leave empty for none)
- MIN_CART_TOTAL is 0 for no minimum
- Separate multiple promotions with semicolon (;)
        """)
        return
    
    if args.interactive:
        interactive_mode()
        return
    
    if args.batch:
        batch_mode(args.batch)
        return
    
    if not args.cart:
        parser.print_help()
        return
    
    # Single pricing calculation
    try:
        cart_items = parse_cart_items(args.cart)
        promotions = parse_promotions(args.promotions or "")
        
        request = PricingRequest(
            currency="USD",
            items=cart_items,
            promotions=promotions,
            tax_region=args.tax_region
        )
        
        pricing_service = PricingService()
        result = pricing_service.calculate_pricing(request)
        
        print_pricing_result(result, show_details=args.verbose)
        
    except Exception as e:
        print(f"❌ Error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
