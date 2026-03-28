from abc import ABC, abstractmethod
from decimal import Decimal
from typing import Dict
from models.domain import round_decimal
from config.settings import settings


class TaxStrategy(ABC):
    """Abstract base class for tax calculation strategies - TODO: consider if we need this"""
    
    @abstractmethod
    def calculate_tax(self, subtotal: Decimal) -> Decimal:
        """Calculate tax amount for given subtotal"""
        pass
    
    @abstractmethod
    def get_tax_rate(self) -> Decimal:
        """Get the tax rate as a decimal"""
        pass


class MaharashtraTaxStrategy(TaxStrategy):
    """Tax strategy for Maharashtra, India (9% GST)"""
    
    def calculate_tax(self, subtotal: Decimal) -> Decimal:
        tax_rate = self.get_tax_rate()
        tax_amount = subtotal * tax_rate
        return round_decimal(tax_amount)
    
    def get_tax_rate(self) -> Decimal:
        return Decimal('0.09')


class CaliforniaTaxStrategy(TaxStrategy):
    """Tax strategy for California, USA (7.25% sales tax)"""
    
    def calculate_tax(self, subtotal: Decimal) -> Decimal:
        tax_rate = self.get_tax_rate()
        tax_amount = subtotal * tax_rate
        return round_decimal(tax_amount)
    
    def get_tax_rate(self) -> Decimal:
        return Decimal('0.0725')


class NewYorkTaxStrategy(TaxStrategy):
    """Tax strategy for New York, USA (8.875% sales tax)"""
    
    def calculate_tax(self, subtotal: Decimal) -> Decimal:
        tax_rate = self.get_tax_rate()
        tax_amount = subtotal * tax_rate
        return round_decimal(tax_amount)
    
    def get_tax_rate(self) -> Decimal:
        return Decimal('0.08875')


class TaxStrategyFactory:
    """Factory for creating tax strategies based on region - TODO: consider if this is overkill"""
    
    _strategies: Dict[str, TaxStrategy] = {
        'IN-MH': MaharashtraTaxStrategy(),
        'US-CA': CaliforniaTaxStrategy(),
        'US-NY': NewYorkTaxStrategy(),
    }
    
    @classmethod
    def get_strategy(cls, tax_region: str) -> TaxStrategy:
        """Get tax strategy for the specified region"""
        if tax_region not in cls._strategies:
            raise ValueError(f"Unsupported tax region: {tax_region}")
        return cls._strategies[tax_region]
    
    @classmethod
    def get_supported_regions(cls) -> list[str]:
        """Get list of supported tax regions"""
        return list(cls._strategies.keys())


# TODO: implement dynamic tax strategy loading from config
class DynamicTaxStrategy(TaxStrategy):
    """Dynamic tax strategy that loads rates from config - coming soon"""
    
    def __init__(self, region: str):
        self.region = region
        # FIXME: implement config loading
        self._tax_rate = None
    
    def calculate_tax(self, subtotal: Decimal) -> Decimal:
        # TODO: implement this
        raise NotImplementedError("Dynamic tax strategy not implemented yet")
    
    def get_tax_rate(self) -> Decimal:
        # TODO: implement this
        raise NotImplementedError("Dynamic tax strategy not implemented yet")
