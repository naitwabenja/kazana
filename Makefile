.PHONY: help install lint test build clean dev-backend dev-frontend dev-infra

help:
	@echo "Kazana - AI-Powered Skills Marketplace"
	@echo ""
	@echo "Usage:"
	@echo "  make install       Install all dependencies"
	@echo "  make dev-backend   Start backend services in dev mode"
	@echo "  make dev-frontend  Start frontend in dev mode"
	@echo "  make dev-infra     Start infrastructure (DBs, queues)"
	@echo "  make lint          Run linters"
	@echo "  make test          Run all tests"
	@echo "  make build         Build all services"
	@echo "  make clean         Clean build artifacts"

install:
	cd backend && poetry install
	cd frontend && npm install

dev-infra:
	docker compose up -d postgres redis mongodb neo4j

dev-backend:
	cd backend/services/gateway && uvicorn app.main:app --reload --port 8000

dev-frontend:
	cd frontend && npm run dev

lint:
	cd backend && ruff check .
	cd backend && mypy .
	cd frontend && npm run lint

test:
	cd backend && pytest
	cd frontend && npm run test

build:
	cd backend && poetry build
	cd frontend && npm run build

clean:
	find . -type d -name "__pycache__" -exec rm -rf {} +
	find . -type d -name ".next" -exec rm -rf {} +
	find . -type d -name "dist" -exec rm -rf {} +
	find . -type d -name ".venv" -exec rm -rf {} +
	find . -type d -name "node_modules" -exec rm -rf {} +