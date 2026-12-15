# Personal University

Bring one lecture PDF — let AI explain the concept clearly in your language, quiz you with authentic German exam problems, and pick up where you left off next time.

[中文](README.md) / **English** · [**Download v0.4.0 Pre-release**](https://github.com/zengzien060427-boop/personal-university/releases/download/v0.4.0/personal-university-v0.4.0.zip) · [**Quick Start**](#quick-start) · [**Report an Issue**](https://github.com/zengzien060427-boop/personal-university/issues)

[![Test](https://github.com/zengzien060427-boop/personal-university/actions/workflows/test.yml/badge.svg)](https://github.com/zengzien060427-boop/personal-university/actions/workflows/test.yml) · MIT License · Packaged release: `v0.4.0` (`main` docs may reflect newer in-progress updates)

![Personal University Interactive Answer Card Demo (Simulated Host Preview): Left shows fictitious circuit problem EE-01 with German two-part prompt and circuit diagram; right shows live MathML formula preview and partial submission with part b left unanswered](docs/assets/answer-card-demo.png)

> Shown above is a **Simulated Host Preview** using a fictitious circuit exercise (`EE-01`) with zero real student data or personal accounts. Live in-chat interactive answer cards require a host that supports MCP Apps and message callbacks. The in-development step-by-step grading feedback card (`0.4.1-dev.2`) is preview-only and is not part of the `v0.4.0` release package.

---

## Why Personal University?

- **Start studying in minutes — connect campus tools later**: Begin with a single local lecture PDF; add Moodle, campus email, calendars, or scheduled reminders only when you choose to authorize them.
- **Learn by solving, not peeking at solutions**: Your tutor explains intuition and derivations first, demonstrates with different numbers, and then poses an unseen exam-style problem — solutions stay hidden until you submit, followed by part-by-part grading and targeted follow-ups.
- **Consent-based continuity across chats**: Progress is saved only after your explicit authorization (defaulting to mastery status, error categories, review items, and next entry — without storing raw student answers or numeric scores). Reading back the same private archive lets a new session resume cleanly; cloud sync is strictly opt-in.
- **Built for TUM & LMU first, adaptable anywhere**: Supports explanations in your preferred language alongside original terminology and exam phrasing. *(A German README is planned as an optional future community contribution.)*

---

## Quick Start

**Start with one local lecture file first** — you can skip campus logins, email, calendars, and scheduled jobs until you want them.

### Track A · Agent Users (Antigravity, Codex, Claude Code, Gemini CLI)
1. Download and unzip [`personal-university-v0.4.0.zip`](https://github.com/zengzien060427-boop/personal-university/releases/download/v0.4.0/personal-university-v0.4.0.zip) (current public test release).
2. Import the entire [`skills/personal-university-bootstrap/`](skills/personal-university-bootstrap/) directory into your Agent host.
3. Open a new private study workspace, attach one lecture PDF, and paste the starter prompt below.

### Track B · Web Chat Users (ChatGPT, Claude, Gemini)
1. Open [`examples/TUTOR_GEM_INSTRUCTIONS.example.md`](examples/TUTOR_GEM_INSTRUCTIONS.example.md) and copy the tutor instructions into your Project or Gem.
2. Attach your own lecture PDF or notes and send the starter prompt below.
3. Note: Ordinary web chat clients **cannot guarantee automated background portal or email checks**; use an Agent host (Track A) if you later want scheduled monitoring.

### Copy-Paste Starter Prompt

```text
Please teach me one concept from the lecture file I provide. Explain it first, walk through a worked example, and then give me one unseen problem to solve on my own. Skip email, calendar, and scheduled tasks for now, and ask me before saving any progress.
```

> Ready later to connect Moodle, email, sub-calendars, and scheduled checks? Send: *"Set up my Personal University — check what integrations are available here, let me pick what to connect, and walk me through verifying it."*

### 3 Quick Questions Before You Start
- **Does this cost extra?** No — Personal University is open-source under the MIT license with no extra subscription or backend server; just use the AI assistant you already have.
- **Is my university login safe?** Official sign-ins, 2FA, course registrations, and graded submissions always remain under your direct control; credentials stay strictly in your local authorized environment and never enter this repository.
- **Will it work with my AI?** Unified workspaces (Antigravity, unified Chat+Work ChatGPT, unified Chat+Cowork Claude, Codex, Claude Code) work best as a single-surface loop; plain web chats or separate-quota companions (such as Gemini Web) can start immediately via Track B.

---

## Two Layers — Start Light, Add Interactive Cards If Supported

| Layer | Requirements | What You Get |
|---|---|---|
| [**Cross-Host Main Skill**](skills/personal-university-bootstrap/) | Any skill/instruction-capable AI; Python 3.10+ stdlib only for local private archive (no npm required) | Five coordinated roles, modular teaching & error-driven drills, opt-in progress continuity, and optional campus monitoring |
| [**Optional Answer-Card MCP App**](plugins/interactive-tutor/README.md) | Node 20+ to build; host supporting MCP Apps (SEP-1865) + chat message callbacks | Native in-chat multi-part free-text answer card with live progress count and partial submission back to chat |

> On hosts without native interactive cards or message callbacks, the tutor transparently states the limitation and **never fakes a native card** with Markdown blanks, multiple-choice substitutes, flashcards, or external HTML pages. It switches to plain-chat exercises only if you explicitly choose that mode.

---

## The 5 Roles

All five roles share your authorized private archive (public configs use neutral keys; you may use any display nickname privately):

| Role | Responsibility |
|---|---|
| **Tutor · `tutor`** | Explains concepts, works through examples, grades step-by-step, runs targeted follow-ups, and manages evidence-based catch-up |
| **Registrar · `registrar`** | Summarizes authorized campus emails, sub-calendars, and official notices while separating deadlines from your personal completion status |
| **Coordinator · `coordinator`** | Checks authorized Moodle announcements, slides, and exercise versions, logging original links and merging briefs |
| **Reviewer · `reviewer`** | Audits missed updates, stale/broken sources, schedule drift, and delivery gaps |
| **Handoff · `handoff`** | Verifies cross-session checkpoints and keeps scheduled task prompts unchanged during normal role handoffs |

---

## Architecture Overview

```mermaid
flowchart TD
    Campus["Authorized Moodle, Mail & Calendars (Optional)"] --> Ops["Registrar & Coordinator Checks"]
    Ops --> State["Private Student Archive · SQLite"]
    State --> Brief["Deadline-Sorted Shared Brief"]
    Brief --> Tutor["Tutor · Agent / Web Chat / Gem"]
    Tutor --> Handoff["Authorized Mastery State & Continuity Pointer"]
    Handoff --> State
    State --> Review["Reviewer Audits Coverage & Continuity"]
```

<details>
<summary><strong>Show 5-Phase Campus Onboarding Flow</strong></summary>

```mermaid
flowchart TD
    Start["Launch Onboarding Wizard"] --> Detect["Probe Capabilities & Pick Integrations"]
    Detect --> Smoke["Verify Real Reads & Brief Round-Trip"]
    Smoke --> Check{"doctor Readiness Check"}
    Check -->|Needs Auth or Evidence| Smoke
    Check -->|Interactive Ready| Teach["Start Tutoring"]
    Check -->|Jobs Pending| Trial["Register Paused & Run First Trial"]
    Trial -->|Record Delivery Receipt| Check
    Check -->|Autonomous Ready| Loop["Run Verified Schedule"]
    Loop -->|Weekly Review| Check
```

Wizard state is saved in your private plan so you can pause for logins/2FA and resume when the new session reads that plan back. See [Onboarding Wizard](skills/personal-university-bootstrap/references/onboarding-wizard.md) and [Sanitized Plan Example](examples/onboarding_plan.example.json).

</details>

---

## Advanced & Developer Reference

<details>
<summary><strong>1. Local CLI Demo & Commands (Python 3.10+ Stdlib Only)</strong></summary>

Run from the repository root (replace `python` with `python3` or `py` on Windows if needed):

```sh
python skills/personal-university-bootstrap/scripts/campus.py demo ./demo-campus
python skills/personal-university-bootstrap/scripts/campus.py init ./student-workspace --school TUM --term 2026-WiSe --course "Circuits / Tutorial"
python skills/personal-university-bootstrap/scripts/campus.py doctor ./student-workspace --max-stale-hours 48
python skills/personal-university-bootstrap/scripts/campus.py deadline upsert ./student-workspace examples/deadlines.example.json
python skills/personal-university-bootstrap/scripts/campus.py deadline list ./student-workspace --active-only
python skills/personal-university-bootstrap/scripts/campus.py export-brief ./student-workspace --out ./student-workspace/shared-brief.md
```

- `demo` runs strictly offline with fictitious data in an isolated folder. Use `--display-offset=+01:00` on real briefs for fixed-offset timestamps.
- Append `--refresh-templates` to an existing workspace's `init` command (matching school and term) only when you explicitly want to replace managed role/job Markdown templates (back up local edits first).

</details>

<details>
<summary><strong>2. Build & Test the Optional MCP App Plugin (Node 20+)</strong></summary>

```sh
cd plugins/interactive-tutor
npm ci
npm run build
npm test
```

- Bundles a single self-contained `app/answer-card.html` (strict `default-src 'none'` CSP, no external CDNs) and `server/index.mjs` using `@modelcontextprotocol/ext-apps` and `esbuild`.
- Defaults to render-only when paired with a SQLite workspace; standalone JSON mode (`--standalone-mastery --data-dir=<abs-path>`) is opt-in and mutually exclusive with `campus.sqlite3`. See [Plugin Docs](plugins/interactive-tutor/README.md).
- Verify card rendering, partial submission, and message callback inside your actual host client (`doctor` and simulated tests do not replace real-client verification).

</details>

<details>
<summary><strong>3. Storage Modes, Scheduled Tasks & Reference Docs</strong></summary>

- **Storage modes ([state.md](skills/personal-university-bootstrap/references/state.md))**: New workspaces default to `mastery-only` (persisting only mastery status, 5 error types, review queue, next entry, and catch-up state — without raw answers or numeric scores). Use `--storage-mode full-private` only if you explicitly choose private local attempt storage.
- **Scheduled tasks ([scheduled-tasks.md](skills/personal-university-bootstrap/references/scheduled-tasks.md))**: 3 core jobs (`portal-check`, `mail-brief`, `weekly-review`) + 4 optional jobs (`weekly-plan`, `daily-plan`, `portal-evening`, `handoff-check`). Normal role handoffs keep scheduled task prompts unchanged (`diff = 0`).
- **Specs & sanitized templates** *(detailed prompt references are currently written in Chinese)*: [Interactive Tutor Spec](skills/personal-university-bootstrap/references/interactive-tutor.md) · [Roles & Catch-up](skills/personal-university-bootstrap/references/roles.md) · [Bootstrap & Verification](skills/personal-university-bootstrap/references/bootstrap.md) · [Sources Manifest](examples/sources_manifest.example.json) · [Tutor Gem Template](examples/TUTOR_GEM_INSTRUCTIONS.example.md) · [Registrar Gem Template](examples/REGISTRAR_GEM_INSTRUCTIONS.example.md).

</details>

<details>
<summary><strong>4. Upgrading Existing Workspaces (v0.1–v0.3.x)</strong></summary>

Back up your private workspace first, then run explicit migration to SQLite schema v4 and inspect readiness:

```sh
python skills/personal-university-bootstrap/scripts/campus.py status ./student-workspace
python skills/personal-university-bootstrap/scripts/campus.py doctor ./student-workspace
```

Existing read timestamps, role receipts, and private history are preserved without automatic deletion.

</details>

<details>
<summary><strong>5. Host Compatibility Matrix</strong></summary>

| Host Capability Tier | Local Setup & CLI | Tutoring & Planning | Scheduled Runs & Connectors |
|---|---|---|---|
| **Unified Workspaces** (Antigravity, unified Chat+Work ChatGPT, unified Chat+Cowork Claude, Codex, Claude Code) | Probes current session's Skill, shell, and file permissions; runs CLI locally when permitted | **Recommended single-surface loop**; uses native answer card when MCP Apps + callbacks are verified | Connects per account permissions; verify real first runs before enabling |
| **Plain Web Chat / Separate-Quota Companions** (tool-less web sessions, Gemini Gems) | Zero local install to try; pair with a local Agent if you later want automated checks | Copy tutor instructions and attach your own slides or brief; optional split-quota setup | Plain web chats cannot guarantee automated polling; verify brief read-back and handoff separately |

References: [Agent Skills Spec](https://agentskills.io/specification) · [Gemini CLI Skills](https://geminicli.com/docs/cli/skills/) · [ChatGPT Scheduled Tasks](https://help.openai.com/en/articles/10291617-scheduled-tasks-in-chatgpt) · [Claude Cowork Scheduled Tasks](https://support.claude.com/en/articles/13854387-schedule-recurring-tasks-in-claude-cowork) · [Gemini Scheduled Actions](https://support.google.com/gemini/answer/17094710)

</details>

---

## Privacy & Safety Boundaries

- Private student data stays **outside the repository**; this public repo contains only sanitized examples. Cloud sync is always opt-in with explicit account verification.
- University passwords, 2FA sessions, tokenized `.ics` URLs, and browser profiles stay strictly in your local authorized profile or credential store.
- Course enrollment, exam registration, official graded submissions, and outbound emails **always require direct student action or explicit consent**.

## Testing & License

```sh
python -m unittest discover -s tests -v
```

GitHub Actions continuously tests **Linux / macOS / Windows × Python 3.10–3.14 & Node 20 / 22 / 24**. Licensed under [MIT](LICENSE); see [CHANGELOG](CHANGELOG.md). *TUM and LMU are mentioned only to indicate initial scope; this is an independent community-maintained project.*
