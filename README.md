# SmartBudget API

[![CI](https://github.com/GabrielBarros0602/SmartBudget_API/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/GabrielBarros0602/SmartBudget_API/actions/workflows/ci.yml)
[![Python 3.15](https://img.shields.io/badge/python-3.15-3776AB)](.python-version)
[![License: MIT](https://img.shields.io/badge/license-MIT-green)](LICENSE)

A personal finance REST API for tracking transactions, categorising spending,
and enforcing monthly budgets with threshold alerts.

Built with Python, FastAPI and PostgreSQL, using a layered architecture and
documented architectural decisions.

> **Try it:** [the published API](https://smartbudget-api-k9y6.onrender.com/docs).
> The first request after fifteen idle minutes can take about a minute, because
> the free plan sleeps. It is a demonstration, so do not store real data in it.
> You can also run your own with [one command](#run-it). *Versão em português
> [mais abaixo](#smartbudget-api-português).*

---

## The problem

Instant payments changed how Brazilians spend money. In 2025, Pix moved
**R$ 35.36 trillion across 79.8 billion transactions** — a 33.6% jump over 2024
— and now regularly clears more than 300 million transfers in a single day.
Spending stopped being a handful of monthly card statements and became hundreds
of small, scattered, instant transfers.

Household finances did not keep up. The CNC's Peic survey put the share of
Brazilian families carrying debt at **80.4% in March 2026**, the highest in the
series since 2010, with **29.6%** holding overdue debt.

The tooling splits into two unsatisfying halves: manual spreadsheets, which are
accurate but abandoned within weeks, and closed consumer apps, which hold your
data and expose no programmable interface.

SmartBudget API is the missing middle: an open, well-tested back-end that owns
the hard part — categorisation, aggregation and budget rules — and leaves the
interface open to whatever consumes it.

## Features

| | Feature | Sprint |
|---|---|---|
| ☑ | Users and JWT authentication | S2 |
| ☑ | Transaction tracking (income / expense) | S2 |
| ☑ | Categories | S2 |
| ☑ | Monthly report with per-category aggregation | S2 |
| ☑ | Budgets with alerts at 80% and 100% of a category limit | S3 |
| ☑ | Login and registration attempts limited by address | S5 |
| ☑ | Password change, and account deletion with all its data | S5 |
| ☐ | Bank statement import (OFX) | S6 |
| ☐ | Automatic category for imported transactions | S6 |

## Tech stack

| Concern | Choice |
|---|---|
| Language | Python 3.15 |
| Web framework | FastAPI |
| Database | PostgreSQL 19 |
| ORM / migrations | SQLAlchemy + Alembic |
| Auth | argon2id passwords, 30-minute JWT |
| Tests | pytest, with every line and branch of `app/` covered |
| Lint / format | ruff |
| Type checking | mypy (strict) |
| Dependencies | pip, with uv as the resolver |
| Containers | Docker + docker-compose |
| CI / deploy | GitHub Actions |
| Hosting | Render, with the database on Neon ([ADR-010](docs/adr/ADR-010-hosted-on-render-and-neon.md)) |

## Architecture

Four layers, one direction of dependency:

```
router  →  service  →  repository  →  PostgreSQL
(HTTP)     (rules)     (persistence)
```

Two rules keep the structure honest:

- **Business rules live only in the service layer.** Not in routers, not in repositories.
- **Repositories are injected via `Depends`,** never instantiated inside a service.

The reasoning, the alternatives that were rejected, and the conditions under
which this should be reconsidered are recorded in
[ADR-001](docs/adr/ADR-001-layered-architecture.md).

### Project structure

```
app/
├── api/            routers — HTTP in, HTTP out
│   ├── health.py   liveness and readiness probes (unversioned, on purpose)
│   └── v1/         versioned domain routers
├── services/       business rules — the only place they may live
├── repositories/   database access — no rules
├── models/         SQLAlchemy models (database shape)
├── schemas/        Pydantic schemas (API contract shape)
├── core/           settings and cross-cutting concerns
└── main.py         application factory
alembic/            migrations
docs/adr/           architecture decision records
scripts/demo.py     the API used from outside, by a reader or by CI
tests/              unit tests, and integration/ against PostgreSQL
```

## Getting started

### Run it

Requires only Docker.

```powershell
git clone https://github.com/GabrielBarros0602/SmartBudget_API.git
cd SmartBudget_API

Copy-Item .env.example .env
# generate a key and paste it as SECRET_KEY in .env
docker run --rm python:3.15-slim python -c "import secrets; print(secrets.token_urlsafe(48))"

docker compose up --build
```

This starts the database, applies the migrations once and then starts the API.
Restarting the API does not migrate again
([ADR-004](docs/adr/ADR-004-migrations-run-explicitly.md)). The API answers at
`http://127.0.0.1:8000`.

### Five-minute tour

With everything running, in another terminal (Python 3.11 or newer, nothing to
install):

```powershell
python scripts/demo.py
```

It creates an account, limits a category to 1000.00, spends up to one cent short
of 80%, crosses both thresholds, makes two mistakes on purpose, reads the month's
report and deletes the account. Each request is printed with its answer:

```
=== One more cent, and the budget warns

POST /api/v1/transactions
  sent     {"category_id": 1, "kind": "expense", "amount": "0.01", "occurred_on": "2026-12-25"}
  answered 201 {"id": 3, "category_id": 1, "kind": "expense", "amount": "0.01", "occurred_on": "2026-12-25", "description": null}

GET /api/v1/budgets/1
  answered 200 {"id": 1, "category_id": 1, "month": "2026-12", "limit_amount": "1000.00", "spent": "800.00", "status": "warning"}
```

CI runs the same script against the containers, and against the published API
after each deploy, so what it shows is what the API does. With nothing running,
use the published one:

```powershell
python scripts/demo.py https://smartbudget-api-k9y6.onrender.com
```

By hand, with `curl` in Bash (Git Bash on Windows):

```bash
API=http://127.0.0.1:8000/api/v1
ANA='{"email": "ana@example.com", "password": "correct horse battery"}'

curl -s "$API/auth/register" -H "Content-Type: application/json" -d "$ANA"
TOKEN=$(curl -s "$API/auth/login" -H "Content-Type: application/json" -d "$ANA" |
  sed 's/.*"access_token":"\([^"]*\)".*/\1/')

curl -s "$API/categories" -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" -d '{"name": "Groceries"}'
curl -s "$API/categories" -H "Authorization: Bearer $TOKEN"
```

Every endpoint can also be tried at `http://127.0.0.1:8000/docs`: log in there,
copy the token and paste it under **Authorize**.

### Develop it

Requires Python 3.15+ and Docker. The API runs on the host, and only the
database in a container.

```powershell
git clone https://github.com/GabrielBarros0602/SmartBudget_API.git
cd SmartBudget_API

py -3.15 -m venv .venv
.\.venv\Scripts\Activate.ps1

pip install -r requirements-dev.txt
Copy-Item .env.example .env
# generate a key and paste it as SECRET_KEY in .env
python -c "import secrets; print(secrets.token_urlsafe(48))"

docker compose up -d db
alembic upgrade head

uvicorn app.main:app --reload
```

Migrations are not applied when the API starts. Run `alembic upgrade head`
yourself, once and after every pull that brings a new one, so a restart never
changes the schema ([ADR-004](docs/adr/ADR-004-migrations-run-explicitly.md)).

The API is then available at `http://127.0.0.1:8000`, with interactive docs at
`http://127.0.0.1:8000/docs`.

```powershell
# health check
curl http://127.0.0.1:8000/health

# tests and linting (pytest needs the database up)
pytest
ruff check .
ruff format .
mypy
```

The integration tests run in databases of their own, never the development one.
Without PostgreSQL, run `pytest -m "not integration"`; the details are in
[CONTRIBUTING.md](CONTRIBUTING.md#integration-tests).

### Changing dependencies

Edit `requirements.in` or `requirements-dev.in`, never the `.txt` files, and
regenerate the lockfiles with the commands in
[CONTRIBUTING.md](CONTRIBUTING.md#dependencies). Installation stays on pip;
`uv` is only the resolver, because development happens on Windows while the
runtime is Linux.

## Roadmap

Development is governed by [`docs/ROADMAP.md`](docs/ROADMAP.md) — a sprint
checklist, written in Portuguese as a working instrument, where every
architectural decision is an item that closes only once its ADR is committed.

## Contributing conventions

Commit format, scopes, ADR references, branches and pull requests are in
[CONTRIBUTING.md](CONTRIBUTING.md).

## Sources

- Pix transaction volume, 2025 — Banco Central do Brasil, via
  [Agência Brasil](https://agenciabrasil.ebc.com.br/economia/noticia/2025-12/pix-bate-recorde-e-supera-313-milhoes-de-transacoes-em-um-dia)
  and [Gazeta do Povo](https://www.gazetadopovo.com.br/economia/pix-bate-recorde-historico-e-movimenta-r-35-trilhoes/)
- Household indebtedness — CNC, *Pesquisa de Endividamento e Inadimplência do
  Consumidor* (Peic), March 2026: [pesquisascnc.com.br](https://pesquisascnc.com.br/pesquisa-peic/),
  reported by [CNN Brasil](https://www.cnnbrasil.com.br/economia/macroeconomia/cnc-endividamento-das-familias-atinge-novo-recorde-e-chega-a-80-4/)

## License

[MIT](LICENSE)

---

# SmartBudget API (Português)

Uma API REST de finanças pessoais para registrar transações, categorizar gastos
e controlar orçamentos mensais com alertas de limite.

Construída com Python, FastAPI e PostgreSQL, em arquitetura em camadas e com
decisões arquiteturais documentadas.

> **Experimente:** [a API publicada](https://smartbudget-api-k9y6.onrender.com/docs).
> A primeira requisição depois de quinze minutos parada pode levar cerca de um
> minuto, porque o plano grátis hiberna. É uma demonstração: não guarde dados
> reais nela.

## O problema

O pagamento instantâneo mudou a forma como o brasileiro gasta. Em 2025, o Pix
movimentou **R$ 35,36 trilhões em 79,8 bilhões de transações** — alta de 33,6%
sobre 2024 — e já ultrapassa 300 milhões de transferências em um único dia. O
gasto deixou de ser algumas faturas mensais e virou centenas de transferências
pequenas, instantâneas e dispersas.

O controle financeiro não acompanhou. A Peic/CNC registrou **80,4% das famílias
brasileiras endividadas em março de 2026**, o maior patamar da série histórica
iniciada em 2010, com **29,6%** com dívidas em atraso.

As ferramentas se dividem entre planilhas manuais — precisas, mas abandonadas em
poucas semanas — e aplicativos fechados, que retêm os dados do usuário e não
oferecem interface programável.

A SmartBudget API ocupa esse espaço: um back-end aberto e testado que resolve a
parte difícil (categorização, agregação e regras de orçamento) e deixa a
interface livre para quem for consumi-la.

## Arquitetura

Quatro camadas, uma única direção de dependência:

```
router  →  service  →  repository  →  PostgreSQL
(HTTP)     (regras)    (persistência)
```

Duas regras sustentam a estrutura:

- **Regras de negócio existem apenas na camada de serviço** — nunca em routers ou repositórios.
- **Repositórios são injetados via `Depends`**, nunca instanciados dentro do serviço.

O raciocínio completo, as alternativas descartadas e os critérios para
reavaliar a decisão estão em [ADR-001](docs/adr/ADR-001-layered-architecture.md).

## Como rodar

### Usar

Requer só o Docker.

```powershell
git clone https://github.com/GabrielBarros0602/SmartBudget_API.git
cd SmartBudget_API

Copy-Item .env.example .env
# gere uma chave e cole como SECRET_KEY no .env
docker run --rm python:3.15-slim python -c "import secrets; print(secrets.token_urlsafe(48))"

docker compose up --build
```

O comando sobe o banco, aplica as migrations uma vez e só então sobe a API, em
`http://127.0.0.1:8000`. Reiniciar a API não migra de novo
([ADR-004](docs/adr/ADR-004-migrations-run-explicitly.md)).

### Demonstração de cinco minutos

Com tudo rodando, em outro terminal (Python 3.11 ou mais novo, sem instalar
nada):

```powershell
python scripts/demo.py
```

O roteiro cria uma conta, limita uma categoria a 1000,00, gasta até um centavo
antes dos 80%, cruza os dois limiares, erra duas vezes de propósito, lê o
relatório do mês e apaga a conta, mostrando cada requisição com a resposta. O CI
roda o mesmo roteiro contra os contêineres e, depois de cada deploy, contra a API
publicada. Um exemplo da saída e os mesmos passos com `curl` estão
[na versão em inglês](#five-minute-tour).

Sem nada rodando, use a publicada:

```powershell
python scripts/demo.py https://smartbudget-api-k9y6.onrender.com
```

### Desenvolver

Requer Python 3.15+ e Docker. A API roda no host, e só o banco num contêiner.

```powershell
git clone https://github.com/GabrielBarros0602/SmartBudget_API.git
cd SmartBudget_API

py -3.15 -m venv .venv
.\.venv\Scripts\Activate.ps1

pip install -r requirements-dev.txt
Copy-Item .env.example .env
# gere uma chave e cole como SECRET_KEY no .env
python -c "import secrets; print(secrets.token_urlsafe(48))"

docker compose up -d db
alembic upgrade head

uvicorn app.main:app --reload
```

As migrations não rodam quando a API sobe: `alembic upgrade head` é um passo
seu, uma vez e depois de cada pull que trouxer migration nova.

Documentação interativa em `http://127.0.0.1:8000/docs`.

## Status

As transações, as categorias, o relatório e os orçamentos funcionam, estão
testados e publicados. Falta importar extratos (S6). O andamento fica em
[`docs/ROADMAP.md`](docs/ROADMAP.md), um checklist por sprint onde cada decisão
arquitetural só fecha quando o ADR correspondente está commitado.

## Mais informações

Esta seção cobre o essencial. O restante está na versão em inglês, no topo
deste arquivo — incluindo **as fontes das estatísticas citadas acima**:

[Features por sprint](#features) · [Stack completa](#tech-stack) ·
[Estrutura de pastas](#project-structure) · [Roadmap](docs/ROADMAP.md) ·
[Convenções de contribuição](CONTRIBUTING.md#português) ·
[Fontes](#sources)
