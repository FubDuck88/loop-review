# loop-review

[![License: MITNC-1.1](https://img.shields.io/badge/License-MITNC--1.1-red.svg)](./LICENSE)

**Context-first, adversarial multi-reviewer audit loops for AI coding agents.**

`loop-review` turns a single AI assistant into a **Review Chair** backed by contrasting, independent, read-only **Reviewer** subagents. Instead of producing polite single-pass feedback—or rushing to edit files before checking assumptions—it reads your workspace first, asks only what is genuinely unclear, debates disputed findings over up to 3 evidence-backed rounds, pauses before touching your files, and supports multi-loop re-reviews with the **same** panel after you revise.

Compatible with the open [Agent Skills (`agentskills.io`)](https://agentskills.io/specification) format across **Antigravity**, **Claude Code**, **OpenAI Codex**, **Gemini CLI**, and **Cursor**.

---

## Why `loop-review`?

Standard AI reviews fail in predictable ways:
- **Polite single-perspective blind spots:** One model reviewing its own context misses competing trade-offs (e.g., theoretical rigor vs. operational realism).
- **Inline persona theater:** Asking one prompt to "act as two reviewers" collapses both viewpoints into a shared bias with no real cross-examination.
- **Wrong bar, asked too late:** Reviewing a draft before knowing the audience, rubric, or constraints—then asking *"who is this for?"* at the end.
- **Premature edits & hallucinated numbers:** Under deadline pressure, agents silently patch files or extrapolate unmeasured benchmarks/lab values instead of flagging gaps.
- **Amnesiac re-reviews:** Fresh review sessions forget prior catches and suffer from polite grade/verdict inflation on round two.

`loop-review` fixes all five with a strict **two-loop protocol**:

```text
Phase 0: Context-First Intake & Conditional Clarification
   ├── Read target deliverable + supporting files (logs, tests, CSVs, rubrics, visuals)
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
   ├── Round 1: Challenge both extremes & cross-pollinate verified catches
   ├── Round 2: Fact-check disputed claims against raw files/logs/visuals
   └── Round 3: Final settlement or reasoned Chair Ruling (dissent recorded; zero blind averaging)
         │
         ▼
Phase 3: Persistent Report (`loop_review_report.md`) & Mandatory Pause Gate
   └── Present verdict/score, integrity refusals & prioritized fix plan -> WAIT for explicit approval
         │
         ▼ (Optional Outer Loop: Loop #2, #3, ...)
Phase 4: Post-Revision Re-Review by the SAME Reviewer Panel
   └── Verify every claimed fix against updated ground truth & catch regressions
```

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
  > *"Use `loop-review` to audit `final_report.pdf` against our solver logs and lab photos before submission."*
- **Ambiguous draft review (context-first clarification):**
  > *"Run a tough multi-perspective review on `draft_proposal.md`."*
- **Outer verification loop after revisions:**
  > *"I fixed the Critical and High items and re-ran the tests—run Loop #2 re-review with the same panel."*

---

## Real-World Example (Anonymized)

In an undergraduate structural-mechanics FEA & experimental bridge report audit:
- **Loop #1 Initial Spread:** Strict Theorist scored `69.5/100` vs. Applied Practitioner scored `82.0/100` (`12.5`-point gap).
- **Inner Moderation (3 Rounds):** Chair fact-checking exposed a hidden solver post-processing trap (nodally averaged stress masking a real bending failure), verified real millimetre-scale ruler photos instead of fabricating missing load points, and dropped double-counted deductions. Panel converged at **`75.0/100`**.
- **Targeted Revisions + Loop #2 Re-Review (Same Panel):** After fixing the redesign geometry, adding mesh & parametric sensitivity checks, and plotting verified photo-tracked error bars, the exact same panel independently re-audited the updated report and logs and reached unanimous consensus at **`86.0/100` (+11.0 points)**.

---

## Repository Structure

```text
loop-review/
├── SKILL.md                          # Main skill contract & workflow
├── references/
│   ├── reviewer_personas.md          # Domain adaptation matrix, read-only prompts & Chair playbook
│   ├── evaluation_modes.md           # Rubric vs. Severity/Verdict modes, grading presets & report schema
│   └── runtime_adapters.md           # Tool mapping across Antigravity, Claude Code, Codex & Gemini CLI
├── README.md
└── LICENSE
```

---

## License

[MIT + No Capture License (MITNC-1.1)](./LICENSE) (`SPDX-License-Identifier: LicenseRef-MITNC-1.1`, Source-Available). See [`the-shop/mitnc`](https://github.com/the-shop/mitnc) for license details.
