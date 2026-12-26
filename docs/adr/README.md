# Architecture Decision Records

Every non-trivial architectural decision in this project is recorded here, so
the *reasoning* survives even when the code changes.

| ID | Title | Status | Date |
|----|-------|--------|------|
| [ADR-001](ADR-001-layered-architecture.md) | Layered architecture (router → service → repository) | Accepted | 2026-08-04 |
| [ADR-002](ADR-002-data-modelling-foundations.md) | Data modelling foundations — money, dates and primary keys | Accepted | 2026-08-05 |
| [ADR-003](ADR-003-domain-model.md) | Domain model — amount sign, ownership and deletion | Accepted | 2026-10-28 |
| [ADR-004](ADR-004-migrations-run-explicitly.md) | Migrations run as an explicit step, never on start | Accepted | 2026-10-28 |
| [ADR-005](ADR-005-authentication.md) | Authentication — argon2id passwords and a short-lived JWT | Accepted | 2026-12-24 |
| [ADR-006](ADR-006-transactions-api-contract.md) | Transactions API contract — pagination, deletion and the monthly report | Accepted | 2026-12-25 |
| [ADR-007](ADR-007-budget-alerts-computed-on-read.md) | Budget alerts are computed when a budget is read | Accepted | 2026-12-25 |
| [ADR-008](ADR-008-sequential-ids-stay-public.md) | Sequential IDs stay in the public API | Accepted | 2026-12-25 |
| [ADR-009](ADR-009-login-attempts-limited-by-address.md) | Login attempts are limited by address, in memory | Accepted | 2026-12-25 |
| [ADR-010](ADR-010-hosted-on-render-and-neon.md) | The API is hosted on Render, with its database on Neon | Accepted | 2026-12-26 |

Use [ADR-000-template.md](ADR-000-template.md) as the starting point for a new record.

## Conventions

- One file per decision, numbered sequentially, never renumbered.
- ADRs are immutable once accepted. To change a decision, write a new ADR that
  supersedes the old one and update the old one's status to `Superseded by ADR-XXX`.
- Statuses: `Proposed` → `Accepted` → `Superseded` / `Deprecated`.
