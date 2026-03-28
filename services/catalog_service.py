from typing import Dict, List
from decimal import Decimal
from models.domain import Product
from models.errors import ProductNotFoundError, CurrencyMismatchError
from config.settings import settings


class CatalogService:
    """Service for managing product catalog - TODO: move to database"""
    
    def __init__(self):
        # Load products from config instead of hardcoding
        self._catalog: Dict[str, Product] = {}
        self._load_catalog_from_config()
        
        # FIXME: this should be cached with TTL, hardcoded for now
        self._cache_ttl = 300  # 5 minutes
    
    def _load_catalog_from_config(self):
        """Load catalog from config - TODO: add validation"""
        try:
            products_data = settings.products.get('products', [])
            for product_data in products_data:
                product = Product(
                    sku=product_data['sku'],
                    name=product_data['name'],
                    price=Decimal(str(product_data['price'])),
                    currency=product_data['currency']
                )
                self._catalog[product.sku] = product
            
            print(f"Loaded {len(self._catalog)} products from config")
        except Exception as e:
            print(f"Error loading catalog: {e}")
            # Fallback to hardcoded catalog if config fails
            self._load_fallback_catalog()
    
    def _load_fallback_catalog(self):
        """Fallback catalog if config loading fails - TODO: remove this"""
        print("Warning: Using fallback hardcoded catalog")
        self._catalog = {
            "SKU-APPLE": Product(
                sku="SKU-APPLE",
                name="Apple",
                price=Decimal('3.00'),
                currency="USD"
            ),
            "SKU-BOOK": Product(
                sku="SKU-BOOK",
                name="Book",
                price=Decimal('16.00'),
                currency="USD"
            ),
            "SKU-PEN": Product(
                sku="SKU-PEN",
                name="Pen",
                price=Decimal('2.50'),
                currency="USD"
            )
        }
    
    def get_product(self, sku: str) -> Product:
        """Get product by SKU - TODO: add caching"""
        if sku not in self._catalog:
            raise ProductNotFoundError(sku)
        return self._catalog[sku]
    
    def get_products(self, skus: List[str]) -> List[Product]:
        """Get multiple products by SKU list"""
        products = []
        for sku in skus:
            products.append(self.get_product(sku))
        return products
    
    def validate_currency_match(self, sku: str, requested_currency: str) -> None:
        """Validate that product currency matches requested currency"""
        product = self.get_product(sku)
        if product.currency != requested_currency:
            raise CurrencyMismatchError(requested_currency, product.currency)
    
    def get_all_products(self) -> List[Product]:
        """Get all products in catalog"""
        return list(self._catalog.values())
    
    def calculate_subtotal(self, cart_items: Dict[str, int], currency: str) -> Decimal:
        """Calculate subtotal for cart items - TODO: optimize for large carts"""
        subtotal = Decimal('0')
        
        # FIXME: should batch validate currency matches
        for sku, qty in cart_items.items():
            # Validate currency match
            self.validate_currency_match(sku, currency)
            
            # Get product and calculate line total
            product = self.get_product(sku)
            line_total = product.price * qty
            subtotal += line_total
        
        return subtotal
    
    def get_product_price(self, sku: str) -> Decimal:
        """Get product price - TODO: add caching layer"""
        return self.get_product(sku).price
    
    def refresh_catalog(self):
        """Refresh catalog from config - TODO: implement hot reload"""
        print("Refreshing catalog from config...")
        self._load_catalog_from_config()
