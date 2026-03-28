import pytest
from decimal import Decimal
from models.domain import (
    PricingRequest, CartItem, PercentOffPromotion, FixedOffPromotion, 
    BXGYPromotion, PricingResult
)
from services.pricing_service import PricingService
from models.errors import (
    ProductNotFoundError, InvalidQuantityError, CurrencyMismatchError,
    InvalidPromotionError, TaxRegionNotFoundError
)
from pydantic import ValidationError


class TestPricingService:
    """Test suite for PricingService"""
    
    @pytest.fixture
    def pricing_service(self):
        return PricingService()
    
    @pytest.fixture
    def basic_cart_items(self):
        return [
            CartItem(sku="SKU-APPLE", qty=3),
            CartItem(sku="SKU-BOOK", qty=2)
        ]
    
    @pytest.fixture
    def basic_promotions(self):
        return [
            PercentOffPromotion(
                type="percent_off",
                id="PROMO10",
                percent=Decimal('10'),
                min_cart_total=Decimal('0'),
                exclusion_group=None
            ),
            FixedOffPromotion(
                type="fixed_off",
                id="LESS5",
                amount=Decimal('5'),
                min_cart_total=Decimal('30'),
                exclusion_group=None
            )
        ]
    
    def test_happy_path_multiple_promos(self, pricing_service, basic_cart_items, basic_promotions):
        """Test happy path with multiple promotions"""
        request = PricingRequest(
            currency="USD",
            items=basic_cart_items,
            promotions=basic_promotions,
            tax_region="IN-MH"
        )
        
        result = pricing_service.calculate_pricing(request)
        
        # Verify basic structure
        assert isinstance(result, PricingResult)
        assert result.currency == "USD"
        assert result.subtotal == Decimal('41.00')  # 3*3 + 2*16
        assert result.tax > 0
        assert result.total > 0
        assert len(result.explanations) > 0
        
        # Should apply both promotions (10% off + $5 off)
        assert len(result.discounts_applied) == 2
    
    def test_mutual_exclusion_group(self, pricing_service, basic_cart_items):
        """Test mutual exclusion group - only one promo from same group can apply"""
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
        
        request = PricingRequest(
            currency="USD",
            items=basic_cart_items,
            promotions=promotions,
            tax_region="IN-MH"
        )
        
        result = pricing_service.calculate_pricing(request)
        
        # Only one promotion should be applied due to exclusion group
        assert len(result.discounts_applied) == 1
        # Should pick the one with higher discount (20%)
        assert result.discounts_applied[0].id == "PROMO20"
    
    def test_min_cart_total_eligibility(self, pricing_service):
        """Test fixed_off promotion ineligible below threshold"""
        cart_items = [CartItem(sku="SKU-APPLE", qty=1)]  # Subtotal = $3.00
        
        promotions = [
            FixedOffPromotion(
                type="fixed_off",
                id="LESS5",
                amount=Decimal('5'),
                min_cart_total=Decimal('30')  # Requires $30 minimum
            )
        ]
        
        request = PricingRequest(
            currency="USD",
            items=cart_items,
            promotions=promotions,
            tax_region="IN-MH"
        )
        
        result = pricing_service.calculate_pricing(request)
        
        # Promotion should not be applied due to minimum cart total
        assert len(result.discounts_applied) == 0
        assert result.subtotal == Decimal('3.00')
    
    def test_bxgy_promotion(self, pricing_service):
        """Test Buy-2-Get-1 on apples changes charged quantity correctly"""
        cart_items = [CartItem(sku="SKU-APPLE", qty=3)]  # 3 apples
        
        promotions = [
            BXGYPromotion(
                type="bxgy",
                id="B2G1A",
                sku="SKU-APPLE",
                buy=2,
                get=1
            )
        ]
        
        request = PricingRequest(
            currency="USD",
            items=cart_items,
            promotions=promotions,
            tax_region="IN-MH"
        )
        
        result = pricing_service.calculate_pricing(request)
        
        # Should apply B2G1 promotion: 3 apples = 2 charged + 1 free
        assert len(result.discounts_applied) == 1
        assert result.discounts_applied[0].id == "B2G1A"
        # Discount should be for 1 free apple = $3.00
        assert result.discounts_applied[0].amount == Decimal('3.00')
        # Subtotal should remain the original amount (3 apples)
        assert result.subtotal == Decimal('9.00')  # 3 * $3.00
        # Total should be reduced by the discount
        assert result.total < result.subtotal + result.tax
    
    def test_tax_strategy_region_changes(self, pricing_service, basic_cart_items, basic_promotions):
        """Test that tax region changes tax outcome"""
        # Test IN-MH (9% tax)
        request_mh = PricingRequest(
            currency="USD",
            items=basic_cart_items,
            promotions=basic_promotions,
            tax_region="IN-MH"
        )
        
        result_mh = pricing_service.calculate_pricing(request_mh)
        
        # Test US-CA (7.25% tax)
        request_ca = PricingRequest(
            currency="USD",
            items=basic_cart_items,
            promotions=basic_promotions,
            tax_region="US-CA"
        )
        
        result_ca = pricing_service.calculate_pricing(request_ca)
        
        # Tax amounts should be different
        assert result_mh.tax != result_ca.tax
        # IN-MH should have higher tax (9% vs 7.25%)
        assert result_mh.tax > result_ca.tax
    
    def test_error_unknown_sku(self, pricing_service, basic_promotions):
        """Test error case: unknown SKU"""
        cart_items = [CartItem(sku="UNKNOWN-SKU", qty=1)]
        
        request = PricingRequest(
            currency="USD",
            items=cart_items,
            promotions=basic_promotions,
            tax_region="IN-MH"
        )
        
        with pytest.raises(ProductNotFoundError) as exc_info:
            pricing_service.calculate_pricing(request)
        
        assert exc_info.value.code == "PRODUCT_NOT_FOUND"
        assert "UNKNOWN-SKU" in exc_info.value.message
    
    def test_error_zero_quantity(self, pricing_service, basic_promotions):
        """Test error case: zero quantity - should fail at Pydantic level"""
        # This should fail at the Pydantic validation level
        with pytest.raises(ValidationError):
            CartItem(sku="SKU-APPLE", qty=0)
    
    def test_error_negative_quantity(self, pricing_service, basic_promotions):
        """Test error case: negative quantity - should fail at Pydantic level"""
        # This should fail at the Pydantic validation level
        with pytest.raises(ValidationError):
            CartItem(sku="SKU-APPLE", qty=-1)
    
    def test_error_bad_promo_schema(self, pricing_service, basic_cart_items):
        """Test error case: bad promotion schema"""
        # Create an invalid promotion by trying to create a BXGY promotion
        # with invalid fields - this should fail validation
        with pytest.raises(ValidationError):
            BXGYPromotion(
                type="bxgy",
                id="BAD_PROMO",
                sku="SKU-APPLE",
                buy=0,  # Invalid: buy must be > 0
                get=1
            )
    
    def test_optimal_promotion_selection(self, pricing_service):
        """Test that the optimizer picks the best promotion combination"""
        cart_items = [CartItem(sku="SKU-BOOK", qty=3)]  # Subtotal = $48
        
        promotions = [
            PercentOffPromotion(
                type="percent_off",
                id="PROMO10",
                percent=Decimal('10'),
                min_cart_total=Decimal('0'),
                exclusion_group=None
            ),
            FixedOffPromotion(
                type="fixed_off",
                id="LESS5",
                amount=Decimal('5'),
                min_cart_total=Decimal('30'),
                exclusion_group=None
            )
        ]
        
        request = PricingRequest(
            currency="USD",
            items=cart_items,
            promotions=promotions,
            tax_region="IN-MH"
        )
        
        result = pricing_service.calculate_pricing(request)
        
        # Should apply both promotions for maximum discount
        # 10% off $48 = $4.80, plus $5 off = $9.80 total discount
        assert len(result.discounts_applied) == 2
        assert result.subtotal == Decimal('48.00')
        # Final subtotal should be $48 - $9.80 = $38.20
        assert result.total < result.subtotal + result.tax
    
    def test_empty_promotions(self, pricing_service, basic_cart_items):
        """Test pricing with no promotions"""
        request = PricingRequest(
            currency="USD",
            items=basic_cart_items,
            promotions=[],
            tax_region="IN-MH"
        )
        
        result = pricing_service.calculate_pricing(request)
        
        # Should work without promotions
        assert len(result.discounts_applied) == 0
        assert result.subtotal == Decimal('41.00')
        assert result.total == result.subtotal + result.tax
    
    def test_unsupported_tax_region(self, pricing_service, basic_cart_items, basic_promotions):
        """Test error case: unsupported tax region"""
        request = PricingRequest(
            currency="USD",
            items=basic_cart_items,
            promotions=basic_promotions,
            tax_region="UNSUPPORTED-REGION"
        )
        
        with pytest.raises(TaxRegionNotFoundError) as exc_info:
            pricing_service.calculate_pricing(request)
        
        assert exc_info.value.code == "TAX_REGION_NOT_FOUND"
        assert "UNSUPPORTED-REGION" in exc_info.value.message
