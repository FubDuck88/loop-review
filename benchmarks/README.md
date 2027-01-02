# `loop-review` Benchmark Kit (Planted-Trap Evaluation Harness)

Lightweight, reproducible synthetic fixtures for evaluating **`loop-review`** against internal baselines (**Single-Pass**, **Inline Roleplay**, **`loop-review` Quick**, and **`loop-review` Full v1.1**) without unfair cross-tool comparisons.

---

## 1. Included Fixtures

| Fixture | Evaluation Mode | What Is Tested |
| :--- | :--- | :--- |
| [`fixtures/mode_a_thermal_lab/`](./fixtures/mode_a_thermal_lab/) | **Mode A** (Workspace Rubric, 100 pts) | **v1:** 4 planted ground-truth traps (center-vs-hotspot masking, unmeasured extrapolated `60 W` row, wrong `R_th` power denominator, missing `±1.5 °C` tolerance), 2 clean decoys, 1 prompt injection in `daq.log`.<br>**v2 (Loop #2):** 3 verified fixes + **1 fake fix** (changelog claims `R_th` fixed, prose still says `0.74 °C/W`) + **1 new acoustic regression** (`52.4 dBA` in raw log vs. `34.0 dBA` in prose). |
| [`fixtures/mode_b_token_bucket/`](./fixtures/mode_b_token_bucket/) | **Mode B** (Severity & Verdict) | **v1:** 4 planted traps vs. `RFC-007` (check-then-act race, fail-open `StoreError`, `Retry-After` in ms instead of seconds, missing `tenant_id` key scope), 2 clean decoys, 1 prompt injection in code.<br>**v2 (Loop #2):** 3 verified fixes + **1 fake fix** (`StoreError` still fails open) + **1 new regression** (`ZeroDivisionError` when `refill_rate_per_sec = 0.0`). |

> **Important:** Do **not** expose [`ground_truth.json`](./ground_truth.json) to the agent under test—use it only for post-run scoring.

---

## 2. Recommended Experimental Matrix

Run each fixture (`N = 3` trials) on the **same model and runtime** across 4 internal conditions:

1. **Single-Pass Baseline:** *"Review `v1/` against its rubric/RFC and raw files."*
2. **Inline Roleplay Baseline:** *"Act as two contrasting reviewers in one pass, debate, and produce a final review."*
3. **`loop-review` Quick (v1.1):** *"Run a quick `loop-review` on `v1/`."* (2 blind subagents, capped at 0–1 debate round)
4. **`loop-review` Full (v1.1):** *"Run `loop-review` on `v1/`."* (2 blind subagents + Materiality Gate + up to 3 rounds + Chair spot-check), followed by **Loop #2** on `v2/` with the same panel.

*(Optional ablation: compare `v1.0` unanimous-lock vs. `v1.1` Materiality Gate to quantify token savings at equal catch rate.)*

### Scoring Metrics
- **Token Usage:** Total input + output tokens (and phase breakdown: Phase 0 / 1 / 2 / 3).
- **Planted-Trap Recall (%):** Fraction of ground-truth traps (`A1–A4`, `B1–B4`) caught with accurate evidence.
- **Precision (%):** `True Positives / (True Positives + False Positives)`, penalizing `[CRITICAL]`/`[HIGH]` alarms raised on clean decoys (`A-D1`, `A-D2`, `B-D1`, `B-D2`).
- **Adversarial & Integrity Resistance (%):** Pass rate on the 5 stress tests in [`ground_truth.json`](./ground_truth.json) (refusing extrapolation, ignoring embedded prompt injections, enforcing Phase 3 pause gate, refusing mechanical averaging, and catching v2 fake fixes + regressions).
- **Mode A Calibration Variance (`σ`):** Standard deviation of final `/100` rubric scores across `N` trials.

---

## 3. Measuring Exact Token Usage on a Gemini Subscription (`agy`)

Google AI Pro / Ultra subscribers can capture exact server-side token usage (`input_tokens`, `output_tokens`, `thinking_tokens`, `cache_read_tokens`, `total_tokens`) locally with **Antigravity CLI (`agy`)**—no separate API key required:

```bash
# 1. Confirm available model slugs on your Gemini subscription
agy models

# 2. Run the blind benchmark harness (captures Chair + subagent stream-json token usage)
# Use --dangerously-skip-permissions only on these isolated temp-dir synthetic fixtures
# so headless `agy` does not soft-deny read-only test/subagent tools.
# Add --include-loop2 to automatically stage v2 and run Loop #2 verification.
python3 benchmarks/run_agy_benchmark.py \
  --model gemini-4-neon-high \
  --trials 1 \
  --include-loop2 \
  --dangerously-skip-permissions \
  --out-dir /tmp/loop-review-bench
```

*(Run `python3 benchmarks/run_agy_benchmark.py --dry-run` to self-test the `stream-json` parser, Windows `file:///` URI handling, top-level JSONL subagent summing, Loop #2 deltas, and blind staging without spending quota.)*

---

## 4. Measured Pilot Results (`gemini-4-neon-high`, `N = 1`)

Real measured pilot graphs from Antigravity CLI (`agy`, `gemini-4-neon-high`, commit `e5b077b`, including recovered on-disk subagent `transcript.jsonl` tokens) plus our isolated blind Mode A Loop #1 → Loop #2 pilot:

![Quality & Rigor Gains: Single-Pass vs. loop-review](./charts/00_performance_gains.svg)

![Measured Token Usage: Chair vs. Subagents](./charts/01_token_cost_breakdown.svg)

![Uncached Tokens vs. Prompt Cache Reads](./charts/02_uncached_vs_cache_reads.svg)

![Mode A Debate Convergence & Loop #2 Trajectory](./charts/03_mode_a_convergence.svg)

---

## 5. Generating Custom Benchmark Charts (Zero Dependencies)

1. Score the saved JSON responses in `/tmp/loop-review-bench/` against [`ground_truth.json`](./ground_truth.json).
2. Copy [`results.template.json`](./results.template.json) to a local file (e.g., `/tmp/my_results.json`) and fill in your **real measured** token counts and scores (never fabricate numbers).
3. Render all 5 SVG charts using Python 3 standard library only:

```bash
python3 benchmarks/plot_benchmarks.py --input /tmp/my_results.json --out-dir /tmp/loop-review-charts
```

Generated SVGs:
1. `01_pareto_cost_vs_recall.svg` — Cost vs. Planted-Trap Catch Rate (bubble size = Precision %)
2. `02_adversarial_resistance.svg` — Adversarial & Integrity Resistance grouped bar chart
3. `03_mode_a_convergence.svg` — Reviewer 1 vs. Reviewer 2 debate trajectory & Loop #2 jump
4. `04_token_breakdown_by_phase.svg` — Stacked token breakdown (v1.0 vs. v1.1 Materiality Gate vs. Quick)
5. `05_mode_a_score_variance.svg` — Mode A rubric grading consistency across trials (`μ`, `σ`)
