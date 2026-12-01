# On-call handbook

Welcome to on-call! This page collects everything in one place. It is long; use search.

## Severity levels

| Severity | Definition | Response time | Example |
|---|---|---|---|
| SEV-1 | Most customers cannot buy anything | 5 minutes, all hands | checkout down for everyone |
| SEV-2 | A core feature is down or badly degraded | 15 minutes | product page returns 500 |
| SEV-3 | Partial or minor degradation | next business hour | one product cannot be ordered |
| SEV-4 | No customer impact | next sprint | noisy alert |

## Escalation contacts

- Platform team (database, infrastructure): page via the platform rotation.
- Payments team (payment provider, checkout payments): page via the payments rotation.
- Incident commander: the most senior on-call engineer online.

## Communication during incidents

Post an update in the incident channel at least every 30 minutes for SEV-1 and SEV-2, even if nothing changed. Template:

> Status: investigating / mitigating / monitoring / resolved
> Impact: who is affected and how
> Next update: time

## Alerts and noise

If an alert fires and needs no action, it is a bad alert. File a ticket to fix or delete it. Alert fatigue causes real incidents to be missed.

## Handover

At the end of your shift, write a short handover note: open incidents, anything unusual, alerts you silenced and why.

## Team practices

The team lunch is on Fridays. Please update your out-of-office in the shared calendar before taking leave. Laptop replacement requests go to the IT portal.
