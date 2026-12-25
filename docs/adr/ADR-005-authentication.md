# ADR-005: Authentication — argon2id passwords and a short-lived JWT

- **Status:** Accepted
- **Date:** 2026-12-24
- **Deciders:** Gabriel Barros

## Context

Every category, transaction and budget belongs to a user, so no endpoint of the
domain can be written before the API knows who is asking. Authentication was
planned for S3, after the transactions; it now opens S2, so that no
unauthenticated domain endpoint ever reaches `main` and no repository has to be
rewritten to filter by owner.

Two choices are expensive to change once accounts exist: how a password is
stored, and what a login returns.

What constrains them:

- The product is an API with no interface of its own. Its clients are scripts,
  the interactive documentation and whatever consumes it later.
- One service issues and verifies credentials.
- [ADR-002](ADR-002-data-modelling-foundations.md) makes its sequential keys
  depend on ownership checks, which depend on knowing the user.

---

## Decision 1 — Passwords are hashed with argon2id at 64 MiB, `t=3`, `p=4`

What protects a leaked password table is the cost of each guess. argon2id is
memory-hard: every parallel guess needs its own 64 MiB, which takes away most of
the advantage of a GPU running thousands of them. The parameters are the
defaults of `argon2-cffi`.

They are stored inside each hash, so they can be raised later without
invalidating existing passwords.

Measured on the development machine, verifying one password:

| | Memory | Time | 40 logins at once |
|---|---|---|---|
| `m=64 MiB, t=3, p=4` | 64 MiB | 100 ms | 2.5 GiB |
| `m=19 MiB, t=2, p=1` | 19 MiB | 29 ms | 0.74 GiB |

Forty is the number of threads the server runs endpoints on.

### Alternatives considered

#### argon2id at the OWASP minimum — `m=19 MiB, t=2, p=1`

- Pros: a third of the time and of the memory; fits a small server.
- Cons: each guess against a leaked table costs the attacker less too.
- Why not chosen: the number of hashes running at once can be bounded by
  limiting login attempts. The strength of a hash that has already leaked cannot
  be raised.

#### bcrypt

- Pros: the longest track record.
- Cons: it needs little memory, so it parallelises well on hardware built for
  guessing, and it handles no more than 72 bytes of a password.
- Why not chosen: it is weaker on the attack that leaked tables actually face.

A general-purpose hash such as SHA-256 was never an option: it is built to be
fast.

### Consequences

- **Simultaneous logins can exhaust the server's memory.** Limiting attempts is
  an open issue in the roadmap, to be closed before the API is published.
- A login costs about 100 ms by design, and more on a smaller server.

---

## Decision 2 — A login returns one JWT, valid for 30 minutes, and nothing else

The token is signed with HS256 and sent in the `Authorization` header. It
carries the user's id and its expiry. There is no refresh token and no session
table.

HS256 needs one shared secret, and that is enough: the service that signs is the
service that verifies.

### Alternative considered — a refresh token that can be revoked

A second, opaque token of 30 days, stored hashed and exchanged for new access
tokens.

- Pros: a session can be cancelled, and outlives 30 minutes without asking for
  the password again.
- Cons: a table, a refresh endpoint, a logout endpoint and the purge of expired
  rows.
- Why not chosen: it pays off when an interface keeps somebody signed in, and
  this product has none.

### Consequences

- **A stolen token works until it expires.** Nothing can cancel it sooner, short
  of changing the secret, which signs everybody out. Thirty minutes is what
  bounds the damage.
- Each request loads the user the token names, so a deleted account loses access
  at once.
- `SECRET_KEY` is required and has no default: a published default would let
  anybody sign a token. Under 32 bytes it is refused, the minimum RFC 7518 sets
  for HS256.

---

## Revisit triggers

- An interface that keeps people signed in is built — a revocable refresh token
  becomes worth its table.
- A token has to be cancelled before it expires, for whatever reason.
- A second service has to verify tokens — an asymmetric key would let it do so
  without being able to sign them.
- Logins on the real server take too long, or run out of memory with attempts
  already limited — revisit the argon2id parameters.
