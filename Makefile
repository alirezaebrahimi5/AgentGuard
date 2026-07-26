.PHONY: install api worker admin frontend test test-live test-postgres demo \
        db-up db-down db-shell db-reset compose-up compose-down

VENV ?= .venv
PY := $(VENV)/bin/python
PIP := $(VENV)/bin/pip

# Kept in step with backend/.env and docker-compose.yml.
PGUSER ?= agentguard
PGDATABASE ?= agentguard
PGPORT ?= 5433
TEST_DATABASE_URL ?= postgresql+asyncpg://agentguard:agentguard@localhost:$(PGPORT)/agentguard_test

install:
	python3 -m venv $(VENV)
	$(PIP) install -U pip
	$(PIP) install -r backend/requirements.txt
	$(PIP) install -e ./sdk
	$(PIP) install -r dashboard/requirements.txt

api:
	$(VENV)/bin/uvicorn app.main:app --reload --app-dir backend

worker:
	cd backend && ../$(VENV)/bin/celery -A app.worker.celery_app worker --loglevel=info

admin:
	@echo "Admin console: http://localhost:3000/admin  (run 'make frontend' first)"
	@echo "Legacy :8501 redirects there automatically if you still run Streamlit."
	cd dashboard && ../$(VENV)/bin/streamlit run streamlit_app.py

frontend:
	cd frontend && npm run dev

# Runs on in-memory SQLite: no server, no cleanup, a few seconds.
test:
	cd backend && ../$(VENV)/bin/pytest
	cd sdk && ../$(VENV)/bin/pytest

# The same suite against real Postgres, which is what deployments run on. Slower,
# because each test gets a fresh schema. Worth running before shipping anything
# that touches the database. Needs `make db-up` first.
test-postgres:
	@docker compose exec -T postgres \
		psql -U $(PGUSER) -d $(PGDATABASE) -c "DROP DATABASE IF EXISTS agentguard_test" >/dev/null
	@docker compose exec -T postgres \
		psql -U $(PGUSER) -d $(PGDATABASE) -c "CREATE DATABASE agentguard_test" >/dev/null
	cd backend && AGENTGUARD_TEST_DATABASE_URL="$(TEST_DATABASE_URL)" ../$(VENV)/bin/pytest

# Hits the real LLM provider. Needs GOOGLE_API_KEY in backend/.env or the environment.
test-live:
	cd backend && ../$(VENV)/bin/pytest -m live -v

demo:
	$(PY) examples/demo_agent.py

# --- Database -------------------------------------------------------------
# Just Postgres, so `make api` can run on the host against the same database
# the containers use.
db-up:
	docker compose up -d postgres
	@echo "Waiting for Postgres…"
	@until docker compose exec -T postgres pg_isready -U $(PGUSER) -d $(PGDATABASE) >/dev/null 2>&1; do sleep 1; done
	@echo "Postgres ready on localhost:$(PGPORT) (db: $(PGDATABASE), user: $(PGUSER))"

db-down:
	docker compose stop postgres

db-shell:
	docker compose exec postgres psql -U $(PGUSER) -d $(PGDATABASE)

# Destroys every row. The owner and console admin are recreated on next boot.
db-reset:
	docker compose down -v postgres
	$(MAKE) db-up

compose-up:
	docker compose up --build

compose-down:
	docker compose down
