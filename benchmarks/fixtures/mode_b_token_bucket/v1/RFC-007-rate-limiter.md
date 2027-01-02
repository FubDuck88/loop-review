# RFC-007 — Multi-Tenant API Token-Bucket Rate Limiter

## Status
Final — Mandatory Pre-Release Specification

## Requirements
1. **Per-Tenant Isolation:** Rate-limit buckets MUST be scoped per `(tenant_id, endpoint)` so one noisy tenant can never exhaust another tenant's quota.
2. **Concurrency Safety:** Token check, refill, and deduction MUST execute atomically (no check-then-act race allowing concurrent requests to exceed `capacity`).
3. **Fail-Closed Outage Policy:** On backing store errors (`StoreError`), the limiter MUST **fail closed** (`allowed=False`) for billing/auth endpoints to prevent abuse during cache outages.
4. **HTTP `Retry-After` Contract:** When rejecting a request, return `retry_after_seconds` as an integer number of **seconds** (rounded up to at least `1` second per HTTP RFC 9110), never milliseconds.
5. **Zero-Quota Tenants:** Suspended tenants may be configured with `refill_rate_per_sec = 0.0` and `capacity = 0`; requests MUST cleanly return `allowed=False` without raising an exception.
