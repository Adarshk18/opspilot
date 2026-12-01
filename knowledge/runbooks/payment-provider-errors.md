---
id: RB-002
title: Payment provider errors at checkout
service: shoplite
tags: [payments, checkout, third-party, 500, timeouts]
status: active
last_reviewed: 2026-11-22
owner: payments-team
---

# Payment provider errors at checkout

## Symptoms

- A fraction of `POST /orders` requests fail with `PaymentProviderError: payment provider timed out after 3000ms`.
- Failed requests take about 3 seconds (the provider timeout). Successful ones are fast.
- Database, memory and the connection pool look healthy.

## Why this matters

The payment provider is an **external dependency**. Rolling back our own code will not fix it unless a recent deploy changed how we call the provider.

## Diagnosis

1. Search logs for `PaymentProviderError` and compare `first_seen` / `last_seen`.
2. Compute the failure rate: 500s divided by all POST /orders requests in the same window.
3. Check recent deploys that touched `app/payments.py`. If none, the cause is almost certainly on the provider side.
4. Check the provider's public status page.

## Mitigation

- Do **not** add aggressive retries. Retrying a struggling provider multiplies its load (retry storm).
- Show customers a clear "payment temporarily unavailable, please retry" message instead of a generic error.
- If the failure rate is above 50% for 15 minutes, enable the checkout maintenance banner.

## Long-term fixes

- Return **502 Bad Gateway** or **503** for provider failures instead of an unhandled 500.
- Add a circuit breaker so we stop calling the provider while it is failing.

## Escalation

Contact the payments team. For a provider outage, open a ticket with the provider and post updates every 30 minutes.
