---
id: RB-003
title: Slow database queries and high latency
service: shoplite
tags: [database, latency, performance, postgres]
status: active
last_reviewed: 2026-11-19
owner: platform-team
---

# Slow database queries and high latency

## Symptoms
* Requests succeed (200) but p50 latency is far above the baseline.
* No errors at first. Under load, latency roughly doubles because requests queue for the 5 pool connections.
* If it gets worse, requests start failing with pool timeouts (see RB-001).

## Diagnosis
Measure latency at each layer to find where the time goes:

| Layer | How to measure | Healthy value |
|---|---|---|
| End to end | probe /products with 20 requests | p50 about 100 ms |
| App only | `/health/live` timing | under 10 ms |
| Database query | `EXPLAIN ANALYZE SELECT * FROM products ORDER BY id;` | under 1 ms |

Then look at what the database is doing right now:

```sql
SELECT pid, now() - query_start AS running_for, left(query, 100)
FROM pg_stat_activity
WHERE state = 'active' AND datname = 'shop'
ORDER BY running_for DESC;
```

Queries containing `pg_sleep` or running for seconds on a tiny table are not normal.

## Mitigation
- If one query pattern dominates, find the code path that issues it and check recent deploys.
- A missing index shows up in EXPLAIN ANALYZE as a sequential scan on a large table.

## Escalation
Platform team, if latency stays above 5x baseline for 15 minutes.
