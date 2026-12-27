UNAME := $(shell uname)
PROJECT_NAME=poker-bot

DOCKER_COMPOSE=docker compose -p $(PROJECT_NAME) -f docker-compose.yaml

all: help
up: ## Up project
	@echo "Up poker bot..."
	$(DOCKER_COMPOSE) up -d
cs-fix:
	@echo "Code style formatter..."
	$(DOCKER_COMPOSE) run python_bot_poker black ./
linter:
	@echo "Running pyright..."
	$(DOCKER_COMPOSE) run python_bot_poker pyright
webserver:
	@echo "Running uvicorn..."
	uvicorn asgi:app --host 0.0.0.0 --port 8000
frontend: ## Build the PWA served by the API using config.json's url_prefix (run after every update, before the API)
	cd frontend && npm ci && npm run build

PYTHON ?= python3
.PHONY: test frontend
test: ## Run isolated Telegram cash-game tests
	$(PYTHON) -m unittest discover -s tests -v
