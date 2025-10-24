.PHONY: help setup db-up db-down db-restart db-logs db-shell pgadmin run test test-cov test-watch migration-create migration-upgrade migration-downgrade clean lint format security precommit

help:
	@echo "SmartQuote Backend - Available Commands:"
	@echo ""
	@echo "Setup:"
	@echo "  make setup              - Initial project setup"
	@echo ""
	@echo "Database:"
	@echo "  make db-up              - Start PostgreSQL database"
	@echo "  make db-down            - Stop PostgreSQL database"
	@echo "  make db-restart         - Restart PostgreSQL database"
	@echo "  make db-logs            - View database logs"
	@echo "  make db-shell           - Open PostgreSQL shell"
	@echo "  make pgadmin            - Open PgAdmin in browser"
	@echo ""
	@echo "Migrations:"
	@echo "  make migration-create   - Create new migration"
	@echo "  make migration-upgrade  - Run migrations"
	@echo "  make migration-downgrade- Rollback last migration"
	@echo ""
	@echo "Development:"
	@echo "  make run                - Run FastAPI application"
	@echo "  make format             - Format code with Black and isort"
	@echo "  make lint               - Run linters (flake8)"
	@echo "  make security           - Run security checks (Bandit)"
	@echo "  make precommit          - Run all pre-commit hooks"
	@echo ""
	@echo "Testing:"
	@echo "  make test               - Run tests"
	@echo "  make test-cov           - Run tests with coverage report"
	@echo "  make test-watch         - Run tests in watch mode"
	@echo ""
	@echo "Cleanup:"
	@echo "  make clean              - Clean up containers and volumes"

setup:
	@echo "Running initial setup..."
	python setup.py

db-up:
	docker-compose up -d postgres
	@echo "PostgreSQL is starting..."
	@timeout /t 5 /nobreak >nul 2>&1 || sleep 5
	@echo "Database is ready!"

db-down:
	docker-compose down

db-restart:
	docker-compose restart postgres

db-logs:
	docker-compose logs -f postgres

db-shell:
	docker-compose exec postgres psql -U smartquote_user -d smartquote_db

pgadmin:
	@echo "Opening PgAdmin at http://localhost:5050"
	@echo "Email: admin@smartquote.com"
	@echo "Password: admin123"
	@cmd /c start http://localhost:5050 2>nul || open http://localhost:5050 || xdg-open http://localhost:5050

migration-create:
	@set /p MESSAGE="Enter migration message: " && alembic revision --autogenerate -m "%MESSAGE%" || (read -p "Enter migration message: " MESSAGE && alembic revision --autogenerate -m "$$MESSAGE")

migration-upgrade:
	alembic upgrade head

migration-downgrade:
	alembic downgrade -1

run:
	uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

test:
	pytest tests/ -v

test-cov:
	pytest tests/ -v --cov=app --cov-report=html --cov-report=term-missing
	@echo "Coverage report generated in htmlcov/index.html"

test-watch:
	ptw -- tests/ -v

format:
	@echo "Formatting code with Black..."
	black app/ tests/
	@echo "Sorting imports with isort..."
	isort app/ tests/
	@echo "Code formatting complete!"

lint:
	@echo "Running Flake8..."
	flake8 app/ tests/ --max-line-length=100 --extend-ignore=E203,E501,W503,D100,D101,D102,D103,D104,D105,D106,D107,D202,D205,D400,D401,W291,E303
	@echo "Linting complete!"
	@echo ""
	@echo "Note: mypy is disabled due to SQLAlchemy Column type issues"
	@echo "You can run it manually with: mypy app/ --ignore-missing-imports"

security:
	@echo "Running Bandit security checks..."
	bandit -r app/ -c pyproject.toml
	@echo "Security check complete!"

precommit:
	@echo "Running all pre-commit hooks..."
	pre-commit run --all-files
	@echo "Pre-commit checks complete!"

clean:
	docker-compose down -v
	@echo "All containers and volumes removed"
	@if exist logs rmdir /s /q logs 2>nul || rm -rf logs 2>/dev/null || true
	@if exist htmlcov rmdir /s /q htmlcov 2>nul || rm -rf htmlcov 2>/dev/null || true
	@if exist .pytest_cache rmdir /s /q .pytest_cache 2>nul || rm -rf .pytest_cache 2>/dev/null || true
	@if exist .coverage del /f .coverage 2>nul || rm -f .coverage 2>/dev/null || true
	@echo "Cleanup complete!"
