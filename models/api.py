from typing import List, Optional, Union
from pydantic import BaseModel, Field
from decimal import Decimal


class APICartItem(BaseModel):
    """API cart item model"""
    sku: str
    qty: int = Field(gt=0)


class APIPromotion(BaseModel):
    """API promotion model that can handle different promotion types"""
    type: str
    id: str
    min_cart_total: Optional[Decimal] = Field(default=0)
    exclusion_group: Optional[str] = None
    
    # Fields for different promotion types
    percent: Optional[Decimal] = None
    amount: Optional[Decimal] = None
    sku: Optional[str] = None
    buy: Optional[int] = None
    get: Optional[int] = None


class APIPricingRequest(BaseModel):
    """API request model for pricing calculation"""
    currency: str
    items: List[APICartItem]
    promotions: List[APIPromotion]
    tax_region: str


class APIPricingResult(BaseModel):
    """API response model for pricing calculation"""
    currency: str
    subtotal: Decimal
    discounts_applied: List[dict]
    tax: Decimal
    total: Decimal
    explanations: List[str]
