.PHONY: help backend-install agents-install frontend-install \
        backend-dev agents-dev frontend-dev \
        lint test-offline test-backend test-agents \
        migrate-db deploy-whatif deploy clean

help:
	@echo "GSK Enterprise AI Platform — common tasks"
	@echo "  backend-install    Install backend deps (editable, with dev extras)"
	@echo "  agents-install     Install agents deps (editable, with dev extras)"
	@echo "  frontend-install   npm ci for the frontend"
	@echo "  backend-dev        Run the FastAPI backend on :8000"
	@echo "  agents-dev         Run the LangGraph agents worker"
	@echo "  frontend-dev       Run the Next.js dev server on :3000"
	@echo "  lint               Ruff (backend+agents) + ESLint/tsc (frontend)"
	@echo "  test-offline       Run every test that needs no live Azure environment"
	@echo "  migrate-db         Run Alembic migrations against AZURE_POSTGRES_HOST"
	@echo "  deploy-whatif ENV=dev   Bicep what-if for the given environment"
	@echo "  deploy ENV=dev          Deploy the landing zone for the given environment"

backend-install:
	cd backend && pip install -e ".[dev]"

agents-install:
	cd agents && pip install -e ".[dev]"

frontend-install:
	cd frontend && npm ci

backend-dev: backend-install
	cd backend && python -m uvicorn api.main:app --reload --app-dir src --port 8000

agents-dev: agents-install
	cd agents && python -m worker

frontend-dev: frontend-install
	cd frontend && npm run dev

lint:
	cd backend && ruff check src
	cd agents && ruff check src
	cd frontend && npm run lint && npm run typecheck

test-offline: backend-install agents-install
	cd backend && pytest tests/unit tests/integration tests/api
	cd agents && pytest tests

test-backend: backend-install
	cd backend && pytest tests/unit tests/integration tests/api -v

test-agents: agents-install
	cd agents && pytest tests -v

migrate-db: backend-install
	cd backend && alembic upgrade head

deploy-whatif:
	./infrastructure/scripts/deploy-landing-zone.sh $(ENV) --what-if

deploy:
	./infrastructure/scripts/deploy-landing-zone.sh $(ENV)

clean:
	find . -type d -name __pycache__ -not -path "*/node_modules/*" -exec rm -rf {} +
	find . -type d -name .pytest_cache -exec rm -rf {} +
	rm -rf frontend/.next frontend/node_modules
