# Contributing to SmartBudget API

Solo project, but the conventions are enforced as if it were not. The commit
history is part of the deliverable: it should be possible to read it end to end
and understand both what the API does and why it was built that way.

Code, comments and commit messages are written in English.

## Commit convention

[Conventional Commits](https://www.conventionalcommits.org/), with the type set
below.

```
<type>(<scope>): <subject>

<body>

<footer>
```

### Types

| Type | Use for |
|---|---|
| `feat` | new behaviour visible to an API consumer |
| `fix` | corrects broken behaviour |
| `refactor` | changes structure without changing behaviour |
| `perf` | changes behaviour only in how fast or cheap it is |
| `test` | adds or changes tests, nothing else |
| `docs` | documentation, including ADRs and the roadmap |
| `build` | Dockerfile, dependency manifests, build configuration |
| `ci` | GitHub Actions workflows |
| `style` | formatting only, zero logic change |
| `chore` | anything that fits none of the above — repository plumbing |
| `revert` | reverts a previous commit |

`build`, `ci`, `perf`, `style` and `revert` extend the original six. The
distinction that matters most in practice is `build` versus `ci`: `build` is how
the artifact is produced, `ci` is what verifies it.

### Scopes

The scope is the area of this single-service repository that a change touches.
Required whenever a single area is touched.

| Scope | Area |
|---|---|
| `api` | the FastAPI service in general — routers, services, schemas, settings |
| `db` | models, migrations, repositories and queries |
| `auth` | authentication, authorization, ownership isolation |
| `deps` | dependency manifests |
| `adr` | architecture decision records |
| `roadmap` | sprint checklist |

Omit the scope only when a change genuinely spans the repository.

### Subject line

- Imperative mood: `add`, not `added` or `adds`
- Lowercase after the colon
- No trailing period
- 72 characters maximum
- English

### Body

Optional. Use it to say **why**, not what — the diff already says what. Wrap at
80 columns.

### Footer

Reference the architecture decision a commit implements:

```
Refs: ADR-002
```

This is the mechanism that keeps the code connected to its reasoning. Any commit
implementing a recorded decision carries the reference, so
`git log --grep "ADR-002"` shows every change that decision produced.

Breaking changes use `!` after the scope and a footer:

```
feat(api)!: rename the transaction field date to occurred_on

BREAKING CHANGE: clients sending "date" must send "occurred_on" instead.
```

### Examples

```
feat(db): add transaction model with amount as NUMERIC(12, 2)

Money stays exact end to end: the column is NUMERIC and the Python type is
Decimal, so the monthly aggregation cannot drift by cents.

Refs: ADR-002
```

```
build(deps): lock dependencies with uv pip compile
test(db): add transaction repository tests against real postgres
ci: run ruff, mypy and pytest on push and pull request
docs(adr): record how budget alerts are produced
fix(auth): filter transactions by owner in the repository layer
```

### Anti-patterns

- `wip`, `update files`, `changes`, `fix stuff` — say what changed
- One commit mixing a refactor with a feature — split it; the refactor goes first
- A commit that leaves the test suite red
- A single commit containing a whole sprint

## Architecture decisions

Every non-trivial architectural decision gets an ADR in
[`docs/adr/`](docs/adr/README.md).

## Branches and pull requests

`main` changes only through a pull request with `API checks` and
`Container checks` green. Nothing is committed to `main` directly, and branch
protection enforces it so the rule does not depend on memory.

Branch names use the commit types as prefixes:

```
feat/transaction-model
fix/env-file-discovery
docs/adr-003-budget-alerts
build/uv-lockfiles
```

The pull request title follows the commit convention, so the merged history
reads the same as the log:
`feat(db): add domain models for user, category, transaction and budget`.

**Merge with rebase, never squash.** Squashing collapses a branch into one
commit, which destroys the atomic history this project treats as a deliverable —
a four-commit branch becomes one opaque change. Rebase keeps each commit and
keeps the history linear. Enable *Allow rebase merging* and disable both
*Allow squash merging* and *Allow merge commits* in the repository settings, so
the wrong button is not there to press.

Do not enable *Require approvals* on a solo repository: GitHub refuses to let an
author approve their own pull request, so it would make every merge impossible
or force an admin bypass, which turns the rule into theatre.

## Dependencies

Declared in `requirements.in` and `requirements-dev.in`. Never edit the `.txt`
files by hand — they are generated.

```
uv pip compile --universal --python-version 3.15 requirements.in -o requirements.txt
uv pip compile --universal --python-version 3.15 requirements-dev.in -o requirements-dev.txt
pip install -r requirements-dev.txt
```

`requirements-dev.txt` includes the runtime dependencies, at the versions
`requirements.txt` pins, so one install gives a working development environment.
A runtime-only install — the future Docker image — uses `requirements.txt`
alone.

**That command does not update versions, and the failure is silent.**
`uv pip compile` reads the existing `.txt` as a preference and keeps every pin
that still satisfies the `.in`, so rerunning it after adding a package resolves
the new one and leaves the rest where they were. Run it expecting an update and
you get an empty diff and no error. Updating versions is a different command:

```
uv pip compile --universal --python-version 3.15 --upgrade requirements.in -o requirements.txt
uv pip compile --universal --python-version 3.15 --upgrade requirements-dev.in -o requirements-dev.txt
```

Use the plain form when an `.in` changed. Use `--upgrade` when the point is to
move.

CI reruns the plain form with the pinned `uv` and fails if either file changes.
That catches an `.in` edited without regenerating, and a hand edit that drops a
package or a marker. It does not catch a version moved by hand to another valid
one — one more reason never to edit the `.txt` files.

**Why uv resolves but pip installs.** Development happens on Windows; CI and the
runtime are Linux. A resolver that only sees the platform it runs on produces a
lockfile for that platform: resolved on Windows, this project's lockfile would
pin `tzdata` and `colorama` unconditionally and leave out `uvloop`, which only
installs on Linux. `--universal` emits environment markers instead, so one file
is correct on both:

```
uvloop==0.24.0 ; platform_python_implementation != 'PyPy' and sys_platform != 'cygwin' and sys_platform != 'win32'
```

`--python-version 3.15` matches `.python-version`, which is also what CI
installs and what `pyproject.toml` targets. Resolve for it and develop on it: an
interpreter one minor version off produces an environment the lockfile never
described.

Installation stays on plain `pip install -r`. `uv` is pinned in
`requirements-dev.in`, so it arrives with the dev dependencies and no global
install is needed.

## Sprint discipline

Development is governed by [`docs/ROADMAP.md`](docs/ROADMAP.md), and its header
holds the rules: a `Decidir:` item closes only when its ADR is committed, a
checkbox is ticked in the same commit that completes the item and only once the
work is on `origin`, and a sprint closes with its own commit —
`docs(roadmap): close S1`.

One checklist item is roughly one to three commits. If an item needs ten, it was
two items.

## Before every commit

The same checks CI runs, one per line so a failure says which one it was:

```
ruff format .
ruff check .
mypy
alembic upgrade head
alembic check
pytest --cov
```

CI runs `ruff format --check`, so unformatted code fails the build rather than
being fixed silently.

`pytest --cov` fails unless every line and branch of `app/` is covered. One that
cannot be tested takes a `# pragma: no cover` and a comment saying why, so
leaving it out is a decision a review can see. Plain `pytest` skips the check,
for running part of the suite.

The `alembic` lines and `pytest` need the database up (`docker compose up -d db`). CI
also runs `alembic downgrade base` then `upgrade head`; locally, never point a
downgrade at a database somebody is using.

### Integration tests

Tests marked `integration` run against PostgreSQL, in two databases the suite
**drops and recreates on every run**: `smartbudget_test`, built by the
migrations, and `smartbudget_models_test`, built from the models to compare the
two. They live on the server `DATABASE_URL` points at, and the development
database is never touched. Without PostgreSQL the run stops with an error rather
than skipping them; to leave them out:

```
pytest -m "not integration"
```

To use another server, set the `TEST_DATABASE_URL` environment variable (it is
not read from `.env`). Its database name has to end in `_test`, or the suite
refuses to run.

---

## Português

**Convenção de commits:** Conventional Commits com o conjunto de tipos acima. A
base original (`feat`, `fix`, `chore`, `docs`, `test`, `refactor`) foi ampliada
com `build`, `ci`, `perf`, `style` e `revert`. A distinção que mais importa na
prática é `build` contra `ci`: `build` é como o artefato é produzido, `ci` é o
que o verifica.

**Escopos** dizem qual área deste repositório de serviço único a mudança toca —
`api`, `db`, `auth`, `deps`, `adr`, `roadmap`. Sem escopo só quando a mudança
atravessa o repositório todo.

**Rodapé `Refs: ADR-002`** em todo commit que implementa uma decisão registrada.
É o mecanismo que mantém o código ligado ao raciocínio:
`git log --grep "ADR-002"` mostra tudo que aquela decisão produziu.

**Anti-patterns:** mensagem que não diz o que mudou, refactor misturado com
feature, commit que deixa a suíte vermelha, sprint inteiro num commit só.

**Branches e pull requests:** a `main` só muda por PR com `API checks` e
`Container checks` verdes, e a proteção da branch garante isso. Nome de branch
usa os tipos de commit como prefixo — `feat/transaction-model`,
`docs/adr-003-budget-alerts`. Título do PR segue a convenção de commit.

**Merge com rebase, nunca squash.** Squash colapsa a branch num commit só e
destrói o histórico atômico que este projeto trata como entregável. Desabilite
*Allow squash merging* e *Allow merge commits* nas configurações para o botão
errado não existir.

Não habilite *Require approvals* em repositório solo: o GitHub não deixa o autor
aprovar o próprio PR, então todo merge ficaria impossível ou dependeria de
bypass de admin.

**Dependências:** declaradas em `requirements.in` e `requirements-dev.in`; os
`.txt` são gerados e nunca editados à mão. O resolvedor é o `uv` em modo
universal com alvo 3.15, e a instalação continua
`pip install -r requirements-dev.txt`, que já traz as dependências de runtime
nas versões do `requirements.txt`. A forma simples do comando não atualiza
versões e não avisa; para mover versões, use `--upgrade`. O CI regenera os dois
arquivos e falha se algum mudar. Por quê: o desenvolvimento é em Windows e o
runtime é Linux, e um lockfile resolvido só no Windows deixaria o `uvloop` fora
do container.

**Disciplina de sprint:** o [`docs/ROADMAP.md`](docs/ROADMAP.md) governa o
desenvolvimento, e as regras estão no cabeçalho dele. Um item de checklist são um
a três commits; se precisar de dez, eram dois itens.

**Antes de cada commit:** `ruff format .`, `ruff check .`, `mypy`,
`alembic upgrade head`, `alembic check` e `pytest --cov`, que falha se a
cobertura de `app/` não for 100%, em linhas e desvios. O que não dá para testar
leva `# pragma: no cover` e um comentário dizendo por quê. O CI roda
`ruff format --check`, então código mal formatado falha o build em vez de ser
corrigido em silêncio.

**Testes de integração:** os marcados com `integration` rodam no PostgreSQL, em
dois bancos que a suíte **apaga e recria a cada execução**, `smartbudget_test` e
`smartbudget_models_test`; o banco de desenvolvimento não é tocado. Sem
PostgreSQL a execução para com erro. Para deixá-los de fora:
`pytest -m "not integration"`.

Código, comentários e mensagens de commit em inglês; o roadmap em português,
porque é instrumento de trabalho.
