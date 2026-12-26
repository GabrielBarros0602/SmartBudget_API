# SmartBudget API — checklist de desenvolvimento

Documento de trabalho. Governa a ordem do desenvolvimento e o que conta como pronto.

Regras:

- Item que começa com **Decidir:** só está pronto quando o ADR está escrito e commitado — não
  quando o código funciona.
- **Um item só é marcado quando está no `origin`.** Escrito no disco não conta. O checkbox vira
  no mesmo commit que fecha o item, então este arquivo é sempre verdadeiro e
  `git log -p docs/ROADMAP.md` mostra exatamente quando cada coisa fechou.
- Sprint fecha com commit próprio, atualizando o status no cabeçalho: `docs(roadmap): close S1`.

Convenções de commit em [`../CONTRIBUTING.md`](../CONTRIBUTING.md). Decisões em
[`adr/`](adr/README.md).

**Repositório:** https://github.com/GabrielBarros0602/SmartBudget_API

---

## Pendências abertas

Questões conhecidas que não estão resolvidas. Vivem aqui para não depender de ninguém lembrar.
Fechar uma pendência é removê-la desta tabela no mesmo commit que a resolve.

| Pendência | Onde resolver |
|---|---|
| Nada bloqueia quem tenta adivinhar uma senha. O limite de quatro cálculos ao mesmo tempo só freia, a cerca de 40 tentativas por segundo por processo. Bloquear por conta pede uma tabela e deixa alguém trancar a conta de outra pessoa de propósito, então precisa de decisão | Antes de publicar a API |

---

## S0 — Estrutura do repositório · ✅ Concluído

- [x] Repositório criado e conectado ao remote
- [x] `requirements.txt` e `requirements-dev.txt`
- [x] Endpoint `GET /health`
- [x] README com definição do problema
- [x] ADR-001 → [ADR-001](adr/ADR-001-layered-architecture.md)
- [x] Histórico de commits limpo e atômico
- [x] `git push` para o origin

---

## S0.5 — Processo e qualidade · ✅ Concluído

Adotado do SyncaAI em outubro de 2026, com o S1 já em andamento. Vem antes do bloco 3 do S1
de propósito: o código de domínio nasce dentro do processo, em vez de ser trazido para ele
depois.

- [x] `CONTRIBUTING.md`: tipos de commit ampliados, escopos de serviço único, rodapé
      `Refs: ADR-00X`, anti-patterns, branches e pull requests
- [x] `docs/ROADMAP.md` como checklist governante, no lugar da tabela estática do README e do
      checklist do diário local, que não é versionado
- [x] Tabela de pendências abertas neste arquivo, com a coluna "onde resolver"
- [x] CI no GitHub Actions, em push na `main` e em pull request: `ruff check`,
      `ruff format --check` e `pytest`, com `DATABASE_URL` definida no ambiente
- [x] mypy strict, no CI e antes de cada commit
- [x] `main` protegida: pull request obrigatório com o check `API checks` verde, merge só por
      rebase, sem exigir aprovação
- [x] `GET /health/ready` com `SELECT 1` no banco, separado do liveness `GET /health`
- [x] `requirements.in` e `requirements-dev.in` compilados com
      `uv pip compile --universal --python-version 3.11`; o CI regenera e falha se algum
      arquivo mudar

**Por que `ruff format --check` e não `ruff format`:** código mal formatado deve falhar o
build, não ser corrigido em silêncio.

**Por que dois endpoints de saúde:** o orquestrador *reinicia* o container quando liveness
falha, e apenas *para de rotear tráfego* quando readiness falha. Um endpoint único que consulta
o banco faz uma oscilação de rede no PostgreSQL reiniciar a aplicação sem motivo.

**Por que `uv` em modo universal:** o desenvolvimento é em Windows e o runtime é Linux. Um
lockfile resolvido só para uma plataforma produz ambiente diferente no container — exatamente
a divergência que lockfile existe para evitar.

---

## S1 — Modelagem de domínio e banco de dados · ✅ Concluído

### Bloco 1 — Decisões · ✅

- [x] **Decidido:** dinheiro é `NUMERIC(12, 2)`, tratado como `Decimal`, nunca `float`
      → [ADR-002](adr/ADR-002-data-modelling-foundations.md)
- [x] **Decidido:** data da transação é `DATE`; carimbos de auditoria são `TIMESTAMPTZ` em UTC
      → [ADR-002](adr/ADR-002-data-modelling-foundations.md)
- [x] **Decidido:** chave primária `BIGINT` gerada como identity
      → [ADR-002](adr/ADR-002-data-modelling-foundations.md)

### Bloco 2 — Banco local e conexão · ✅

- [x] `docker-compose.yml` com PostgreSQL 18, volume nomeado e healthcheck
- [x] SQLAlchemy, Alembic e psycopg 3 nas dependências; variáveis do banco no `.env.example`
- [x] `Base`, engine e gerenciamento de sessão do SQLAlchemy
- [x] Sessão do banco como dependência do FastAPI (`get_db`) — mesmo padrão de injeção do
      `get_settings`

### Bloco 3 — Modelos e restrições · ✅

- [x] **Decidido:** valor sempre positivo com `kind` separado, `kind` como `VARCHAR` com
      `CHECK`, categoria com transações não pode ser apagada (`NO ACTION`), dono consistente
      entre tabelas por FK composta, orçamento como uma linha por categoria por mês
      → [ADR-003](adr/ADR-003-domain-model.md)
- [x] Modelar o domínio: `User`, `Category`, `Transaction`, `Budget`
- [x] Restrições no schema, não só no Python, até onde o domínio pedir: foreign keys,
      `NOT NULL`, `CHECK` em valores, unicidade composta (nome de categoria único por usuário),
      `ON DELETE CASCADE` explícito onde o filho não existe sem o pai, e índice funcional onde a
      unicidade recai sobre valor normalizado (`lower(email)`). Validação no Python vale para um
      caminho de código; constraint vale para todos, incluindo o `INSERT` manual e a importação
      de extrato do stretch
- [x] Índices nas colunas que o relatório mensal vai filtrar

### Bloco 4 — Migrations · ✅

- [x] **Decidido:** migrations rodam como passo explícito — à mão em desenvolvimento, passo do
      CI, comando avulso no deploy —, nunca no start do container nem da aplicação, para que um
      restart, inclusive o pedido pelo liveness, nunca mude o schema
      → [ADR-004](adr/ADR-004-migrations-run-explicitly.md)
- [x] Alembic inicializado, primeira migration gerada e aplicada
- [x] Migration verificada nos dois sentidos pelo CI: `upgrade`, `downgrade`, `upgrade`. Um
      `downgrade` que nunca rodou só se revela quebrado no dia em que é preciso; no CI a
      verificação deixa de ser passo manual e vira permanente
- [x] Harness de integração contra PostgreSQL, antecipado do S2: banco próprio
      (`smartbudget_test`), criado e migrado pela suíte e recusado se o nome não terminar em
      `_test`; marcador `integration`; sem PostgreSQL a suíte para e diz isso, em vez de pular.
      Antecipado porque as restrições e os índices do bloco 3 só fecham contra um banco migrado
- [x] Cada constraint do ADR-003 recusando uma linha inválida, testada contra o banco
- [x] Teste que compara cada constraint e índice migrado com o do model, pela definição que o
      PostgreSQL imprime. O `alembic check` não enxerga a expressão de um `CHECK`, e uma
      migration esquecida só apareceria sprints depois
- [x] `alembic check` no CI e piso de cobertura com `fail_under` no `pyproject.toml`, valor medido arredondado
      para baixo — piso contra regressão, não meta; subir é decisão deliberada

---

## S2 — Autenticação, transações e categorias · ✅ Concluído

A autenticação veio do S3 para cá, na frente das transações: toda linha do domínio tem dono, e
assim nenhum endpoint sem login chega à `main` e nenhum repositório é refeito para filtrar por
usuário. Os ADRs anteriores ainda citam o S3 para isso.

### Bloco 1 — Autenticação e isolamento por dono · ✅

- [x] **Decidido:** senha com argon2id, 64 MiB, `t=3`, `p=4` → [ADR-005](adr/ADR-005-authentication.md)
- [x] **Decidido:** o login devolve só um JWT de 30 minutos, HS256, sem refresh token
      → [ADR-005](adr/ADR-005-authentication.md)
- [x] Cadastro e login. O login responde igual, e em tempo parecido, para e-mail inexistente e
      para senha errada, para não revelar quais e-mails têm conta
- [x] Emissão e verificação de JWT
- [x] Dependência `get_current_user`
- [x] Erros de domínio mapeados para status HTTP num lugar só; nenhum serviço importa
      `HTTPException`. Serviço que conhece HTTP não pode ser chamado fora de uma requisição —
      por teste unitário ou por script — sem arrastar o FastAPI junto, e o mapeamento espalhado
      diverge: o mesmo erro vira `400` num endpoint e `422` no outro
- [x] **Classe base de repositório com escopo por dono, sem nenhum acessor sem escopo** — a
      query sem filtro de `user_id` não é expressável. Ataca a falha de segurança mais provável
      deste projeto: o usuário A ler `/transactions/42`, que pertence ao usuário B. Um filtro
      lembrado por cada serviço falha na primeira vez que alguém esquece; uma base que não
      oferece o caminho sem filtro não depende de memória. O ADR-002 já depende disso: as chaves
      sequenciais só são seguras com a checagem de dono

### Bloco 2 — Transações e categorias · ✅

- [x] **Decidido:** listas com `limit`/`offset` e total; apagar uma transação remove a linha; o
      relatório tem uma linha por categoria, com receita e despesa
      → [ADR-006](adr/ADR-006-transactions-api-contract.md)
- [x] Schemas Pydantic: `Create` / `Update` / `Read` por entidade
- [x] Repositórios: implementações SQLAlchemy, injetadas via `Depends`
- [x] Serviços com as regras de verdade
- [x] Routers conectados ao `api/v1/router.py`
- [x] Endpoint de relatório mensal — agregação por categoria
- [x] Testes de integração dos repositórios contra PostgreSQL real, sobre o harness do bloco 4
      do S1, marcados como `integration` para poderem ser desmarcados com
      `pytest -m "not integration"`. Sessão falsa não pega o que importa aqui —
      constraint violada, `NUMERIC` arredondando, agregação mensal sobre `DATE` —, e o marcador
      mantém a suíte rápida rodando sem Docker
- [x] Paginação nos endpoints de listagem
- [x] Transação com data futura é recusada: `occurred_on` registra o que já aconteceu, e a regra
      pega erros como 2062 no lugar de 2026. "Hoje" é a data em `America/Sao_Paulo`. É regra de
      serviço, não `CHECK`: uma condição com `current_date` não é imutável

---

## S3 — Orçamentos e alertas · ✅ Concluído

- [x] Entidade `Budget`: limite por categoria por mês
- [x] **Decidido:** os alertas são calculados na leitura do orçamento, não gravados como eventos
      → [ADR-007](adr/ADR-007-budget-alerts-computed-on-read.md)
- [x] Lógica dos limiares de 80% e 100%, testada nos valores de fronteira

---

## S4 — Testes, CI, Docker, acabamento · ✅ Concluído

- [x] Pirâmide de testes: unitários com repositório falso para os serviços que têm regra,
      integração para repositórios (PostgreSQL real, existentes desde o S2), e o `scripts/demo.py`
      de ponta a ponta no CI, contra os contêineres
- [x] Cobertura medida e reportada. **Decidido:** a meta é 100% de `app/`, em linhas e desvios. É o
      valor já medido, e assim deixar uma linha sem teste vira uma decisão escrita ao lado dela,
      em vez de uma folga que ninguém nota
- ~~GitHub Actions: ruff + pytest a cada push~~ → antecipado para o S0.5
- [x] `Dockerfile` multi-stage (build vs runtime), usuário não-root
- [x] `docker compose up` sobe API + banco num comando só. As migrations rodam num serviço à parte,
      uma vez, antes da API ([ADR-004](adr/ADR-004-migrations-run-explicitly.md))
- [x] README: badges, roteiro de demo de 5 minutos, screenshot ou passo a passo com `curl`
- [x] Auditoria final: sem placeholder, sem código morto, sem bloco comentado

---

## S5 — Publicação (v1.0.0)

- [ ] Limite de tentativas por IP, em memória, no login e no cadastro, com ADR. Vale para um
      processo só e não barra um ataque vindo de muitos IPs. Fecha a pendência da adivinhação de
      senhas
- [ ] Apagar a própria conta, com tudo o que é dela, e trocar a senha. Senha esquecida continua sem
      recuperação, porque a API não envia e-mail
- [ ] Preparo para a internet: limite de tamanho das requisições, `/` levando a `/docs`, IP real do
      cliente atrás do proxy e conexão com um banco que hiberna
- [x] **Decidido:** os IDs sequenciais continuam na API pública
      → [ADR-008](adr/ADR-008-sequential-ids-stay-public.md)
- [ ] Deploy no Render, com banco no Neon, e ADR da hospedagem. As migrations rodam antes, num passo
      à parte, e o `scripts/demo.py` confere a URL pública depois. O cadastro fica aberto, com aviso
      para não usar dados reais
- [ ] Release 1.0.0: versão, tag e URL no README

**Antes de divulgar a URL:** provar que o cliente não consegue falsificar o IP que o limite usa. Se
conseguir, o limite não existe.

---

## S6 — Importação de extrato (v1.1.0)

- [ ] **Decidir:** contrato da importação de OFX: transação repetida, linha inválida, data futura e
      paginação enquanto as transações chegam (o ADR-006 manda rever)
- [ ] Migration que permite reconhecer uma transação já importada
- [ ] Importar um arquivo OFX, com teste de arquivo repetido e de duas importações simultâneas
- [ ] Categorização automática: reaproveita a categoria da última transação com a mesma
      descrição
- [ ] Release 1.1.0

---

## Fora do escopo

- **Metas de economia:** mais uma entidade, com pouco ganho sobre os orçamentos
- **Importação de CSV:** cada banco usa as próprias colunas, enquanto o OFX é um formato só
