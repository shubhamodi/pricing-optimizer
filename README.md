# Pricing & Promotions Optimizer

A Python service for pricing shopping carts with taxes and promotions, implementing optimal promotion selection using bitmask-based search with pruning.

## Features

- **Optimal Promotion Selection**: Finds the best combination of promotions to minimize total cost
- **Multiple Promotion Types**: Supports percent_off, fixed_off, and bxgy (Buy X Get Y) promotions
- **Mutual Exclusion**: Handles promotion exclusion groups correctly
- **Tax Calculation**: Configurable tax rates for different regions
- **Robust Error Handling**: Comprehensive validation and error responses
- **RESTful API**: FastAPI-based service with health checks and metrics

## Architecture

The service uses a clean, layered architecture:

- **API Layer**: FastAPI endpoints with request/response models
- **Service Layer**: Business logic for pricing calculation and promotion optimization
- **Strategy Layer**: Pluggable strategies for different promotion types and tax calculations
- **Domain Layer**: Core business entities and validation

## Quick Start

### Prerequisites
- Python 3.9+
- pip
- Docker & Docker Compose (optional, for full deployment)

### Installation
```bash
# Using Makefile (recommended)
make install

# Or manually
pip install -r requirements.txt
```

### Configuration
The service uses JSON configuration files in the `config/` directory:
- `products.json`: Product catalog with SKUs, names, prices, and currencies
- `tax_rates.json`: Tax rates for different regions

### Running the Service
```bash
# Using Makefile (recommended)
make run

# Or manually
python -m uvicorn main:app --host 0.0.0.0 --port 8000
```

### Running Tests
```bash
# Using Makefile (recommended)
make test

# Or manually
python -m pytest tests/ -v
```

## API Endpoints

### POST /price
Calculate pricing for a shopping cart with promotions and taxes.

**Request Example:**
```json
{
  "currency": "USD",
  "items": [
    {"sku": "SKU-APPLE", "qty": 3},
    {"sku": "SKU-BOOK", "qty": 2}
  ],
  "promotions": [
    {
      "type": "percent_off",
      "id": "PROMO10",
      "percent": 10,
      "min_cart_total": 0,
      "exclusion_group": "A"
    },
    {
      "type": "bxgy",
      "id": "B2G1A",
      "sku": "SKU-APPLE",
      "buy": 2,
      "get": 1
    }
  ],
  "tax_region": "IN-MH"
}
```

**Response Example:**
```json
{
  "currency": "USD",
  "subtotal": 41.00,
  "discounts_applied": [
    {"id": "PROMO10", "amount": 4.10},
    {"id": "B2G1A", "amount": 3.00}
  ],
  "tax": 3.31,
  "total": 40.21,
  "explanations": [
    "Applied 10% off",
    "Buy 2 Get 1 free on SKU-APPLE",
    "Tax 9% for IN-MH"
  ]
}
```

### GET /health
Health check endpoint returning service status.

### GET /metrics
Basic metrics endpoint for monitoring.

## Promotion Types

### Percent Off
- Applies a percentage discount to the cart total
- Optional `min_cart_total` requirement
- Optional `exclusion_group` for mutual exclusion

### Fixed Amount Off
- Applies a fixed dollar amount discount
- Optional `min_cart_total` requirement
- Optional `exclusion_group` for mutual exclusion

### Buy X Get Y (BXGY)
- Buy X items, get Y items free for a specific SKU
- Affects the quantity charged for that SKU
- Applied before percentage and fixed amount promotions

## Promotion Optimization

The service implements **intelligent algorithm selection** for finding the optimal combination of promotions:

### **Algorithm Selection**
- **Bitmask Approach** (≤6 promotions): Systematic generation of all combinations
- **Iterative DFS Approach** (>6 promotions): Intelligent pruning with no recursion overhead
- **Automatic Selection**: Chooses the best algorithm based on problem size

### **Optimization Process**
1. **Generate Combinations**: Uses selected algorithm to explore promotion combinations
2. **Pruning**: Skips invalid combinations (mutual exclusion conflicts, ineligible promotions)
3. **Evaluation**: Applies each valid combination and calculates final total
4. **Selection**: Chooses the combination with the lowest total cost
5. **Tie-breakers**: Fewer promotions, then lexicographically smallest promotion IDs

### **Why This Approach?**
- **Bitmask**: Efficient for small sets (2⁶ = 64 combinations is manageable)
- **Iterative DFS**: Better for large sets with intelligent pruning and no recursion overhead
- **Smart Selection**: Automatically chooses the right tool for the job

## Tax Calculation

Tax is calculated on the final subtotal after all promotions are applied. Supported regions:
- `IN-MH`: Maharashtra, India (9% GST)
- `US-CA`: California, USA (7.25% sales tax)
- `US-NY`: New York, USA (8.875% sales tax)

## Error Handling

The service provides comprehensive error handling:
- **400 Bad Request**: Input validation errors, unknown SKUs, invalid quantities
- **500 Internal Server Error**: Unexpected errors (no stack trace leakage)

## Configuration

Environment variables can be used to configure the service:
- `DEBUG`: Enable debug mode (default: false)
- `LOG_LEVEL`: Logging level (default: INFO)
- `MAX_PROMOTIONS`: Maximum number of promotions to process (default: 10)
- `MAX_CART_ITEMS`: Maximum number of cart items (default: 100)

## Project Structure

### Assignment Submission (Clean Core Application)
```
assignment_submission/
├── models/              # Domain models and API models
├── strategies/          # Promotion and tax calculation strategies
├── services/            # Business logic services
├── config/              # Configuration files
├── tests/               # Test suite
├── main.py             # FastAPI application entry point
├── cli.py              # Command-line interface
├── demo.py             # Interactive demo script
├── sample_batch.json   # Sample batch processing data
├── docker-compose.yml  # Multi-service deployment
├── Makefile            # DevOps automation
├── requirements.txt    # Python dependencies
└── pytest.ini         # Pytest configuration
```

### Interview Preparation Materials
```
interview_prep/
├── algorithm_comparison.py    # Algorithm performance comparison
├── benchmark.py               # Performance benchmarking tool
├── ITERATIVE_DFS_ANALYSIS.md  # Algorithm optimization analysis
├── TRADEOFF_ANALYSIS.md       # Design decision explanations
├── ASSIGNMENT_IMPLEMENTATION.md # Requirements coverage
├── TRANSFORMATION_SUMMARY.md   # Code evolution narrative
├── DEPLOYMENT.md              # Production deployment guide
├── performance_test.py        # Performance analysis
├── demo_with_debug.py         # Debug-enabled demonstration
└── env.example               # Environment configuration template
```

## Testing

The test suite covers:
- Happy path scenarios with multiple promotions
- Mutual exclusion group handling
- Minimum cart total eligibility
- BXGY promotion calculations
- Tax strategy variations
- Error cases and edge conditions

Run tests with:
```bash
python -m pytest tests/ -v
```

## Performance

The current implementation is optimized for small to medium promotion sets:
- **Small inputs (≤5 promotions)**: < 1ms
- **Medium inputs (≤8 promotions)**: ~1ms
- **Large inputs (≤10 promotions)**: ~2ms

For larger promotion sets, the service includes configurable limits to prevent performance degradation.

## Additional Tools & Features

### Command Line Interface (CLI)
```bash
# Interactive mode
python cli.py --interactive

# Single pricing calculation
python cli.py --cart "SKU-APPLE:3,SKU-BOOK:2" --promotions "percent_off,PROMO10,10,0,A"

# Batch processing
python cli.py --batch sample_batch.json

# Show help
python cli.py --help-promotions
```

### Performance Testing
```bash
# Available in ../interview_prep/ folder:
# - benchmark.py: Comprehensive performance benchmarking
# - algorithm_comparison.py: Algorithm comparison demo
# - ITERATIVE_DFS_ANALYSIS.md: Detailed algorithm analysis
```

### DevOps Automation
```bash
# View all available commands
make help

# Development workflow
make dev-setup

# Production preparation
make prod-prep

# Docker deployment
make docker-run
```

### Docker Deployment
```bash
# Start all services
docker-compose up -d

# View logs
docker-compose logs -f

# Stop services
docker-compose down
```

## Future Enhancements

- Database integration for product catalog and tax rates
- Caching layer for improved performance
- Greedy algorithm fallback for large promotion sets
- Advanced monitoring and observability
- Horizontal scaling capabilities
