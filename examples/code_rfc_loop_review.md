<!-- Illustrative anonymized Mode B example matching the loop-review v1.1 report contract. -->
# Loop Review Report — Payment Retry Worker & RFC-014 Idempotency

## 1. Executive Summary
- **Loop:** #1 (Initial Review)
- **Panel Mode:** Enforced Read-Only Subagents
- **Audit Status:** Conditional (unit tests executed in read-only temp cache; live load-test harness not available in local workspace)
- **Target Scope & Coverage:** `src/workers/retry_worker.py` (242 lines), `tests/test_retry_worker.py`, `docs/RFC-014-idempotency.md` (full coverage).
- **Evaluation Mode:** Mode B — Severity & Verdict (`Approve` / `Approve with Minor Revisions` / `Request Changes` / `Block`)
- **Panel:** Reviewer 1 (Correctness & Security Skeptic) · Reviewer 2 (Pragmatic Release Engineer)
- **Final Outcome:** **`Block`**
- **Initial vs. Final Spread:** `Block` vs. `Request Changes` -> **`Block` (Chair Ruling on Dimension 3; unanimous on Dimension 1)**
- **Integrity / Risk Flags:** Live multi-worker concurrency load test could not be executed locally; race-condition fix must be verified under integration CI before merge.

## 2. Debate Evolution
| Criterion / Dimension | Rev 1 (Init) | Rev 2 (Init) | R1 (Rev1 / Rev2) | R2 (Rev1 / Rev2) | R3 (Rev1 / Rev2) | Final Agreed | Basis |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| 1. Idempotency & Double-Charge Safety | `Block` | `Request Changes` | `Block` / `Block` | — | — | **`Block`** | Unanimous (locked R1) |
| 2. RFC-vs-Code Contract Parity | `Request Changes` | `Request Changes` | — | — | — | **`Request Changes`** | Unanimous (locked Init) |
| 3. Dead-Letter Queue Backoff & Rollout | `Request Changes` | `Approve (Minor)` | `Request Changes` / `Approve (Minor)` | `Request Changes` / `Approve (Minor)` | `Request Changes` / `Approve (Minor)` | **`Approve (Minor)`** | Chair Ruling (dissent logged) |
| 4. Test Coverage & Observability | `Request Changes` | `Request Changes` | — | — | — | **`Request Changes`** | Unanimous (locked Init) |

## 3. Key Moderation Findings
- **Verified High-Impact Catches:**
  - **Check-then-act double-charge race (`src/workers/retry_worker.py:88-104`):** Both reviewers converged on `Block` in Round 1 after Chair verification confirmed `SELECT status` and `INSERT INTO ledger_charges` run in separate transactions without a unique idempotency constraint—two concurrent retry workers processing the same webhook timeout can double-charge a customer.
  - **RFC-vs-code key TTL mismatch (`docs/RFC-014-idempotency.md:64` vs. `src/workers/retry_worker.py:41`):** RFC guarantees `72h` idempotency key retention, while code sets `TTL_SECONDS = 3600` (`1h`).
- **Factual Reversals & Dropped Penalties:**
  - Dropped Reviewer 1's initial claim that exponential jitter lacked an upper cap after Reviewer 2 cited `min(backoff, MAX_BACKOFF_SECONDS)` at `src/workers/retry_worker.py:163`.
- **Recorded Dissent (Chair Ruling on Dimension 3):**
  - *Chair Ruling (`Approve with Minor Revisions` on Dimension 3):* Fixed DLQ replay batch size (`100`) is safe for the documented traffic envelope (`~150 req/min` in `RFC-014:22`) and does not block release; track dynamic batch sizing as a `[MEDIUM]` follow-up.
  - *Reviewer 1 Dissent (verbatim):* "During a downstream gateway outage exceeding 30 minutes, a fixed batch size of 100 without a circuit breaker risks saturating worker pools on recovery; this should remain `Request Changes` until backpressure is implemented."

## 4. Prioritized Fix Plan
- **`[CRITICAL]` `[Observed]`** Enforce atomic idempotency via a unique DB constraint on `(merchant_id, idempotency_key)` + `INSERT ... ON CONFLICT DO NOTHING` inside a single transaction (`src/workers/retry_worker.py:88-104`), eliminating the concurrent double-charge window.
- **`[HIGH]` `[Observed]`** Align `TTL_SECONDS` (`src/workers/retry_worker.py:41`) with `docs/RFC-014-idempotency.md:64` (`72h` = `259200s`), or explicitly update RFC-014 if `24h` is the intended SLA.
- **`[HIGH]` `[Unverified]`** Add a multi-worker duplicate-delivery test in `tests/test_retry_worker.py` verifying only one ledger charge persists under concurrent retry execution.
- **`[MEDIUM]` `[Inferred]`** Add configurable circuit-breaker / max-replay rate for DLQ recovery bursts (`src/workers/retry_worker.py:190`).

## 5. Open Decisions for Human Approval
- Confirm target idempotency retention window: enforce `72h` in code (matching RFC-014) or amend RFC-014 to `24h`?
- Decide whether to include Reviewer 1's dissenting DLQ circuit breaker in this release or defer it to a follow-up PR.

---

## Loop #2 Re-Review Scoreboard
- **Revisions Audited:** `src/workers/retry_worker.py` (atomic upsert + `TTL_SECONDS = 259200`), `migrations/0042_idempotency_unique_idx.sql`, `tests/test_retry_worker.py` (+3 concurrency tests), CI test log (`14/14 passed`).
- **Panel Mode & Continuity:** Enforced Read-Only Subagents · Same sessions reused (Reviewer 1 & Reviewer 2)
- **Audit Status:** Complete
- **Previous Outcome (Loop #1):** `Block`
- **Updated Outcome (Loop #2):** **`Approve with Minor Revisions`** (`Block -> Approve with Minor Revisions`)
- **Chair Ruling / Recorded Dissent:** None — unanimous agreement (no material split remaining; skipped extra debate round via Materiality Threshold).
- **Integrity / Risk Flags:** None.
- **Verified Fixes:**
  - Unique composite index (`migrations/0042_idempotency_unique_idx.sql:3`) and transactional `ON CONFLICT DO NOTHING` (`src/workers/retry_worker.py:91-109`) verified; concurrent duplicate-delivery test passes cleanly.
  - `TTL_SECONDS = 259200` matches `docs/RFC-014-idempotency.md:64`.
- **Remaining / Newly Introduced Issues:** `[MEDIUM]` DLQ circuit breaker deferred to follow-up ticket per human sign-off; zero regressions introduced.
