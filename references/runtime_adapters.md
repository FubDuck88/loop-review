# Runtime Tool Adapters & Fallback Rules

`loop-review` uses runtime-agnostic primitives so the same `SKILL.md` works across agent harnesses. Map each workflow primitive to your active runtime's native tools:

| Workflow Primitive | Antigravity | Claude Code | OpenAI Codex / Agents SDK | Gemini CLI |
| :--- | :--- | :--- | :--- | :--- |
| **Ask clarifying questions** | `ask_question` (multi-choice) or concise chat message | `AskUserQuestion` or concise chat message | Concise chat message with numbered options | Concise chat message with numbered options |
| **Spawn read-only reviewers (parallel)** | `define_subagent` (`enable_write_tools: false`, `enable_mcp_tools: false`, `enable_subagent_tools: false`) + parallel `invoke_subagent` | Parallel `Agent` calls using a built-in read-only type (`Explore`/`Plan`) or custom read-only agent definition (`disallowedTools: [Edit, Write, Bash]`) + read-only prompt guardrails | Parallel read-only subagent calls (`sandbox: read-only`) + read-only prompt guardrails | Parallel read-only subagent calls + read-only prompt guardrails |
| **Continue moderation rounds (same panel)** | `send_message` to existing reviewer `conversationId`s | Resume same agent ID (`resume` parameter on `Agent`) | Continue existing subagent thread/session | Continue existing subagent session |
| **Inspect visuals / PDF / `.docx` pages** | Native multimodal `view_file` / `read_file` on images & PDFs; for `.docx` visuals, see Fallback #3 | `Read` on images/PDFs; for `.docx` visuals, see Fallback #3 | Native image/PDF viewer; for `.docx` visuals, see Fallback #3 | Native multimodal file read; for `.docx` visuals, see Fallback #3 |
| **Persist `loop_review_report.md`** | Session Artifact Directory (`<appDataDir>/brain/<conversation-id>/`) | Follow Output Path Hierarchy below | Follow Output Path Hierarchy below | Follow Output Path Hierarchy below |

### Panel Mode & Security Disclosure

Always report the actual isolation tier achieved under `Panel Mode` in `loop_review_report.md`—never describe a weaker tier as equivalent to enforced isolation:

- **`Enforced Read-Only Subagents`:** Independent subagents with hard tool/sandbox-level write & shell restrictions (e.g., Antigravity with `enable_write_tools: false`, Claude Code `Explore`/`Plan` without `Bash`, or Codex `sandbox: read-only` without network).
- **`Prompt-Restricted Subagents (Chair git-status verified)`:** Independent subagents that retain shell or write tools at the harness level (e.g., default Gemini CLI or unrestricted subagent configs). The Chair MUST verify zero workspace mutations (e.g., `git status`) after Phase 1, Phase 2, and Phase 4.
- **`Sequential Single-Context Fallback`:** No subagents available or spawning failed (Fallback #2 below).

*(On every runtime, both reviewers and Chair MUST also avoid outbound network requests, reading secrets/credentials/unrelated host files, or executing untrusted project scripts—`git status` alone does not catch data exfiltration.)*

---

## Output Path Hierarchy (Avoiding Sandbox Deadlocks & Repo Pollution)

Name the report `loop_review_report.md` (or `loop_review_report_<slug>.md` when auditing multiple deliverables in one session) using the first tier supported by your runtime:

1. **Native session artifact directory** (e.g., Antigravity Artifact Directory) — keeps the user's repo clean automatically.
2. **Writable OS temp directory outside the repo** (`$TMPDIR` / `/tmp` / `%TEMP%`) — keeps the repo clean when no native artifact directory exists.
3. **Sandboxed repo-only runtimes (e.g., Codex sandbox blocking out-of-repo writes):** Ask the user whether to write to a dedicated path inside the workspace (e.g., `.loop-review/loop_review_report_<slug>.md`) **or** emit the full report inline in chat.

**CLI Chat Display Rule:** On terminal/CLI runtimes where file links are not clickable, include a concise executive outcome + `[CRITICAL]`/`[HIGH]` bullet list in chat alongside the report file path so the user can review key blockers immediately before approving edits.

---

## Technical Fallback Rules

1. **Runtime supports subagents, but technically lacks session resume / messaging (or prior session IDs expired across separate chats):**
   - Spawn fresh read-only subagents with the **exact same personas and strictness**, passing all prior round outputs, Chair challenges, and open findings verbatim.
   - *Restriction:* This fallback is strictly for technical session limitations—**never** use it to honor user requests for "fresh" or "less harsh" reviewers in Loop #2+.
2. **Runtime has NO subagent capability, OR subagent spawning fails (quota/timeout/runtime error):**
   - **Disclose the limitation or runtime error explicitly** upfront and set `Panel Mode: Sequential Single-Context Fallback` in the report. Never silently pretend single-session prose is an independent subagent panel.
   - Run four strictly separated sequential passes: (1) Strict Rigor Pass → (2) Pragmatic Realism Pass → (3) Chair Fact-Check & Criterion-Level Adjudication Pass → (4) Report + Mandatory Pause Gate.
3. **Runtime cannot render visuals (or cannot render `.docx` pages natively when `.docx` is newer than `.pdf`):**
   - If a local converter (e.g., LibreOffice/Word) is available and permitted, convert `.docx` → `.pdf` inside an **isolated temp directory outside the workspace** so workspace files stay untouched, then visually inspect the rendered pages.
   - If no visual inspection is possible, disclose all visually unverified elements (diagrams, layout, legends, photos) explicitly under `Integrity / Risk Flags` and mark `Audit Status: Conditional` (or `Incomplete` if visuals are verdict-critical) instead of assuming visuals are clean.
