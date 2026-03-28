# Makefile for Pricing & Promotions Optimizer
# Demonstrates DevOps knowledge and automation

.PHONY: help install test run clean docker-build docker-run docker-stop docker-logs benchmark cli-demo format lint security-check

# Default target
help:
	@echo "🚀 Pricing & Promotions Optimizer - Available Commands"
	@echo "=================================================="
	@echo ""
	@echo "📦 Development:"
	@echo "  install        - Install dependencies"
	@echo "  test           - Run test suite"
	@echo "  run            - Start the service locally"
	@echo "  clean          - Clean up generated files"
	@echo ""
	@echo "🐳 Docker:"
	@echo "  docker-build   - Build Docker image"
	@echo "  docker-run     - Start services with Docker Compose"
	@echo "  docker-stop    - Stop all services"
	@echo "  docker-logs    - View service logs"
	@echo ""
	@echo "🔧 Tools:"
	@echo "  benchmark      - Run performance benchmarks"
	@echo "  algorithm-demo - Run algorithm comparison demo"
	@echo "  cli-demo       - Run CLI demo"
	@echo "  format         - Format code with black"
	@echo "  lint           - Run linting checks"
	@echo "  security-check - Check for security vulnerabilities"
	@echo ""
	@echo "📊 Monitoring:"
	@echo "  health-check   - Check service health"
	@echo "  metrics        - View service metrics"

# Development commands
install:
	@echo "📦 Installing dependencies..."
	pip install -r requirements.txt
	@echo "✅ Dependencies installed"

test:
	@echo "🧪 Running test suite..."
	python3 -m pytest tests/ -v
	@echo "✅ Tests completed"

run:
	@echo "🚀 Starting pricing service..."
	python3 -m uvicorn main:app --host 0.0.0.0 --port 8000 --reload

clean:
	@echo "🧹 Cleaning up..."
	find . -type f -name "*.pyc" -delete
	find . -type d -name "__pycache__" -delete
	find . -type f -name "*.log" -delete
	find . -type f -name "benchmark_results.json" -delete
	rm -rf .pytest_cache/
	rm -rf .coverage
	@echo "✅ Cleanup completed"

# Docker commands
docker-build:
	@echo "🐳 Building Docker image..."
	docker build -t pricing-optimizer .
	@echo "✅ Docker image built"

docker-run:
	@echo "🐳 Starting services with Docker Compose..."
	docker-compose up -d
	@echo "✅ Services started"
	@echo "🌐 Pricing Service: http://localhost:8000"
	@echo "📊 Prometheus: http://localhost:9090"
	@echo "📈 Grafana: http://localhost:3000 (admin/admin)"

docker-stop:
	@echo "🐳 Stopping services..."
	docker-compose down
	@echo "✅ Services stopped"

docker-logs:
	@echo "📋 Viewing service logs..."
	docker-compose logs -f

# Tool commands
benchmark:
	@echo "📊 Running performance benchmarks..."
	cd ../interview_prep && python3 benchmark.py --iterations 20
	@echo "✅ Benchmarks completed"

cli-demo:
	@echo "🖥️  Running CLI demo..."
	python3 cli.py --interactive

format:
	@echo "🎨 Formatting code..."
	black . --line-length 88
	@echo "✅ Code formatted"

lint:
	@echo "🔍 Running linting checks..."
	flake8 . --max-line-length=88 --ignore=E203,W503
	@echo "✅ Linting completed"

security-check:
	@echo "🔒 Checking for security vulnerabilities..."
	safety check
	@echo "✅ Security check completed"

# Monitoring commands
health-check:
	@echo "🏥 Checking service health..."
	curl -s http://localhost:8000/health | python3 -m json.tool

metrics:
	@echo "📊 Viewing service metrics..."
	curl -s http://localhost:8000/metrics | python3 -m json.tool

# Batch processing demo
batch-demo:
	@echo "📦 Running batch processing demo..."
	python3 cli.py --batch sample_batch.json

# Performance analysis
analyze-performance:
	@echo "📈 Analyzing performance results..."
	cd ../interview_prep && python3 benchmark.py --report-only

algorithm-demo:
	@echo "🔄 Running algorithm comparison demo..."
	cd ../interview_prep && python3 algorithm_comparison.py

# Development workflow
dev-setup: install format lint test
	@echo "✅ Development environment setup complete"

# Production preparation
prod-prep: clean test security-check docker-build
	@echo "✅ Production preparation complete"

# Quick start for development
quick-start: install run
	@echo "✅ Quick start completed - service running at http://localhost:8000"

# Full development cycle
dev-cycle: clean install format lint test run
	@echo "✅ Full development cycle completed"
