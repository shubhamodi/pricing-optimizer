import os
import json
from pathlib import Path
from typing import Dict, Any
from decimal import Decimal

# TODO: move to proper config management (e.g., pydantic-settings)
# For now, simple env var loading with defaults


class Settings:
    """Application settings - TODO: use pydantic-settings for production"""
    
    def __init__(self):
        # Environment variables with defaults
        self.debug = os.getenv('DEBUG', 'false').lower() == 'true'
        self.log_level = os.getenv('LOG_LEVEL', 'INFO')
        self.max_promotions = int(os.getenv('MAX_PROMOTIONS', '10'))
        self.cache_enabled = os.getenv('CACHE_ENABLED', 'false').lower() == 'true'
        
        # File paths
        self.config_dir = Path(__file__).parent
        self.products_file = self.config_dir / "products.json"
        self.tax_rates_file = self.config_dir / "tax_rates.json"
        
        # Load configurations
        self.products = self._load_json(self.products_file, {})
        self.tax_rates = self._load_json(self.tax_rates_file, {})
        
        # Performance settings
        self.max_cart_items = int(os.getenv('MAX_CART_ITEMS', '100'))
        self.request_timeout = int(os.getenv('REQUEST_TIMEOUT', '30'))
        
        # TODO: add database connection settings
        # TODO: add Redis cache settings
        # TODO: add monitoring/observability settings
    
    def _load_json(self, file_path: Path, default: Dict[str, Any]) -> Dict[str, Any]:
        """Load JSON config file - TODO: add validation"""
        try:
            if file_path.exists():
                with open(file_path, 'r') as f:
                    return json.load(f)
            else:
                print(f"Warning: Config file {file_path} not found, using defaults")
                return default
        except Exception as e:
            print(f"Error loading config {file_path}: {e}")
            return default
    
    def get_product_price(self, sku: str) -> Decimal:
        """Get product price from config - TODO: add caching"""
        for product in self.products.get('products', []):
            if product.get('sku') == sku:
                return Decimal(str(product.get('price', 0)))
        return Decimal('0')  # FIXME: should raise error for unknown SKU
    
    def get_tax_rate(self, region: str) -> Decimal:
        """Get tax rate from config - TODO: add caching"""
        tax_info = self.tax_rates.get('tax_rates', {}).get(region, {})
        return Decimal(str(tax_info.get('rate', 0)))
    
    def get_supported_regions(self) -> list[str]:
        """Get list of supported tax regions"""
        return list(self.tax_rates.get('tax_rates', {}).keys())


# Global settings instance
settings = Settings()

# TODO: add hot reload for config changes
# TODO: add validation for config values
# TODO: add config change notifications
