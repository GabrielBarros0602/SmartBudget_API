# ADR-007: Budget alerts are computed when a budget is read

- **Status:** Accepted
- **Date:** 2026-12-25
- **Deciders:** Gabriel Barros

## Context

S3 warns a user whose spending in a category approaches or reaches the month's
limit, at 80% and at 100%. [ADR-003](ADR-003-domain-model.md) fixes the ground:
one budget per category per month, compared against `expense` only.

Transactions are not append-only. They can be recorded late, corrected and
deleted ([ADR-006](ADR-006-transactions-api-contract.md)), and a budget's limit
can change, so spending crosses a threshold in both directions.

Nothing in the project sends a notification or runs outside a request.

## Decision

An alert is not stored. Reading a budget adds up what was spent in its category
and month, and answers it with a status:

| Status | Spent |
|---|---|
| `ok` | below 80% of the limit |
| `warning` | from 80% to just below 100% |
| `reached` | 100% or more |

```json
{
  "id": 7,
  "category_id": 3,
  "month": "2026-12",
  "limit_amount": "1000.00",
  "spent": "830.45",
  "status": "warning"
}
```

A threshold counts as crossed when spending is exactly on it: whoever spends
the whole limit is told so before the next purchase, not after it.

The comparison uses the exact amounts. The response carries no percentage: a
rounded one could read 80% beside the status `ok`.

## Alternatives considered

### Option A — store an event when a threshold is crossed

- Pros: keeps when it happened, and gives a notification something to be sent
  from, once.
- Cons: every correction, deletion or change of limit has to decide what
  becomes of the events already stored. Two simultaneous transactions can each
  see spending below the threshold, and neither records the crossing, unless
  they are made to wait for each other.
- Why not chosen: its advantages serve a history and notifications that do not
  exist, and its cost is an alert that can disagree with the transactions.

### Option B — a separate `/alerts` endpoint, still computed on read

- Pros: answers only what needs attention.
- Cons: a second endpoint over the same rows and the same rule.
- Why not chosen: a client already has the budgets, and picks the ones whose
  status is not `ok`.

## Consequences

### Positive

- An alert cannot be stale, repeated or lost.
- No new table, and no write to a budget when a transaction changes.

### Negative

- Nobody can ask when a limit was reached.
- Every read of a budget adds up its transactions.

### Neutral

- A refund recorded as income does not lower what was spent, as ADR-003
  decided.
- Copying the previous month's limits, which ADR-003 left as an option, is not
  built until something needs it.

## Revisit triggers

- Something has to be told about a crossing without asking: an email, a push or
  a webhook. That needs a stored event, which can be added beside this rule.
- Listing a month's budgets becomes slow.
- Users want thresholds of their own.
