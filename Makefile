.PHONY: help install install-dev clean test lint format security docker-build docker-up docker-down docs benchmark

# Variables
PYTHON := python3
PIP := $(PYTHON) -m pip
PROJECT_NAME := zero-trust-network-mesh-analyzer
DOCKER_IMAGE := $(PROJECT_NAME):latest
DOCKER_REGISTRY := yourusername
SRC_DIR := src
TEST_DIR := tests
DOCS_DIR := docs

# Colors for output
RED := \033[0;31m
GREEN := \033[0;32m
YELLOW := \033[1;33m
NC := \033[0m # No Color

# Default target
help: ## Show this help message
	@echo "$(GREEN)Zero-Trust Network Mesh Analyzer - Makefile Commands$(NC)"
	@echo ""
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | sort | awk 'BEGIN {FS = ":.*?## "}; {printf "$(YELLOW)%-20s$(NC) %s\n", $$1, $$2}'

install: ## Install production dependencies
	@echo "$(GREEN)Installing production dependencies...$(NC)"
	$(PIP) install --upgrade pip setuptools wheel
	$(PIP) install -r requirements.txt
	$(PIP) install -e .

install-dev: ## Install development dependencies
	@echo "$(GREEN)Installing development dependencies...$(NC)"
	$(PIP) install --upgrade pip setuptools wheel
	$(PIP) install -r requirements-dev.txt
	$(PIP) install -e .
	pre-commit install

clean: ## Clean build artifacts and cache
	@echo "$(RED)Cleaning build artifacts...$(NC)"
	rm -rf build/
	rm -rf dist/
	rm -rf *.egg-info
	rm -rf .eggs/
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
	find . -type f -name "*.pyc" -delete
	find . -type f -name "*.pyo" -delete
	find . -type f -name "*.coverage" -delete
	find . -type d -name ".pytest_cache" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name ".mypy_cache" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name "htmlcov" -exec rm -rf {} + 2>/dev/null || true
	find . -type f -name "coverage.xml" -delete

test: ## Run all tests with coverage
	@echo "$(GREEN)Running tests with coverage...$(NC)"
	pytest $(TEST_DIR) \
		--cov=$(SRC_DIR)/zero_trust_analyzer \
		--cov-report=term-missing \
		--cov-report=html \
		--cov-report=xml \
		--cov-fail-under=80

test-unit: ## Run unit tests only
	@echo "$(GREEN)Running unit tests...$(NC)"
	pytest $(TEST_DIR)/unit -v

test-integration: ## Run integration tests only
	@echo "$(GREEN)Running integration tests...$(NC)"
	pytest $(TEST_DIR)/integration -v

test-e2e: ## Run end-to-end tests only
	@echo "$(GREEN)Running end-to-end tests...$(NC)"
	pytest $(TEST_DIR)/e2e -v

test-coverage: ## Generate test coverage report
	@echo "$(GREEN)Generating coverage report...$(NC)"
	pytest --cov=$(SRC_DIR)/zero_trust_analyzer --cov-report=html
	@echo "Coverage report generated in htmlcov/index.html"

lint: ## Run linting tools
	@echo "$(GREEN)Running linters...$(NC)"
	black --check $(SRC_DIR) $(TEST_DIR)
	isort --check-only $(SRC_DIR) $(TEST_DIR)
	flake8 $(SRC_DIR) $(TEST_DIR)
	mypy $(SRC_DIR)
	pylint $(SRC_DIR)

format: ## Format code with black and isort
	@echo "$(GREEN)Formatting code...$(NC)"
	black $(SRC_DIR) $(TEST_DIR)
	isort $(SRC_DIR) $(TEST_DIR)

security: ## Run security checks
	@echo "$(GREEN)Running security checks...$(NC)"
	bandit -r $(SRC_DIR) -f json -o bandit-report.json
	safety check --json --output safety-report.json
	@echo "$(GREEN)Security reports generated$(NC)"

type-check: ## Run type checking with mypy
	@echo "$(GREEN)Running type checks...$(NC)"
	mypy $(SRC_DIR) --strict

docker-build: ## Build Docker image
	@echo "$(GREEN)Building Docker image...$(NC)"
	docker build -t $(DOCKER_IMAGE) \
		--build-arg BUILD_DATE=$$(date -u +'%Y-%m-%dT%H:%M:%SZ') \
		--build-arg VCS_REF=$$(git rev-parse --short HEAD) \
		--build-arg VERSION=1.0.0 \
		.

docker-push: ## Push Docker image to registry
	@echo "$(GREEN)Pushing Docker image to registry...$(NC)"
	docker tag $(DOCKER_IMAGE) $(DOCKER_REGISTRY)/$(DOCKER_IMAGE)
	docker push $(DOCKER_REGISTRY)/$(DOCKER_IMAGE)

docker-up: ## Start Docker Compose services
	@echo "$(GREEN)Starting Docker Compose services...$(NC)"
	docker-compose up -d
	@echo "$(GREEN)Services started. Access the application at http://localhost:8000$(NC)"

docker-down: ## Stop Docker Compose services
	@echo "$(RED)Stopping Docker Compose services...$(NC)"
	docker-compose down

docker-logs: ## Show Docker Compose logs
	docker-compose logs -f

docker-clean: ## Clean Docker resources
	@echo "$(RED)Cleaning Docker resources...$(NC)"
	docker-compose down -v
	docker system prune -f

docs: ## Build documentation
	@echo "$(GREEN)Building documentation...$(NC)"
	cd $(DOCS_DIR) && make clean && make html
	@echo "$(GREEN)Documentation built in $(DOCS_DIR)/_build/html$(NC)"

docs-serve: ## Serve documentation locally
	@echo "$(GREEN)Serving documentation at http://localhost:8080$(NC)"
	cd $(DOCS_DIR)/_build/html && python -m http.server 8080

benchmark: ## Run performance benchmarks
	@echo "$(GREEN)Running benchmarks...$(NC)"
	python benchmarks/run_benchmarks.py

profile: ## Profile the application
	@echo "$(GREEN)Profiling application...$(NC)"
	python -m cProfile -o profile.stats scripts/profile_analyzer.py
	python -m pstats profile.stats

deps-check: ## Check for outdated dependencies
	@echo "$(GREEN)Checking for outdated dependencies...$(NC)"
	pip list --outdated

deps-update: ## Update dependencies
	@echo "$(GREEN)Updating dependencies...$(NC)"
	pip install --upgrade -r requirements.txt

pre-commit: ## Run pre-commit hooks
	@echo "$(GREEN)Running pre-commit hooks...$(NC)"
	pre-commit run --all-files

ci: lint test security ## Run CI pipeline locally
	@echo "$(GREEN)CI pipeline completed successfully!$(NC)"

dev: ## Start development environment
	@echo "$(GREEN)Starting development environment...$(NC)"
	docker-compose up -d postgres redis
	uvicorn zero_trust_analyzer.api.server:app --reload --host 0.0.0.0 --port 8000

run: ## Run the application
	@echo "$(GREEN)Starting Zero-Trust Network Mesh Analyzer...$(NC)"
	ztna analyze --network 192.168.1.0/24 --mode real-time

api: ## Start API server
	@echo "$(GREEN)Starting API server...$(NC)"
	uvicorn zero_trust_analyzer.api.server:app --host 0.0.0.0 --port 8000 --workers 4

celery-worker: ## Start Celery worker
	@echo "$(GREEN)Starting Celery worker...$(NC)"
	celery -A zero_trust_analyzer.tasks worker --loglevel=info

celery-beat: ## Start Celery beat
	@echo "$(GREEN)Starting Celery beat...$(NC)"
	celery -A zero_trust_analyzer.tasks beat --loglevel=info

flower: ## Start Flower for Celery monitoring
	@echo "$(GREEN)Starting Flower...$(NC)"
	celery -A zero_trust_analyzer.tasks flower --port=5555

migrate: ## Run database migrations
	@echo "$(GREEN)Running database migrations...$(NC)"
	alembic upgrade head

migrate-create: ## Create new migration
	@echo "$(GREEN)Creating new migration...$(NC)"
	@read -p "Enter migration message: " msg; \
	alembic revision --autogenerate -m "$$msg"

db-reset: ## Reset database
	@echo "$(RED)Resetting database...$(NC)"
	alembic downgrade base
	alembic upgrade head

shell: ## Start IPython shell with app context
	@echo "$(GREEN)Starting IPython shell...$(NC)"
	ipython -i scripts/shell_context.py

version: ## Show version
	@echo "$(GREEN)Zero-Trust Network Mesh Analyzer v1.0.0$(NC)"

.DEFAULT_GOAL := help