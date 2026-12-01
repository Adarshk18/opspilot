---
id: RB-004
title: Memory growth and OOM kills
service: shoplite
tags: [memory, leak, oom, restart]
status: active
last_reviewed: 2026-11-21
owner: platform-team
---

# Memory growth and OOM kills

## Symptoms

- `memory_rss_mb` on `/metrics` rises steadily with traffic and never comes back down.
- Requests still succeed, sometimes a little slower.
- Eventually the container is killed by the system (OOM kill) and restarts.

## Diagnosis

1. Record `memory_rss_mb` now, send a small amount of traffic, record it again. Steady growth per request means a leak.
2. Find which endpoint drives the growth: compare memory before and after traffic to each endpoint separately.
3. Check recent deploys for new caches, global lists, or objects stored per request.

## Mitigation

**Capture evidence before restarting.** A restart hides the problem and destroys the evidence.

- Save the current metrics and recent logs.
- If possible, take a memory snapshot (for example with `tracemalloc`).
- Then restart the process to restore service. Expect the leak to return.

## Long-term fixes

- Bound every cache (maximum size or expiry).
- Never append to module-level lists per request.
