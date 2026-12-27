# `make` runs the whole project. `make help` lists the other commands.
PY := .venv/bin/python
OLLAMA := http://localhost:11434
N ?= 6

.DEFAULT_GOAL := run
.NOTPARALLEL:
.PHONY: run help setup up models test day call show queries check results traces stop

run: setup up models test day queries  ## Everything: install, databases, models, tests, 10 calls, database queries
	@echo; echo "Done. Next: make call N=6 (play a customer), make stop (stop the databases)"

help:  ## List the commands
	@awk -F ':.*## ' '/^[a-z]+:.*## / {printf "  make %-9s %s\n", $$1, $$2}' Makefile

setup: .venv/.installed .env  ## Create .venv, install packages, create .env if missing

.venv/.installed: requirements.txt
	@test -x $(PY) || uv venv --python 3.12 .venv
	uv pip install --python $(PY) -r requirements.txt
	@touch $@

# Only when .env is missing, so a saved LangSmith key is never overwritten.
.env:
	cp .env.example .env

up:  ## Start PostgreSQL and MongoDB, and wait until they are ready
	@docker info >/dev/null 2>&1 || { echo "Docker is not running. Open Docker Desktop, then try again."; exit 1; }
	docker compose up -d --wait

models:  ## Check that Ollama is running and has both models
	@curl -sf -m 5 $(OLLAMA)/api/tags >/dev/null || { echo "Ollama is not running. Open the Ollama app, then try again."; exit 1; }
	@for m in llama3 nomic-embed-text; do ollama show $$m >/dev/null 2>&1 || ollama pull $$m || exit 1; done
	@echo "Models ready"

test: setup up  ## Automated tests (separate databases, no model needed)
	$(PY) -m pytest -q

day: setup up models  ## Call all 10 customers and build the schedule (resets the mock data)
	$(PY) -u -m voice_agent day

call: setup up models  ## Play one customer yourself, e.g. make call N=6 (resets the mock data)
	$(PY) -m voice_agent call $(N)

show: setup up  ## Print the schedule and the human queue
	@$(PY) -m voice_agent show

queries: up  ## Run the demo queries on PostgreSQL and MongoDB
	docker compose exec -T postgres psql -U repair < db/queries.sql
	docker compose exec -T mongo mongosh --quiet repair < db/mongo_queries.js

check: setup models  ## Check the FAQ and extraction with the real model
	$(PY) -m scripts.check_rag
	$(PY) -m scripts.check_extraction

results: setup up  ## Rewrite results/ from the databases (after make day)
	$(PY) -m scripts.export_results

traces: setup up models  ## Record the two LangSmith traces (needs a key in .env)
	$(PY) -m scripts.langsmith_traces

stop:  ## Stop the databases
	docker compose stop
