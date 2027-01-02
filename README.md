# loop-review

[![License: MITNC-1.1](https://img.shields.io/badge/License-MITNC--1.1-red.svg)](./LICENSE)

**Zero-dependency, adversarial multi-reviewer audit loops for any high-stakes deliverable—code, RFCs, engineering & lab reports, research papers, PRDs, raw data, and visuals.**

Most adversarial AI reviewers stop at single-shot `git diff` code checks. `loop-review` turns your coding agent into a **Review Chair** backed by contrasting, independent, read-only **Reviewer** subagents that audit your deliverable **against raw ground truth** (source code, tests, CSVs, solver/CI logs, PDFs, diagrams, and photos), enforce **zero-fabrication evidence integrity**, debate material disagreements over up to 3 rounds, pause before touching your files, and re-verify your revisions across loops with the **same** panel.

Compatible with the open [Agent Skills (`agentskills.io`)](https://agentskills.io/specification) format across **Antigravity**, **Claude Code**, **OpenAI Codex**, **Gemini CLI**, and **Cursor** — pure Markdown with **zero runtime dependencies**.

---

## Why `loop-review`?

Standard AI reviews fail in predictable ways:
- **Polite single-perspective blind spots:** One model reviewing its own context misses competing trade-offs (e.g., first-principles rigor vs. operational realism).
- **Inline persona theater:** Asking one prompt to "act as two reviewers" collapses both viewpoints into a shared bias with no real cross-examination.
- **Code-diff tunnel vision & fabricated numbers:** Diff-only tools miss prose-vs-log mismatches, stale compiled PDFs, and unmeasured numbers that sycophantic agents silently extrapolate.
- **Wrong bar, asked too late:** Reviewing a draft before knowing the audience, rubric, or constraints—then asking *"who is this for?"* at the end.
- **Amnesiac re-reviews:** One-shot tools never verify whether your fixes actually closed the findings—or spawn fresh, softer sessions that inflate grades on round two.

`loop-review` fixes all five with a strict **two-loop protocol**:

```text
Phase 0: Context-First Intake & Conditional Clarification
   ├── Read target deliverable + supporting ground truth (logs, tests, CSVs, rubrics, visuals)
   └── Only if critical scope/audience/bar/rubric is unclear -> ask 1-4 concise questions
         │
         ▼
Phase 1: Parallel Blind Audit (2+ Contrasting Read-Only Subagents)
   ├── Reviewer 1: Strict Rigor / Adversarial Skeptic
   ├── Reviewer 2: Pragmatic Realism / Practitioner
   └── Optional Reviewer 3: Specialist (Data Integrity, Formatting, Security, etc.)
         │
         ▼
Phase 2: Inner Adversarial Debate Loop (Chair Cross-Examination, 1-3 Rounds)
   ├── Chair blind-spot check (consensus != proof without verified ground truth)
   ├── Materiality Gate: debate only material splits (Critical/High, verdict tier, or >= 1.0 pt)
   └── Final settlement or criterion-level Chair Ruling (dissent recorded; zero blind averaging)
         │
         ▼
Phase 3: Persistent Report (`loop_review_report.md`) & Mandatory Pause Gate
   └── Report Panel Mode, Audit Status, findings ([Observed]/[Inferred]) & choices -> PAUSE
         │
         ▼ (Optional Outer Loop: Loop #2, #3, ...)
Phase 4: Post-Revision Re-Review by the SAME Reviewer Panel
   └── Verify every claimed fix against updated ground truth, catch regressions & append Scoreboard
```

---

## When to Use (and Not Use) `loop-review`

- **Best for:** Pre-submission engineering/lab reports, research papers, high-stakes PRs & architecture RFCs, PRDs, grant/business proposals, and any deliverable where prose/charts must match raw data, logs, tests, or visuals.
- **Not for:** Trivial formatting/typo diffs, tiny one-line PRs, or casual early brainstorming (use a standard single-pass review instead).

### Cost, Fast Mode & Honest Limitations
- **Token cost & speed:** Measured on `gemini-4-neon-high` (Antigravity CLI), a 2-subagent panel uses **~5×–7×** the combined uncached tokens of a single-pass review (`5.3×` in Quick mode with 0 debate rounds; `7.2×` in Full mode with 1 moderation round), cushioned by heavy prompt-cache reuse (`280k–578k` cache reads; see [`benchmarks/`](./benchmarks/README.md)). The built-in **Materiality Gate** stops early when no `[CRITICAL]`/`[HIGH]` or `≥ 1.0`-pt split remains. If you explicitly ask for a **fast/quick** `loop-review`, it still spawns ≥ 2 blind reviewers and caps moderation at 0–1 round (never collapsing into solo inline roleplay).
- **Single-model correlation:** Running two contrasting personas on one underlying model eliminates context contamination and polite self-agreement via blind isolation, but still shares base-model training priors. `loop-review` mitigates this through mandatory Chair ground-truth spot-checks and strict evidence rules—it is not the same as two distinct model providers.
- **Runtime isolation honesty:** Hard tool-level read-only enforcement depends on your agent harness. Every report explicitly discloses its achieved `Panel Mode` (`Enforced Read-Only Subagents`, `Prompt-Restricted Subagents`, or `Sequential Single-Context Fallback`) and `Audit Status` (`Complete`, `Conditional`, or `Incomplete`).

---

## Supported Domains (Context-Adaptive)

`loop-review` automatically adapts its reviewer personas and evaluation contract to whatever is in your workspace:

| Domain | Evaluation Mode | Contrasting Panel |
| :--- | :--- | :--- |
| **Code & Pull Requests** | Severity & Verdict (`Approve` / `Request Changes` / `Block`) | Correctness & Security Skeptic vs. Pragmatic Release Engineer |
| **Architecture RFCs & System Designs** | Severity & Verdict | Failure-Mode & Invariant Skeptic vs. Operational Simplicity Practitioner |
| **Engineering & Lab Reports** | Numeric Rubric (workspace rubric or 100-pt default) | Strict First-Principles Theorist vs. Applied Experimental Practitioner |
| **Research Papers & Theses** | Numeric Rubric / Peer-Review Bar | Methodological & Statistical Skeptic vs. Significance & Clarity Reviewer |
| **PRDs & Product Specs** | Severity & Verdict | Edge-Case & Contract Auditor vs. User-Value & MVP Pragmatist |
| **Business / Grant Proposals** | Rubric or Go/No-Go Verdict | Financial & Benchmark Skeptic vs. Executive Decision-Maker |
| **UI / UX & Design Deliverables** | Severity & Verdict | Accessibility & State-Completeness Auditor vs. Task-Flow & Polish Reviewer |

---

## Installation

### Option 1 — Cross-Runtime Skills Directory (Antigravity, Codex, Gemini CLI, Copilot CLI)

```bash
git clone https://github.com/FubDuck88/loop-review.git ~/.agents/skills/loop-review
```

### Option 2 — Claude Code

```bash
git clone https://github.com/FubDuck88/loop-review.git ~/.claude/skills/loop-review
```

### Option 3 — Antigravity Native Skills Directory

```bash
git clone https://github.com/FubDuck88/loop-review.git ~/.gemini/config/skills/loop-review
```

### Option 4 — Skills CLI (`npx skills`)

```bash
npx skills add FubDuck88/loop-review
```

---

## Usage Examples

Simply ask your agent to review any deliverable—or invoke `loop-review` explicitly:

- **Code & RFC pre-release audit:**
  > *"Run `loop-review` on `retry_worker.py` and `RFC-014-idempotency.md` before our release freeze."*
- **Engineering / academic report moderation:**
  > *"Use `loop-review` to audit `final_report.pdf` against our solver logs, rubric, and lab photos before submission."*
- **Fast blind panel (capped at 0–1 debate round):**
  > *"Run a quick `loop-review` on `draft_proposal.md`."*
- **Outer verification loop after revisions:**
  > *"I fixed the Critical and High items and re-ran the tests—run Loop #2 re-review with the same panel."*

---

## Golden-Path Example Outputs

See complete anonymized sample reports (including Debate Evolution tables, Chair Rulings, `[Observed]`/`[Inferred]` tagging, and Loop #2 Re-Review Scoreboards):

- **Mode A — Engineering / Lab Report (`75.0 -> 86.0 / 100`, `+11.0 pts`):** [`examples/engineering_report_loop_review.md`](./examples/engineering_report_loop_review.md)
  - *Highlights:* Caught a nodally averaged FEA stress trap masking a bending failure, refused interpolated unmeasured load data in favor of ruler-photo verification, dropped double-counted deductions, and verified fixes in Loop #2 with the exact same panel.
- **Mode B — Code & Architecture RFC (`Block -> Approve with Minor Revisions`):** [`examples/code_rfc_loop_review.md`](./examples/code_rfc_loop_review.md)
  - *Highlights:* Caught a concurrent double-charge race and RFC TTL mismatch, disclosed `Audit Status: Conditional` for an unexecuted load test, recorded verbatim Chair Ruling dissent, and verified the transactional migration in Loop #2.

---

## Measured Benchmarks (Pilot, `gemini-4-neon-high`)

Measured on our synthetic planted-trap fixtures (`N = 1`, `gemini-4-neon-high` on Antigravity CLI `agy`, including recovered on-disk subagent tokens — see [`benchmarks/README.md`](./benchmarks/README.md) to reproduce):

![Quality & Rigor Gains: Single-Pass vs. loop-review](./benchmarks/charts/00_performance_gains.svg)

![Measured Token Usage: Chair vs. Subagents](./benchmarks/charts/01_token_cost_breakdown.svg)

![Uncached Tokens vs. Prompt Cache Reads](./benchmarks/charts/02_uncached_vs_cache_reads.svg)

![Mode A Debate Convergence & Loop #2 Trajectory](./benchmarks/charts/03_mode_a_convergence.svg)

---

## Repository Structure

```text
loop-review/
├── SKILL.md                                   # Main skill contract & two-loop workflow
├── references/
│   ├── reviewer_personas.md                   # Domain adaptation matrix, read-only prompts & Chair playbook
│   ├── evaluation_modes.md                    # Rubric vs. Severity/Verdict modes, grading presets & report schema
│   └── runtime_adapters.md                    # Tool mapping, Panel Mode isolation tiers & fallback rules
├── examples/
│   ├── engineering_report_loop_review.md      # Anonymized Mode A sample report (Loop #1 + Loop #2)
│   └── code_rfc_loop_review.md                # Anonymized Mode B sample report (Loop #1 + Loop #2)
├── benchmarks/
│   ├── README.md                              # Planted-trap evaluation protocol & pilot methodology
│   ├── fixtures/                              # Synthetic Mode A (report/CSV/log) & Mode B (code/RFC) v1 & v2 suites
│   ├── ground_truth.json                      # Hidden grading key (traps, decoys, injections, Loop #2 checks)
│   ├── run_agy_benchmark.py                   # Zero-dependency Antigravity CLI token & Loop #2 harness
│   ├── plot_benchmarks.py                     # Zero-dependency Python 3 SVG chart generator
│   └── charts/                                # Published pilot SVG charts
├── README.md
└── LICENSE
```

---

## License

[MIT + No Capture License (MITNC-1.1)](./LICENSE) (`SPDX-License-Identifier: LicenseRef-MITNC-1.1`, Source-Available). See [`the-shop/mitnc`](https://github.com/the-shop/mitnc) for license details.
