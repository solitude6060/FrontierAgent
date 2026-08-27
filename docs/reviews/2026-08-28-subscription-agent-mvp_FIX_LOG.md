# Subscription Agent MVP Fix Log

Date: 2026-08-28
Review: `docs/reviews/2026-08-28-subscription-agent-mvp.md`
Status: Remediation in progress

## Triage

| Finding | Severity | Risk | This pull request | Reason |
| --- | --- | --- | --- | --- |
| Outer budget and stale queued dispatch | HIGH | External work can continue after the caller returns | Yes | Required for bounded execution and disclosure control |
| Disclosure confirmation bypass | HIGH | External disclosure can occur without a per-call decision | Yes | Required by the MVP contract |
| SDK and request-profile binding | HIGH | Unattended callers can bind the subscription tool | Yes | Required by the MVP scope |
| Adapter-load exception disclosure | HIGH | Exception text can expose configuration or credential data | Yes | Required by the failure-privacy contract |
| Exact opt-in and missing boundary tests | MEDIUM | Enablement and verification differ from the documented contract | Yes | Small corrections on the same security boundary |
| Durable evidence overstates the current result | MEDIUM | Project records can authorize an unsafe milestone | Yes | Update after remediation verification |
| Provider schema enum | LOW | Invalid provider calls consume a turn and approval attention | Yes | Small schema correction |

## Remediation record

No code fixes have landed. Each verified finding will receive a failing
regression test before implementation. Test commands and changed files will be
recorded after the remediation reaches Green.
