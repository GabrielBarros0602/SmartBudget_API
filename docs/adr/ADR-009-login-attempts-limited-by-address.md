# ADR-009: Login attempts are limited by address, in memory

- **Status:** Accepted
- **Date:** 2026-12-25
- **Deciders:** Gabriel Barros

## Context

Nothing stops somebody from guessing passwords. The bound on simultaneous
hashes only slows it, to about 40 guesses a second for each process, and
[ADR-005](ADR-005-authentication.md) left the limit to be decided before the API
is published. S5 publishes it.

- The host chosen for S5 runs a single process on its free plan, and stops it
  after fifteen minutes without requests.
- Registration costs a hash too, stores a row for good, and says whether an
  email already has an account.
- The API sends no email, so it cannot warn the owner of an account under
  attack, or let them unlock it.

## Decision

An address gets ten attempts in any fifteen minutes, shared between login and
registration. The next ones are answered `429`, with `Retry-After`, before any
password is hashed.

| Request | Counts |
|---|---|
| Login refused | yes |
| Login accepted | no |
| Registration, accepted or not | yes |
| Request that fails validation | no |

- **An attempt counts before the password is checked**, and is given back if the
  login works. Counting it after would let hundreds sent together all through.
- **A login that works gives back only itself.** Clearing the address's count
  would let somebody log in to an account of their own between guesses.
- **A refused request does not count**, so waiting always ends the refusal.
- **An IPv6 client is its /64 network**, the least a customer receives. By full
  address, one customer would have 2^64 of them to try from.

The count lives in the memory of the process.

## Alternatives considered

### Option A — by address, in a table

- Pros: survives a restart, and holds for any number of processes.
- Cons: a migration, a write for every guess, and a purge of old rows.
- Why not chosen: there is one process, and what it forgets when it stops for
  lack of requests is already fifteen minutes old.

### Option B — by account

- Pros: stops an attack on one account coming from many addresses.
- Cons: anybody who knows an email can lock its owner out, on purpose and for as
  long as they like. Without email there is no way to unlock it.
- Why not chosen: it hands a new attack to whoever cannot guess the password.

### Option C — at a proxy in front of the API

- Pros: refuses the request before it reaches the process.
- Cons: a proxy sees requests, not whether a login worked, and the rule would
  live outside the repository and its tests.
- Why not chosen: it can be added in front of this one, not in place of it.

## Consequences

### Positive

- One address can try 960 passwords a day against accounts whose shortest
  password has twelve characters. Before, it could try over three million.
- Refusing takes no thread for long, no hash and no connection to the database.

### Negative

- **An attack from many addresses is not stopped.** What protects an account
  from it is the length of its password.
- People behind one address, as in an office, share its ten attempts.
- A restart or a deploy forgets every count.

### Neutral

- **The limit is worth what the address is worth.** Behind a proxy the address
  is the proxy's, and everybody would share ten attempts. Reading the real one
  from a header the client can forge would leave no limit at all. Which header
  to trust belongs to the deploy, and has to be proven there.

## Revisit triggers

- The API runs in more than one process. Each would count on its own.
- Real users are refused for sharing an address.
- The API can send email, which makes a limit by account possible to undo.
