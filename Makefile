# Atalhos para o ciclo de desenvolvimento. `make help` lista os alvos.
COMPOSE := docker compose
RUN_DEV := $(COMPOSE) run --rm --build

.DEFAULT_GOAL := help
.PHONY: help env up down logs ps build migrate revision coletar coletar-cpf coletar-id test lint fmt psql clean

help: ## Lista os alvos disponíveis
	@grep -E '^[a-zA-Z_-]+:.*?## ' $(MAKEFILE_LIST) \
		| awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-16s\033[0m %s\n", $$1, $$2}'

env: ## Cria o .env a partir do .env.example (não sobrescreve o existente)
	@test -f .env || (cp .env.example .env && echo "'.env' criado — preencha PORTAL_API_KEY")
	@test -f .env && echo ".env pronto"

up: env ## Sobe banco, migrations, API e coletor
	$(COMPOSE) up -d --build
	@echo "Swagger: http://localhost:$${API_PORT:-8000}/docs"

down: ## Para os serviços (preserva o volume do banco)
	$(COMPOSE) down

clean: ## Para os serviços e APAGA o volume do banco
	$(COMPOSE) down -v

ps: ## Estado dos serviços
	$(COMPOSE) ps

logs: ## Acompanha os logs de todos os serviços
	$(COMPOSE) logs -f

build: ## Reconstrói a imagem da aplicação
	$(COMPOSE) build

migrate: ## Aplica as migrations pendentes
	$(COMPOSE) run --rm migrate

revision: ## Gera uma migration por autogenerate (m="mensagem")
	@test -n "$(m)" || (echo 'uso: make revision m="descrição da mudança"' && exit 1)
	$(COMPOSE) run --rm \
		-v "$(CURDIR)/migrations:/app/migrations" \
		-v "$(CURDIR)/src:/app/src" \
		migrate alembic revision --autogenerate -m "$(m)"

coletar: ## Executa uma coleta sob demanda (uma passada e sai)
	$(COMPOSE) run --rm collector python -m api_demo.collector.cli coletar

coletar-cpf: ## Importa as viagens de um CPF (cpf=12345678900)
	$(COMPOSE) run --rm collector python -m api_demo.collector.cli por-cpf $(cpf)

coletar-id: ## Importa/atualiza uma viagem pelo id de origem (id=123)
	$(COMPOSE) run --rm collector python -m api_demo.collector.cli por-id $(id)

test: ## Roda a suíte de testes dentro do container
	$(RUN_DEV) --no-deps -e DB_WAIT=0 --entrypoint pytest tester

lint: ## Verifica estilo e imports (ruff)
	$(RUN_DEV) --no-deps -e DB_WAIT=0 --entrypoint ruff tester check src tests

fmt: ## Formata o código (ruff format)
	$(RUN_DEV) --no-deps -e DB_WAIT=0 --entrypoint ruff tester format src tests

psql: ## Abre um psql no banco do compose
	$(COMPOSE) exec db psql -U $${POSTGRES_USER:-api_demo} -d $${POSTGRES_DB:-api_demo}
