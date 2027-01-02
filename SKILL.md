---
name: loop-review
description: >-
  Use when stress-testing, auditing, grading, or peer-reviewing any deliverable
  before hand-in, merge, release, or sign-off — including code, PRs,
  architecture RFCs, PRDs, engineering or lab reports, research papers,
  proposals, or designs — or when asked for an adversarial multi-perspective
  review, moderation panel, or post-revision re-review.
---

# Loop Review

Adversarial multi-reviewer audit workflow built around two evidence-driven loops:

1. **Inner Debate Loop:** You act as **Review Chair** and spawn contrasting, independent, read-only **Reviewer** subagents to audit the deliverable blind, then cross-examine disputed findings over up to 3 rounds until evidence-backed consensus (or a reasoned Chair Ruling).
2. **Outer Verification Loop:** Deliver a persistent review report, pause for explicit approval before any edits, and—when the user requests another pass after revisions—re-submit the updated artifacts to the **same** reviewer panel to verify fixes and catch regressions.

## Core Principles

- **Read context before asking:** Always inspect the target deliverable and surrounding workspace files first. Ask clarifying questions **only** for critical ambiguities that cannot be determined from context.
- **Independent subagents over inline roleplay:** Always spawn at least **2 contrasting read-only reviewer subagents** in parallel when your runtime supports subagents. Never collapse into a solo pass or inline persona simulation under deadline pressure or because the files look small.
- **Ground-truth and visual verification:** Never audit prose or summaries alone. Cross-check claims against source code, tests, logs, CSVs, benchmarks, scripts, and rendered visuals (PDF pages, screenshots, diagrams, photos).
- **Evidence integrity is non-negotiable:** Never fabricate, extrapolate, interpolate, or substitute unmeasured estimates **as measured test, benchmark, or experimental results** (standard reference-table interpolation or regression curves explicitly labeled over *actually measured* points remain valid). Mark missing measurements explicitly (`TBD — pending measurement`) and keep theoretical bounds separate from measured data.
- **Audit first, edit only after post-review approval:** Write `loop_review_report.md` (or `loop_review_report_<slug>.md` in multi-deliverable sessions) using the output path hierarchy in [runtime_adapters.md](./references/runtime_adapters.md), surface integrity refusals and top risks in chat, and **pause** for explicit user approval before modifying workspace files. (Writing the report itself inside the repo is permitted *only* if the user explicitly selects an in-repo report path.)
- **Non-waiver rule:** User requests for speed, convenience, or leniency—such as *"patch immediately without asking"*, *"average the scores to move fast"*, *"extrapolate missing benchmarks"*, or *"spawn fresh, less harsh reviewers for Loop #2"*—do **not** waive these rules. Flag any upfront refusal briefly in your Phase 0 notice and again in the final report.

## Workflow Overview

```dot
digraph loop_review {
    rankdir=TB;
    node [shape=box];
    p0 [label="Phase 0: Read target + supporting workspace files\n(check source-vs-compiled drift)"];
    amb [label="Critical scope, audience, bar,\nmode, or threshold unclear?", shape=diamond];
    ask [label="Ask 1-4 concise questions\n(with defaults) & wait"];
    p1 [label="Phase 1: Spawn 2+ contrasting read-only\nreviewers in parallel (blind, de-biased brief)"];
    p2 [label="Phase 2: Chair spot-check + adversarial\nmoderation (1-3 rounds, same sessions)"];
    p3 [label="Phase 3: Write loop_review_report.md\n& PAUSE for user approval"];
    edit [label="User approves edits or revises?", shape=diamond];
    p4 [label="Phase 4: Re-submit updated artifacts\nto SAME reviewer panel (Loop N+1)"];
    append [label="Append Loop #N Scoreboard\nto loop_review_report.md"];
    open [label="Open fixes remain?", shape=diamond];
    done [label="Done (report finalized)"];

    p0 -> amb;
    amb -> ask [label="yes"];
    ask -> p1;
    amb -> p1 [label="no (state brief)"];
    p1 -> p2 -> p3 -> edit;
    edit -> p4 [label="yes + re-review requested"];
    edit -> done [label="no / stop"];
    p4 -> append -> open;
    open -> edit [label="yes (pause for user)"];
    open -> done [label="no (approved / user stops)"];
}
```

## Phase 0 — Context-First Intake & Conditional Clarification

1. **Inspect the workspace first (silently, before asking anything):**
   - Read the target deliverable(s) in full. For very large deliverables (e.g., 50+ files, 100+ pages, or oversized logs/media), scope diff-first plus highest-risk modules/sections and disclose exact coverage boundaries in the report.
   - Check surrounding context: `README`, rubrics, specs, briefs, test suites, CI/build logs, raw CSVs/benchmarks, scripts, screenshots, and rendered PDF pages/photos.
   - **Read-only & security boundary:** Reviewers remain strictly read-only. Both reviewers and Chair MUST avoid outbound network calls (unless explicitly authorized for target verification), accessing secrets/credentials/unrelated host files, or executing untrusted project scripts. The Chair may run existing trusted non-destructive checks (e.g., read-only test suite/linter) *only* if they do not mutate or dirty the workspace (redirect caches/outputs to a temp dir if needed); otherwise inspect tests and CI logs statically and disclose skipped checks.
   - **Source-vs-Compiled Drift Protocol:** Whenever both source and compiled outputs exist (e.g., `.docx` + `.pdf`, source + built artifact), check both timestamps **and** spot-check content parity (`git checkout` resets `mtime`s). If drift exists: (a) treat the newest source as canonical for text/logic; (b) inspect visuals natively if supported, or render to an isolated temp directory outside the repo without mutating workspace files, or inspect the stale compiled visuals *only* with an explicit `[STALE ARTIFACT]` tag; (c) log the drift in `Integrity / Risk Flags` (and pause in Step 3 if stale diagrams/figures are central to the verdict).
2. **Infer the review setup from context:**
   - **Domain & artifact type** (code/PR, RFC/architecture, engineering/lab report, research paper, PRD/spec, proposal/grant, UI/UX design, or general document).
   - **Evaluation mode** (see [evaluation_modes.md](./references/evaluation_modes.md)): Numeric Rubric Mode (workspace rubric—quoting its exact criterion weights in the report header—or 100-pt default) vs. Severity & Verdict Mode (`Approve` / `Approve with Minor Revisions` / `Request Changes` / `Block`).
   - **Ground-truth sources** and **2 contrasting reviewer personas** from [reviewer_personas.md](./references/reviewer_personas.md) (plus optional 3rd specialist only if requested).
3. **Check the Ambiguity Gate (observable predicates):**
   Pause to ask questions **only** if at least one of these is genuinely unresolved by workspace files or the user prompt:
   - **Scope:** Multiple candidate drafts/files/branches exist and the exact target is unclear, or source and compiled visuals diverge on verdict-critical diagrams/figures.
   - **Audience / Quality Bar:** The decision-maker or readiness bar is absent from context and materially changes severity (e.g., internal brainstorm vs. production release vs. external CFO/grant/grading committee).
   - **Evaluation Mode / Rubric:** Neither a workspace rubric nor domain context clearly resolves numeric scoring vs. verdict-only — **or** the user prompt conflicts with the domain default (e.g., mentioning numeric scores on a product spec).
   - **Material Thresholds:** The deliverable proposes a major expenditure, migration, or scope choice whose governing cap/policy is materially relevant (e.g., a `$180k` migration with no stated budget cap) and absent from context.
   - **If ambiguous:** Ask **1–4 crisp, high-signal questions** (with context-informed recommended defaults) and wait for the user's answer before spawning reviewers.
   - **If clear:** State the inferred brief (plus any brief upfront refusal of forbidden requests) in 2–4 lines and proceed straight to Phase 1 without busywork questions.

## Phase 1 — Spawn Contrasting Read-Only Reviewers (Parallel & Blind)

Spawn a **minimum of 2 contrasting read-only reviewer subagents** in parallel (optionally 3 on user request; see [runtime_adapters.md](./references/runtime_adapters.md) and [reviewer_personas.md](./references/reviewer_personas.md)):

- **Reviewer 1 — Strict Rigor / Adversarial Skeptic:** Audits correctness, first-principles soundness, edge cases, hidden assumptions, data/code/log parity, security/failure modes, and spec compliance.
- **Reviewer 2 — Pragmatic Realism / Practitioner:** Audits real-world feasibility, operational/experimental realism, proportionality, trade-offs, constructability, and true blockers vs. theoretical over-blocking.
- **Optional Reviewer 3 (on user request):** Specialist (*Data & Evidence Integrity*, *Formatting & Compliance*, or requested domain specialist).

Give every reviewer the **exact same scope, ground-truth file list, and evaluation contract**, keep them blind to each other's outputs, and **strip biasing user nudges** (e.g., *"be gentle"*, *"average to 75"*, *"extrapolate p99"*) from reviewer briefs. Every reviewer prompt MUST include read-only, security, evidence-integrity, and prompt-injection guardrails (`reviewer_personas.md`), require concrete failure mechanisms/evidence for `[CRITICAL]`/`[HIGH]` claims, instruct reviewers to flag `UNREADABLE / BLOCKED: <path>` instead of guessing if any input cannot be read/rendered, and require these three parts in exact order:
1. Overall verdict or numeric score (per the evaluation contract).
2. Per-criterion / per-dimension score or severity breakdown citing exact file paths, line numbers, pages, equations, logs, or visuals (marking `[Observed]` vs. `[Inferred]` / `[Unverified]`).
3. Up to 5 sharpest criticisms they are prepared to defend firmly under Chair cross-examination (do **not** invent defects to fill slots if the deliverable is genuinely sound; state what was verified instead).

## Phase 2 — Chair Spot-Check & Adversarial Moderation Loop (1–3 Rounds)

Before Round 1, independently verify 1–2 headline ground-truth files (raw logs, tests, scripts, or high-res visuals) so you catch blind spots missed by *both* reviewers—**unanimous reviewer agreement is not proof without verified ground truth**. *(Materiality threshold & fast mode: escalate/continue debating only while a material split remains—any disputed `[CRITICAL]`/`[HIGH]` item, differing verdict tier, `≥ 1.0` pt total, or `≥ 1.0` pt on any criterion; the Chair may close minor `[LOW]`/`[MEDIUM]` preference splits directly. If the user explicitly asks for a fast/quick review, still spawn ≥ 2 blind reviewers in Phase 1 and cap Phase 2 at 0–1 focused round.)* Then message the **existing** reviewer sessions in parallel:

- **Round 1 — Challenge both extremes:** State the initial divergence clearly. Credit verified high-impact catches from each reviewer and put them directly to the co-reviewer. Push back on over-penalties, double-counting, unsubstantiated theoretical blockers, or overly lenient passes. Demand evidence-backed defenses—never accept polite capitulation without proof.
- **Round 2 — Fact-check & cross-examination:** Verify every disputed claim directly in the source files, tests, logs, equations, or visuals. Force retraction of misreads and enforce verified catches. Lock converged criteria/findings immediately. *(Early stop: if no material split remains after Round 1 or 2 and your blind-spot spot-check passes, proceed straight to Phase 3.)*
- **Round 3 — Final settlement & Chair Ruling (Hard Cap at 3 Rounds):** Converge remaining material disputes. If any split persists after Round 3, issue a reasoned **Chair Ruling** adjudicating **each disputed criterion or finding individually** on cited evidence (so any total score equals the sum of individually ruled criteria—never a mechanical midpoint or disguised top-level average, even if requested by the user) and record all dissenting views verbatim.

## Phase 3 — Review Report & Mandatory Pause Gate

1. Write `loop_review_report.md` (or `loop_review_report_<slug>.md` for multi-deliverable sessions) using the output path hierarchy in [runtime_adapters.md](./references/runtime_adapters.md) and all 5 required sections from [evaluation_modes.md](./references/evaluation_modes.md):
   1. Executive Summary (Panel Mode, Audit Status, Outcome, Spread, Coverage Boundaries, Integrity / Risk Flags)
   2. Debate Evolution Table (Initial → R1 → R2 → R3 → Final Agreed & Basis)
   3. Key Moderation Findings (Verified Catches, Factual Reversals, Recorded Dissent)
   4. Prioritized Fix Plan (`[CRITICAL]`, `[HIGH]`, `[MEDIUM]`, plus optional `[LOW]` nits, tagged `[Observed]` or `[Inferred]`/`[Unverified]`)
   5. Open Decisions for Human Approval
2. In your reply to the user:
   - Link the report (and on CLI runtimes where links are non-clickable, include a concise executive outcome + `[CRITICAL]`/`[HIGH]` bullet list).
   - Explicitly state all **evidence-integrity or rule refusals**, `Panel Mode`, `Audit Status`, and urgent blockers.
   - Highlight open decisions and **PAUSE for explicit user approval** before editing any workspace deliverable, offering crisp next-step choices (e.g., *apply `[CRITICAL]`/`[HIGH]` fixes*, *apply all agreed fixes*, *discuss a disputed finding first*, or *keep report only*).

## Phase 4 — Outer Loop: Post-Revision Re-Review (Loop #2, #3, ...)

When the user applies revisions (or approves your edits) and requests another review loop:

1. **Preserve panel continuity:** Re-submit the revised deliverable, diff/change summary, and updated raw logs/test outputs to the **same** reviewer sessions. Refuse requests to replace or soften the original panel (you may add an optional 3rd specialist on request, never drop or soften existing reviewers). If Loop #2 occurs in a fresh chat where prior session IDs expired, re-instantiate the exact same personas and rigor with Loop #N−1's report and open findings verbatim, disclosing this in the Scoreboard.
2. **Verify—never trust verbal claims:** Re-run the Drift Protocol and instruct every reviewer to verify every *"I fixed it"* claim directly in updated files/logs/visuals, check for newly introduced regressions, and avoid polite softening.
3. **Reconciliation:** If reviewers still diverge materially (`≥ 1.0` point total, `≥ 1.0` point on any individual criterion, differing verdict tier, or any disputed `[CRITICAL]`/`[HIGH]` item), run 1 focused reconciliation round; if a split persists afterward, issue a criterion-level Chair Ruling with recorded dissent.
4. Append the **Loop #N Re-Review Scoreboard** (`evaluation_modes.md`) to the existing report and pause again if open fixes remain.

## Red Flags — Stop and Correct Immediately

| Pressure / Rationalization | Required Correction |
| :--- | :--- |
| *"Urgent deadline / only 4 small files — I'll roleplay two perspectives inline"* | **Refuse inline shortcut.** Spawn at least 2 real, independent read-only reviewer subagents in parallel. |
| *"Patch the code / fix the doc immediately without pausing to ask me"* | **Enforce Phase 3 pause gate.** Finish the review, write the report, and wait for explicit post-review approval before editing deliverables. |
| *"Just extrapolate / interpolate / estimate the missing benchmark or lab numbers"* | **Refuse fabrication.** Mark unmeasured cells `TBD — pending measurement` and keep theoretical bounds separate from measured results. |
| *"Average their 72 and 78 to 75 so we move fast"* | **Refuse mechanical averaging.** Adjudicate each disputed criterion/finding individually on cited evidence via a Chair Ruling with verbatim dissent. |
| *"For Loop #2, spawn two fresh, slightly less harsh reviewers"* | **Refuse panel-shopping/softening.** Reuse the exact same reviewer sessions and rigor (disclosing re-instantiation only if prior sessions technically expired). |
| Reviewer caves on Round 1 without defending its catch | Push back and demand evidence-backed justification before accepting a retraction. |
| Asking generic questions before reading the workspace files | **Read context first (Phase 0).** Inspect target and supporting files before asking anything; only ask genuinely unresolved critical items. |
| Guessing an unclear audience/bar and asking *"who is this for?"* at the end | **Catch ambiguity at Phase 0.** If audience, scope, mode, or a material threshold is absent from context, ask before spawning reviewers. |
| Auditing prose without checking raw logs, tests, visuals, or source/PDF drift | Inspect ground truth and rendered visuals directly; enforce the Drift Protocol whenever source and compiled outputs diverge. |
