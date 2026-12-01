# Postmortem: /products outage after deploy 15116fc

**Date:** 2026-11-24 · **Severity:** SEV-2 (core page down for all users) · **Status:** Resolved

## Summary
A deploy changed the product listing query to sort by `Product.price`, a field that does not exist
(the column is `price_paise`). Every request to /products failed with HTTP 500 for about 3 minutes
until the change was reverted.

## Impact
- All /products requests failed from ~05:57:10 to 06:00:03 UTC (~3 minutes).
- 40 failed requests observed in logs (20 customer requests, 20 synthetic probes).
- Checkout was not affected.

## Timeline (UTC)
| Time | Event |
|---|---|
| 05:56:39 | Commit 15116fc "perf(shop): sort product listing by price" pushed |
| 05:57:10 | ShopLite restarted with 15116fc (bad version live) |
| 05:57:28 | First AttributeError on /products |
| ~05:58 | OpsPilot investigation linked errors to 15116fc, recommended rollback |
| 05:59:34 | Revert 0306a64 pushed |
| 06:00:03 | ShopLite restarted with revert (fix live) |
| 06:00:17 | /products verified returning 200 |

## Root cause
`order_by(Product.price)` referenced a non-existent model attribute. The error only occurs
when the endpoint runs, so it was not caught by linting.

## Detection
Detected by a user report. No alert fired, and `/health/ready` stayed green throughout,
because it does not exercise the product query.

## Resolution
Rolled back with `git revert` and restarted. Rollback was chosen over a forward fix
to stop the impact as fast as possible.

## What went well
- Diagnosis took about one minute: the deploy timing and traceback pointed directly at the commit.
- Rollback was fast and safe (`git revert`, no history rewrite).

## What went wrong
- No test covered /products, so the bug passed review and reached production.
- No alerting on 5xx rate; detection depended on users.
- The health check reported healthy during a total outage of a core page.

## Action items
| Action | Planned for |
|---|---|
| Add an API test for /products that runs in CI | Week 9 |
| Alert on 5xx rate for user-facing endpoints | Week 9 |
| Add synthetic monitoring of /products | Week 10 |
| Document "roll back first, fix forward later" in the runbook | Lesson 5 |