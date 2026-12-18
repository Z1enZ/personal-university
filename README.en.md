# Personal University

**Could you solve it without the lecture notes?** Bring the step that lost you. Get one hint, try a fresh problem and find out exactly what to practise. Optional deadline reminders can follow once you connect and verify campus sources.

**Try it in your usual AI chat.** Paste a practice question or a short excerpt you can share, then send this prompt. No installation or campus login needed for this sample.

> I followed this in class but got stuck here: ___. Ask what I tried. Give one hint without revealing the solution, then let me try a similar problem independently. After I reply, check each step and suggest one thing to practise. Don’t create a study record or connect any accounts.

This prompt samples the teaching style. Native answer cards require a compatible host with working submission callbacks. [See the roadmap](ROADMAP.md).

[中文](README.md) / **English** · [**Download v0.4.0 Pre-release**](https://github.com/Z1enZ/personal-university/releases/download/v0.4.0/personal-university-v0.4.0.zip) · [**Quick Start**](#quick-start) · [**Report an Issue**](https://github.com/Z1enZ/personal-university/issues)

[![Test](https://github.com/Z1enZ/personal-university/actions/workflows/test.yml/badge.svg)](https://github.com/Z1enZ/personal-university/actions/workflows/test.yml) · MIT License · Packaged release: `v0.4.0` (`main` docs may reflect newer in-progress updates)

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

Already tried a question? Choose the next step by what your current session can do. You can keep using the sample on its own.

### Track A · Import the Skill
If your AI supports Skill folders, [download the public test package](https://github.com/Z1enZ/personal-university/releases/download/v0.4.0/personal-university-v0.4.0.zip), unzip it and import [the whole Skill folder](skills/personal-university-bootstrap/). Attach a lecture excerpt and try the prompt below.

### Track B · Use tutor instructions
If your AI accepts instructions, add the [tutor instructions](examples/TUTOR_GEM_INSTRUCTIONS.example.md) to a private project or conversation and try the same prompt. Check archive access, scheduling and notifications separately before relying on them.

### Copy-Paste Starter Prompt

```text
Please teach me one concept from the lecture file I provide. Explain it first, walk through a worked example, and then give me one unseen problem to solve on my own. Skip email, calendar, and scheduled tasks for now, and ask me before saving any progress.
```

> Ready later to connect Moodle, email, sub-calendars, and scheduled checks? Send: *"Set up my Personal University — check what integrations are available here, let me pick what to connect, and walk me through verifying it."*

### 3 Quick Questions Before You Start
- **Does this cost extra?** The project is free under MIT and requires no dedicated server. AI services and connectors may have plan fees or usage limits.
- **How do I protect my account?** Sign in on the official campus site and handle 2FA, registration and submissions yourself. Keep passwords, codes and private subscription links out of chats and repositories.
- **Will it work with my AI?** Start with Track B. For automation, verify archive access, connectors and scheduled runs separately in your current session.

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
| **Tool-enabled sessions** (e.g. Antigravity, ChatGPT, Claude, Codex, Claude Code, Gemini CLI) | Probes current session's Skill, shell, and file permissions; runs CLI locally when permitted | **Recommended single-surface loop**; uses native answer card when MCP Apps + callbacks are verified | Connects per account permissions; verify real first runs before enabling |
| **Chat-only or separate tutoring** (e.g. web chats, Gems) | Try tutoring first and connect an authorized agent for polling later | Attach slides or a private brief. Quota sharing depends on your plan | Verify brief access and handoff imports separately. Use manual updates without a scheduler |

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
