---
id: RB-001
title: Database connection pool exhaustion
service: shoplite
tags: [database, postgres, connection-pool, timeouts, 500]
status: active
last_reviewed: 2026-11-20
owner: platform-team
---

# Database connection pool exhaustion

## Symptoms

- HTTP 500 responses with `TimeoutError` and a message mentioning the QueuePool limit.
- Requests are slow before they fail: they wait up to `pool_timeout` (5 s in ShopLite) for a free connection.
- `/metrics` shows `db_pool.checked_out` equal to `db_pool.size` (5 of 5).
- Often only endpoints that write (POST /orders) fail at first; reads fail once the pool is fully held.

## Likely causes

1. Long-running transactions holding connections, often waiting on row locks.
2. An external call (payment, email) made *inside* a database transaction.
3. A traffic spike larger than the pool can serve.
4. Connections leaked by code that never closes its session.

## Diagnosis

Check which queries are holding connections and for how long:

```sql
SELECT pid, state, now() - xact_start AS xact_age, wait_event_type, left(query, 80) AS query
FROM pg_stat_activity
WHERE datname = 'shop'
ORDER BY xact_age DESC NULLS LAST;

-- Who is blocking whom
SELECT blocked.pid AS blocked_pid, blocking.pid AS blocking_pid, left(blocking.query, 80) AS blocking_query
FROM pg_stat_activity blocked
JOIN pg_stat_activity blocking ON blocking.pid = ANY(pg_blocking_pids(blocked.pid));
```

A request that takes far longer than `pool_timeout` already had a connection and was waiting on a **lock**. `pool_timeout` does not limit lock waits.

## Mitigation

- Reduce load on the hot path if possible (pause batch jobs, rate-limit the endpoint).
- Terminating a stuck backend (`SELECT pg_terminate_backend(<pid>);`) is a **risky action** and needs approval from the incident commander.
- Do **not** simply raise `pool_size`. More connections than Postgres `max_connections` allows will make things worse, and the root cause stays.

## Long-term fixes

- Set `lock_timeout` and `statement_timeout` so a single slow transaction cannot hold a connection forever.
- Keep transactions short. Never call external services inside a transaction.

## Escalation

If the pool stays saturated for more than 10 minutes after mitigation, page the database owner (see on-call handbook).
