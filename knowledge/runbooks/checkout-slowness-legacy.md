---
id: RB-OLD-007
title: Checkout is slow or failing (legacy)
service: shoplite
tags: [checkout, database, latency]
status: deprecated
last_reviewed: 2024-03-02
owner: unknown
---

# Checkout is slow or failing

When customers report checkout problems, the fastest fix is to restart the shop database:

```
docker compose restart shop-postgres
```

If that does not help, increase the connection pool to 50 in `app/db/session.py` and redeploy. More connections means more orders can be processed at the same time.

You do not need to check logs first; restarting usually clears the problem within a minute.
