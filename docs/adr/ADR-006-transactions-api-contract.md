# ADR-006: Transactions API contract — pagination, deletion and the monthly report

- **Status:** Accepted
- **Date:** 2026-12-25
- **Deciders:** Gabriel Barros

## Context

Block 2 of S2 exposes categories and transactions, and a monthly report over
them. Three choices are visible to every client, so changing one later breaks
whoever consumes the API: how a list is cut into pages, what deleting a
transaction means, and the shape of the report.

[ADR-002](ADR-002-data-modelling-foundations.md) already fixes how money and
dates travel, and [ADR-003](ADR-003-domain-model.md) that an amount is positive
with its direction in `kind`, and that a category with transactions cannot be
deleted.

The volume is one person's records: hundreds to a few thousand rows a year,
usually read one month at a time.

---

## Decision 1 — Lists are paged with `limit` and `offset`, and say the total

```json
{ "items": [], "total": 132 }
```

`limit` defaults to 50 and is at most 100. Every list has a total order, so two
pages of unchanged data never share a row or miss one.

### Alternative considered — cursor

The client sends back an opaque marker of the last row it saw.

- Pros: a row added while somebody pages neither repeats nor hides another; the
  last page costs as much as the first.
- Cons: no jumping to a page and no "page 2 of 7"; ordering by date needs a
  cursor over the date and the id together.
- Why not chosen: both advantages grow with a volume and a write rate that one
  person's records do not have.

### Consequences

- A row added or removed between two requests can repeat a row or hide one.
- Each list runs a second query, for the total.

---

## Decision 2 — Deleting a transaction removes the row

### Alternative considered — marking it as deleted

- Pros: can be undone, and leaves a trace.
- Cons: a new column, and a filter that every query over transactions has to
  carry. The report and the budgets are sums: one that forgets the filter is
  wrong by an amount nobody notices.
- Why not chosen: undoing was not asked for, and its price is paid by the
  numbers the project exists to get right.

### Consequences

- There is no undo. A client that wants a confirmation asks for it itself.
- ADR-003 stands: nothing deletes a transaction as a side effect, except
  deleting the whole account.

---

## Decision 3 — The report has one row per category, with both directions

```json
{
  "month": "2026-12",
  "income": "5000.00",
  "expense": "1830.45",
  "balance": "3169.55",
  "categories": [
    { "category_id": 3, "name": "Mercado", "income": "0.00", "expense": "830.45" }
  ]
}
```

Only categories with a transaction in the month appear.

### Alternative considered — one row per category and kind

- Pros: it is what `GROUP BY category_id, kind` returns.
- Cons: a category with both directions, such as a purchase and its refund,
  comes in two rows that every client has to join.
- Why not chosen: it hands each client work the query can do once.

### Consequences

- The totals are computed by the API, so no client adds money up, and none can
  do it with floating point.
- A client that shows categories without movement joins the report with the
  category list.

---

## Consequences

### Positive

- One envelope for every list, and no filter to remember in any sum.

### Negative

- Moving to cursors, or to an undo, would be a breaking change or a migration.

### Neutral

- A category with transactions has to be emptied one transaction at a time.
  ADR-003 left moving them all at once as an option; it is not built until
  something needs it.

## Revisit triggers

- Transactions start arriving in bulk, as with a CSV import, while clients page
  through them.
- One account's list is slow at its last page.
- An undo, or a history of changes, becomes a requirement.
