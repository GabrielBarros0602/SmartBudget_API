# ADR-008: Sequential IDs stay in the public API

- **Status:** Accepted
- **Date:** 2026-12-25
- **Deciders:** Gabriel Barros

## Context

[ADR-002](ADR-002-data-modelling-foundations.md) chose sequential `BIGINT` keys
and asked for the choice to be reopened when the API reaches untrusted
consumers. S5 publishes it with open registration, so that moment has come.

What changed since ADR-002 was written:

- The ownership filter it depended on exists. Every repository of a user's data
  goes through `OwnedRepository`, and somebody else's row answers `404`, the
  same as one that does not exist.
- The IDs are part of the contract: they are in the URLs, in the responses and
  in the `category_id` a client sends.

What is left to leak is volume. Each table has one sequence for every user, so
whoever records two transactions a day apart learns roughly how many the whole
service recorded in between.

## Decision

The API keeps exposing the sequential keys. ADR-002 stands as it is.

The volume of a public demonstration is not a secret worth a second identifier
on every table.

## Alternatives considered

### Option A — a random public ID beside the internal key

- Pros: reveals nothing about volume, and an ID cannot be guessed even if an
  ownership check is ever forgotten.
- Cons: a column and a unique index on three tables, a translation on every
  `category_id` that comes in or goes out, and a contract that changes.
- Why not chosen: its first advantage hides something harmless, and its second
  covers for a missing check, which has to be impossible anyway.

### Option B — a sequence for each user

- Pros: short IDs that reveal only the user's own volume.
- Cons: PostgreSQL has no such sequence. A counter for each user has to be
  locked on every insert.
- Why not chosen: it makes writes wait for each other to hide the same harmless
  number.

## Consequences

### Positive

- No migration, and no second identifier to keep apart from the first.

### Negative

- Anybody with an account can estimate how much the service is used.
- Once clients exist, moving to random IDs breaks them. This is the cheapest
  moment to do it, and it is being passed on purpose.

### Neutral

- Safety still depends entirely on the ownership filter, as ADR-002 recorded.

## Revisit triggers

- The volume of use becomes sensitive, as in a commercial service.
- A resource has to be shared by its link, without an account.
