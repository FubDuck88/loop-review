# Evaluation Modes, Grading Presets & Report Contract

Reference companion for `loop-review`.

---

## 1. Choosing the Evaluation Mode (Context-Adaptive)

Select the mode in Phase 0 based on workspace files, domain context, and user prompt:

| Signal in Context | Selected Mode |
| :--- | :--- |
| Workspace contains a rubric/marking scheme PDF, markdown, or JSON | **Mode A — Rubric Mode** using the workspace's exact criteria, weights, and scale. |
| Academic/engineering report, thesis, research paper, or scored grant/proposal (no rubric file present) | **Mode A — Default 100-Point Rubric** (0.5-point increments) + relevant grading scale if academic, or raw `/100` standing. |
| Code, PR, architecture RFC, PRD, product spec, UI/UX design, or internal technical doc | **Mode B — Severity & Verdict Mode** (`Approve` / `Approve with Minor Revisions` / `Request Changes` / `Block`). |
| Prompt conflicts with domain default (e.g., user mentions numeric scores on a product spec) OR context is mixed/ambiguous | Trigger **Phase 0 Ambiguity Gate**: ask which mode to use with a recommended default. |

---

## 2. Mode A — Default 100-Point Rubric & Grading Presets

Use only when Mode A applies and no workspace rubric exists. Score every criterion in **0.5-point increments**.

| # | Criterion | Max | Core Evidence Checked |
| :-: | :--- | :-: | :--- |
| **1** | **Problem Framing, Objectives & Scope** | 10 | Clear motivation/hypothesis, measurable goals, explicit scope boundaries and exclusions. |
| **2** | **Methodology, Setup & Assumptions** | 20 | Sound design/experimental/analytical setup, justified parameters, boundary conditions, reproducibility. |
| **3** | **Analytical / Technical Rigor** | 25 | First-principles soundness, valid derivations/logic/models, assumption consistency, non-circular verification. |
| **4** | **Evidence, Results & Critical Discussion** | 25 | Raw ground-truth fidelity (logs, tests, datasets, visuals), uncertainty bounds, sensitivity checks, honest root-cause analysis. |
| **5** | **Recommendations, Verification & Closure** | 10 | Verified fixes/redesigns (or actionable experimental/operational improvements), realistic feasibility, crisp conclusion. |
| **6** | **Clarity, Structure, Visuals & Citations** | 10 | Readable layout, legible figures/tables/equations, zero broken references or raw syntax leaks, complete citations. |

### Optional Grading Scale Presets (Apply Only When Relevant to Context)

| Preset | Mapping |
| :--- | :--- |
| **Raw 100-Point Standing (Default)** | `90–100` Exceptional · `80–89.5` Strong · `70–79.5` Solid · `60–69.5` Needs Revision · `<60` Major Rework |
| **US 4.0 / Standard Letter** | `93+` A · `90–92.5` A− · `87–89.5` B+ · `83–86.5` B · `80–82.5` B− · `77–79.5` C+ · `73–76.5` C · `70–72.5` C− · `60–69.5` D · `<60` F |
| **UK Honours Classification** | `70+` First-Class (1st) · `60–69.5` Upper Second (2:1) · `50–59.5` Lower Second (2:2) · `40–49.5` Third (3rd) · `<40` Fail |
| **Malaysian Public University (e.g., UTHM/UTM)** | `85+` A · `80–84.5` A− · `75–79.5` B+ · `70–74.5` B · `65–69.5` B− · `60–64.5` C+ · `55–59.5` C · `50–54.5` C− · `45–49.5` D+ · `40–44.5` D · `<40` E |

---

## 3. Mode B — Severity & Verdict Contract

Use for code, PRs, RFCs, PRDs, designs, and operational reviews.

### Panel Verdicts
- **Approve:** Ready to merge, ship, or sign off; no `[CRITICAL]` or `[HIGH]` issues open.
- **Approve with Minor Revisions:** Sound overall; only `[MEDIUM]` or `[LOW]` items remain and do not block sign-off.
- **Request Changes:** Material `[HIGH]` defects, unproven assumptions, or doc-vs-code mismatches must be resolved before sign-off.
- **Block:** One or more `[CRITICAL]` safety, correctness, security, data-integrity, or architectural blockers prevent release/approval.

### Finding Severity Definitions
- **`[CRITICAL]` (Blocker):** Data loss, security/auth bypass, double-charge/corruption, fabricated/unverified core claim, broken invariant, or major failure mode.
- **`[HIGH]` (Material Defect):** Significant technical gap, missing test/measurement for a core guarantee, misleading chart/table, or high-impact usability/operational flaw.
- **`[MEDIUM]` (Important Improvement):** Scope clarification, maintainability cleanup, edge-case hardening, or presentation/formatting fix.
- **`[LOW]` (Non-Blocking Nit / Optional Polish):** Style preference, minor wording polish, or optional cleanup that must never inflate `[MEDIUM]` or block approval.

---

## 4. Required Report Contract (`loop_review_report.md`)

Write `loop_review_report.md` (or `loop_review_report_<slug>.md` when auditing multiple deliverables in one session) using the path hierarchy in [runtime_adapters.md](./runtime_adapters.md) with these exact 5 sections in order:

- **Panel Mode:** Always declare the isolation tier achieved (`Enforced Read-Only Subagents`, `Prompt-Restricted Subagents (Chair git-status verified)`, or `Sequential Single-Context Fallback`).
- **Audit Status:** `Complete` (all required checks within declared scope ran), `Conditional (<limitations>)` (completed with material limits such as unexecuted tests or unrendered visuals), or `Incomplete (<missing essentials>)` (critical evidence unreadable/missing).
- **Evidence Tags (Section 4):** Tag each finding `[Observed]` (directly verified in source, tests, logs, CSVs, or visuals) vs. `[Inferred]` / `[Unverified]` (static deduction or unexecuted check).

```markdown
# Loop Review Report — <Deliverable Name>

## 1. Executive Summary
- **Loop:** #1 (Initial Review)
- **Panel Mode:** <Enforced Read-Only Subagents | Prompt-Restricted Subagents (Chair git-status verified) | Sequential Single-Context Fallback>
- **Audit Status:** <Complete | Conditional (<material limitations>) | Incomplete (<blocking missing evidence>)>
- **Target Scope & Coverage:** <files audited + explicit coverage boundaries if large>
- **Evaluation Mode:** <Mode A (quote exact workspace rubric criterion weights if present, or 100-pt default + scale) | Mode B (Severity & Verdict)>
- **Panel:** Reviewer 1 (<Lens>) · Reviewer 2 (<Lens>) [· Reviewer 3 (<Lens>)]
- **Final Outcome:** <Moderated Score & Grade | Consensus Verdict>
- **Initial vs. Final Spread:** <e.g., 69.5 vs. 82.0 -> 75.0 agreed | Block vs. Request Changes -> Request Changes>
- **Integrity / Risk Flags:** <Explicit refusals, stale artifact drift, UNREADABLE/BLOCKED inputs, unexecuted checks, or "None">

## 2. Debate Evolution
<!-- Add a "Rev 3 (Init)" column and third value in R1/R2/R3 cells when 3 reviewers run; mark unused rounds "—" on early stop. -->
| Criterion / Dimension | Rev 1 (Init) | Rev 2 (Init) | R1 (Rev1 / Rev2) | R2 (Rev1 / Rev2) | R3 (Rev1 / Rev2) | Final Agreed | Basis |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| ... | ... | ... | ... / ... | ... / ... | ... / ... | ... | Unanimous / Chair Ruling |

## 3. Key Moderation Findings
- **Verified High-Impact Catches:** <exact file/line/page/log citations>
- **Factual Reversals & Dropped Penalties:** <claims disproven during Chair fact-check>
- **Recorded Dissent (if Chair Ruling applied):** <exact criterion-level dissenting view and rationale>

## 4. Prioritized Fix Plan
- **`[CRITICAL]` `[Observed|Inferred]`** <Issue + exact location + concrete mechanism/fix + expected impact>
- **`[HIGH]` `[Observed|Inferred]`** <Issue + exact location + concrete mechanism/fix + expected impact>
- **`[MEDIUM]` `[Observed|Inferred]`** <Issue + exact location + legitimate fix + expected impact>
- **`[LOW]` `[Observed|Inferred]`** <Optional non-blocking polish, if any>

## 5. Open Decisions for Human Approval
- <Trade-offs, scope calls, or rule refusals requiring explicit user sign-off before editing>
```

### Appended Section for Outer Loops (`Loop #2+`)

```markdown
---

## Loop #<N> Re-Review Scoreboard
- **Revisions Audited:** <files/diffs/new ground-truth outputs>
- **Panel Mode & Continuity:** <Panel Mode> · <Same sessions reused | Re-instantiated identical personas due to cross-chat expiry>
- **Audit Status:** <Complete | Conditional (<limitations>) | Incomplete (<missing essentials>)>
- **Previous Outcome (Loop #<N-1>):** <score or verdict>
- **Updated Outcome (Loop #<N>):** <score or verdict> (<delta>)
- **Chair Ruling / Recorded Dissent:** <None | criterion-level ruling & verbatim dissent>
- **Integrity / Risk Flags:** <Explicit refusals, drift status, UNREADABLE/BLOCKED inputs, unverified claims, or "None">
- **Verified Fixes:** <bullet list confirmed directly against updated ground truth>
- **Remaining / Newly Introduced Issues:** <bullet list or "None">
```
