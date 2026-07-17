.PHONY: install api worker admin frontend test demo seed compose-up compose-down

VENV ?= .venv
PY := $(VENV)/bin/python
PIP := $(VENV)/bin/pip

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

seed:
	curl -s -X POST -H "X-API-Key: agk_demo_local_key" "http://localhost:8000/admin/seed?force=true&runs=200" | $(PY) -m json.tool

test:
	cd backend && ../$(VENV)/bin/pytest
	cd sdk && ../$(VENV)/bin/pytest

demo:
	$(PY) examples/demo_agent.py

compose-up:
	docker compose up --build

compose-down:
	docker compose down
