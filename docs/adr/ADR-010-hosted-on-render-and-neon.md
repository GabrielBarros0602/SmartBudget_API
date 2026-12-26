# ADR-010: The API is hosted on Render, with its database on Neon

- **Status:** Accepted
- **Date:** 2026-12-26
- **Deciders:** Gabriel Barros

## Context

S5 publishes the API so that somebody can try it without installing anything. It
is a demonstration: few visitors, no income, and nobody on call.

- It has to cost nothing, or it will be turned off one day.
- The image and the migrations exist, and migrations run as a step of their own,
  never when the API starts ([ADR-004](ADR-004-migrations-run-explicitly.md)).
- PostgreSQL 19 is what the tests run on.
- A password hash takes 64 MiB, four at a time
  ([ADR-005](ADR-005-authentication.md)).

## Decision

The API runs on Render's free plan and the database on Neon's, both in Virginia:
Render has no region in South America, and every request crosses the distance to
the database more than once, but the distance to the user only once.

A push to `main` that passes every check is deployed by a job in GitHub Actions:

1. apply the migrations, from the runner;
2. ask Render to deploy that commit;
3. wait until `/health` answers with that commit;
4. run `scripts/demo.py` against the public address.

Render's own deploy on push is off. The service is described in `render.yaml`,
so its configuration is reviewed like code.

Registration stays open. The documentation asks for no real data.

## Alternatives considered

### Option A — Render, paid

- Pros: never sleeps, and runs a command before each deploy, which is where
  migrations would go.
- Cons: a monthly cost for as long as the project is on display.
- Why not chosen: what it buys is the first minute of a visit.

### Option B — Render for the database too

- Pros: one provider, and a private network between the two.
- Cons: a free database there expires 30 days after it is created.
- Why not chosen: it would have to be recreated every month.

### Option C — a virtual server

- Pros: full control, no sleeping, the same compose file as in development.
- Cons: certificates, updates, backups and a firewall become ours to maintain.
- Why not chosen: it is a second project, and an abandoned server is worse than
  none.

## Consequences

### Positive

- A commit that breaks a migration, or does not start, never replaces the one
  that is running, and the job says which step failed.
- What a visitor sees was used, end to end, right after it was published.

### Negative

- **The first request after fifteen minutes without any takes about a minute.**
- **A login takes seconds.** The free plan has a tenth of a CPU, on which one
  hash took 1.7 s when simulated.
- **A deploy that fails its last step is already published.** Going back is done
  by hand, on Render.
- The database address is kept in two places, Render and GitHub.

### Neutral

- **A migration meets the code of the version before it**, for as long as the
  deploy takes. It may add, but what it removes has to be unused already.
- The limit on login attempts trusts a header that Render's documentation does
  not describe, `CF-Connecting-IP`. It has to be proven on the published API that
  a client cannot forge it, and again if the host changes what is in front.
- The API uses the database with the role that owns it. A second role, without
  the right to change the schema, remains possible, as ADR-004 noted.

## Revisit triggers

- Somebody depends on the API, for whom a minute or a loss of data matters.
- Either free plan ends or shrinks.
- The API needs a second instance, which the free plan does not allow, and which
  [ADR-009](ADR-009-login-attempts-limited-by-address.md) does not support.
