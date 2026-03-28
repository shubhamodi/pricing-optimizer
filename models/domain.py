from typing import List, Optional
from pydantic import BaseModel, Field, field_validator
from decimal import Decimal, ROUND_HALF_UP


class Product(BaseModel):
    """Product entity with catalog information"""
    sku: str
    name: str
    price: Decimal
    currency: str

    model_config = {
        "json_encoders": {Decimal: str}
    }


class CartItem(BaseModel):
    """Shopping cart item with quantity"""
    sku: str
    qty: int = Field(gt=0)

    @field_validator('qty')
    @classmethod
    def validate_qty(cls, v):
        if v <= 0:
            raise ValueError('Quantity must be positive')
        return v


class Promotion(BaseModel):
    """Base promotion model"""
    type: str
    id: str
    min_cart_total: Optional[Decimal] = Field(default=0)
    exclusion_group: Optional[str] = None

    model_config = {
        "json_encoders": {Decimal: str}
    }


class PercentOffPromotion(Promotion):
    """Percentage off promotion"""
    type: str = "percent_off"
    percent: Decimal = Field(gt=0, le=100)

    @field_validator('percent')
    @classmethod
    def validate_percent(cls, v):
        if v <= 0 or v > 100:
            raise ValueError('Percent must be between 0 and 100')
        return v


class FixedOffPromotion(Promotion):
    """Fixed amount off promotion"""
    type: str = "fixed_off"
    amount: Decimal = Field(gt=0)


class BXGYPromotion(Promotion):
    """Buy X Get Y free promotion"""
    type: str = "bxgy"
    sku: str
    buy: int = Field(gt=0)
    get: int = Field(gt=0)

    @field_validator('buy', 'get')
    @classmethod
    def validate_buy_get(cls, v):
        if v <= 0:
            raise ValueError('Buy and get values must be positive')
        return v


class PricingRequest(BaseModel):
    """Request model for pricing calculation"""
    currency: str
    items: List[CartItem]
    promotions: List[Promotion]
    tax_region: str

    @field_validator('currency')
    @classmethod
    def validate_currency(cls, v):
        if v not in ['USD']:  # Extensible for other currencies
            raise ValueError('Unsupported currency')
        return v


class DiscountApplied(BaseModel):
    """Applied discount information"""
    id: str
    amount: Decimal

    model_config = {
        "json_encoders": {Decimal: str}
    }


class PricingResult(BaseModel):
    """Pricing calculation result"""
    currency: str
    subtotal: Decimal
    discounts_applied: List[DiscountApplied]
    tax: Decimal
    total: Decimal
    explanations: List[str]

    model_config = {
        "json_encoders": {Decimal: str}
    }


def round_decimal(value: Decimal, places: int = 2) -> Decimal:
    """Round decimal to specified places using ROUND_HALF_UP"""
    return value.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
