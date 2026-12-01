---
id: POL-001
title: Rollback-first policy for bad deploys
service: all
tags: [deploy, rollback, revert, incident-response, policy]
status: active
last_reviewed: 2026-11-24
owner: engineering
kind: policy
---

# Rollback-first policy for bad deploys

## Rule

If an incident started shortly after a deploy, and the error evidence points to the changed code, **roll back first and fix forward later**. Stop the damage with a known-safe change, then write the real fix as a normal, reviewed change.

Do not write and ship a fix during an outage. That is how one incident turns into two.

## How to roll back

```bash
git revert <sha> --no-edit
git push
```

Then redeploy (restart ShopLite) and verify:

1. Probe the affected endpoint and confirm the errors stopped.
2. Confirm `last_seen` of the error in the logs stops advancing.

Never use `git reset` on main. It rewrites shared history.

## Measuring the outage

Outage duration runs from **when the bad version went live** to **when the fix went live** (deploys and restarts), not from the first to the last error. Errors only appear when requests arrive.

## After the incident

A blameless postmortem is required for every SEV-1 and SEV-2 incident within 3 working days.
