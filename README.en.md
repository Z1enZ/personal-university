# Personal University

<p align="left">
  <a href="README.md">中文</a> ·
  <a href="README.en.md"><strong>English</strong></a>
</p>

<p align="left">
  <a href="https://github.com/zengzien060427-boop/personal-university/actions/workflows/test.yml">
    <img src="https://github.com/zengzien060427-boop/personal-university/actions/workflows/test.yml/badge.svg" alt="Test" />
  </a>
  <a href="LICENSE">
    <img src="https://img.shields.io/badge/License-MIT-blue.svg" alt="MIT License" />
  </a>
  <img src="https://img.shields.io/badge/Version-v0.4.0-informational.svg" alt="v0.4.0" />
  <img src="https://img.shields.io/badge/Python-3.10%2B-3776AB.svg" alt="Python 3.10+" />
  <img src="https://img.shields.io/badge/MCP%20App-SEP--1865-6D28D9.svg" alt="MCP App SEP-1865" />
</p>

**Turn your favorite AI assistant into a personal university team** — track Moodle slides, campus emails, and deadlines automatically, practice exam problems with a **native in-chat interactive answer card**, and pick up right where you left off across sessions.

> Initially tailored for **TUM (Technical University of Munich)** and **LMU (LMU Munich)**, and adaptable to other universities. Local-first private workspace, open-source under MIT.

---

## Why Personal University?

- **Stop chasing scattered updates**: Pull Moodle announcements, new lecture PDFs, campus emails, and multiple sub-calendars into one prioritized deadline brief.
- **Never lose your place between chats**: Each course keeps a clean learning checkpoint, weak-spot error categories, and next module — start a fresh chat and resume immediately.
- **Actually learn, don't just read solutions**: Your tutor explains intuition first, walks through a different example, and then gives you an unseen practice problem — **solutions stay strictly hidden until you submit**, followed by step-by-step grading and targeted follow-ups.
- **Built for bilingual / foreign-language courses**: Learn in your preferred language while keeping authentic course terminology, notation, and original exam phrasing (e.g., Chinese/English explanations + German terms & TUM exam prompts).
- **Privacy-minimal by default**: Only persists *mastery status, error categories, review queue, next entry, and catch-up state* — **no raw student answers or numeric scores stored by default**. Official logins, course registrations, and graded submissions always stay under your direct control.

---

## 3-Step Quick Start

### 1. Install the Main Skill
Import the [`skills/personal-university-bootstrap/`](skills/personal-university-bootstrap/SKILL.md) folder into any Agent Skills–compatible host (Antigravity, Codex, Claude Code, Gemini CLI — or use the included prompt templates in ChatGPT / Claude / Gemini Web).

### 2. Launch the Setup Wizard in One Sentence
In a new private student workspace, send:

> Set up my Personal University — check what integrations are available here, let me pick what to connect, and walk me through verifying it.

The agent silently probes available tools, presents a single multi-select setup menu (portals, email, calendars, teaching style, and schedules), and runs a read-only readiness check (`doctor`).

### 3. Start Studying (Optional Native Answer Card)
Try a focused study session right away:

> Explain Kirchhoff's Current Law intuitively with a worked example, then give me an unseen multi-part German exam problem to solve on my own.

If your client supports **MCP Apps (SEP-1865)** (such as Antigravity), install the bundled [`plugins/interactive-tutor/`](plugins/interactive-tutor/README.md) plugin to render **native multi-part free-text answer cards right inside the chat** — with live progress counters, partial submission support, and one-click submission back to your tutor for grading.

---

## The 5 Roles

All five roles share one private student archive (public configs use neutral keys; you can give them any nickname you like in your private workspace or Gems):

| Role | Responsibility |
|---|---|
| **Tutor · `tutor`** | Teaches one module at a time, demonstrates with visuals/examples, grades step-by-step, and adapts follow-up drills |
| **Registrar · `registrar`** | Processes campus emails, calendars, and official notices while separating deadlines from your personal completion status |
| **Coordinator · `coordinator`** | Checks Moodle announcements, slides, and exercise versions, recording canonical links and merging daily briefs |
| **Reviewer · `reviewer`** | Audits missed updates, stale/broken sources, schedule drift, and delivery health |
| **Handoff · `handoff`** | Keeps cross-session continuity accurate and verifies clean role handoffs without altering scheduled task prompts |

---

## Two Layers — Start Simple, Add What You Need

| Layer | Requirements | Best For |
|---|---|---|
| [**Cross-Host Main Skill**](skills/personal-university-bootstrap/SKILL.md) | Any prompt/skill-capable AI; Python 3.10+ stdlib only for local archive (zero npm deps) | **Everyone (start here)**: 5-role setup, campus tracking, deadline briefs, and cross-session tutoring |
| [**Optional Interactive Answer-Card Plugin**](plugins/interactive-tutor/README.md) | Node 20+ to build; host supporting MCP Apps + chat message callback | Students who want **native multi-line subjective answer cards** inside the chat with one-click submit |

> On clients without native interactive cards, the tutor transparently reports the limitation and **never fakes a native card** with Markdown blanks, multiple-choice substitutes, flashcards, or external HTML pages.

---

## How It Fits Together

```mermaid
flowchart TD
    Campus["Authorized Moodle, Mail & Calendars"] --> Ops["Registrar & Coordinator Checks"]
    Ops --> State["Private Student Archive · SQLite"]
    State --> Brief["Deadline-Sorted Shared Brief"]
    Brief --> Tutor["Tutor · Agent / Web Chat / Gem"]
    Tutor --> Handoff["Revisioned Handoff & Mastery State"]
    Handoff --> State
    State --> Review["Reviewer Audits Coverage & Continuity"]
```

<details>
<summary><strong>Show 5-Phase Onboarding Wizard Flow</strong></summary>

```mermaid
flowchart TD
    Start["One-Sentence Setup"] --> Detect["Probe Capabilities & Pick Integrations"]
    Detect --> Smoke["Verify Real Reads & Brief Round-Trip"]
    Smoke --> Check{"doctor Readiness Check"}
    Check -->|Needs Auth or Evidence| Smoke
    Check -->|Interactive Ready| Teach["Start Tutoring"]
    Check -->|Jobs Pending| Trial["Register Paused & Run First Trial"]
    Trial -->|Record Delivery Receipt| Check
    Check -->|Autonomous Ready| Loop["Run Verified Schedule"]
    Loop -->|Weekly Review| Check
```

Progress is saved in your private onboarding plan so you can pause for logins/2FA and resume in a new chat. See [Onboarding Wizard](skills/personal-university-bootstrap/references/onboarding-wizard.md) and [Sanitized Plan Example](examples/onboarding_plan.example.json).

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

- `demo` runs a full offline fixture (global sources, deadlines, brief export, and handoff import) in an isolated folder. Use `--display-offset=+01:00` on real briefs for fixed-offset timestamps.
- Append `--refresh-templates` to an existing workspace's `init` command (matching school and term) only when you explicitly want to replace managed role/job Markdown templates.

</details>

<details>
<summary><strong>2. Build & Test the Optional MCP App Plugin (Node 20+)</strong></summary>

```sh
cd plugins/interactive-tutor
npm install
npm run build
npm test
```

- Bundles a single self-contained `app/answer-card.html` (strict `default-src 'none'` CSP, zero external CDNs) and `server/index.mjs` using `@modelcontextprotocol/ext-apps` and `esbuild`.
- Defaults to **render-only** (`render_answer_card`) when paired with a SQLite workspace so `campus.py` stays the single writer; standalone JSON persistence (`--standalone-mastery --data-dir=<abs-path>`) is opt-in and mutually exclusive with `campus.sqlite3`. See [Plugin Docs](plugins/interactive-tutor/README.md).

</details>

<details>
<summary><strong>3. Storage Modes, Scheduled Tasks & Reference Docs</strong></summary>

- **Storage modes ([state.md](skills/personal-university-bootstrap/references/state.md))**: New workspaces default to `mastery-only` (persisting only mastery status, 5 error types, review queue, next entry, and catch-up state — blocking raw answers and scores). Pass `--storage-mode full-private` only if you explicitly want private local attempt records.
- **Scheduled tasks ([scheduled-tasks.md](skills/personal-university-bootstrap/references/scheduled-tasks.md))**: 3 core jobs (`portal-check`, `mail-brief`, `weekly-review`) + 4 optional jobs (`weekly-plan`, `daily-plan`, `portal-evening`, `handoff-check`). Normal role handoffs keep scheduled prompts frozen (`diff = 0`) and update routing pointers in place.
- **Specs & sanitized templates** *(detailed prompt templates are currently in Chinese)*:
  - [Interactive Tutor Spec](skills/personal-university-bootstrap/references/interactive-tutor.md) · [Roles & Catch-up](skills/personal-university-bootstrap/references/roles.md) · [Bootstrap & Verification](skills/personal-university-bootstrap/references/bootstrap.md)
  - [Sources Manifest](examples/sources_manifest.example.json) · [Tutor Gem Template](examples/TUTOR_GEM_INSTRUCTIONS.example.md) · [Registrar Gem Template](examples/REGISTRAR_GEM_INSTRUCTIONS.example.md)

</details>

<details>
<summary><strong>4. Upgrading Existing Workspaces (v0.1–v0.3.x)</strong></summary>

Back up your private workspace folder first, then run an explicit migration to SQLite schema v4 and check readiness:

```sh
python skills/personal-university-bootstrap/scripts/campus.py status ./student-workspace
python skills/personal-university-bootstrap/scripts/campus.py doctor ./student-workspace
```

Existing read timestamps, role receipts, and private learning history are preserved without silent deletion.

</details>

<details>
<summary><strong>5. Host Compatibility Matrix</strong></summary>

| Host | Local Setup & CLI | Tutoring & Planning | Scheduled Runs & Connectors |
|---|---|---|---|
| Codex, Claude Code, Antigravity, Gemini CLI | Auto-probes Skill, shell, and file permissions; runs CLI locally | Full role-based tutoring; native answer cards on MCP Apps hosts | Connects per account permissions; verify real first runs before enabling |
| ChatGPT Projects, Claude Projects | Instructions & uploaded files; pair with local CLI agent if desired | Great with shared briefs and revisioned handoff blocks | Verify how background tasks access sources and shared state |
| Gemini Gems / Web Chats | Copy role instructions and attach/update shared brief | Smooth for hybrid low-quota daily tutoring | Separately verify brief read-back and handoff import |

References: [Agent Skills Spec](https://agentskills.io/specification) · [Gemini CLI Skills](https://geminicli.com/docs/cli/skills/) · [ChatGPT Scheduled Tasks](https://help.openai.com/en/articles/10291617-scheduled-tasks-in-chatgpt) · [Claude Cowork Scheduled Tasks](https://support.claude.com/en/articles/13854387-schedule-recurring-tasks-in-claude-cowork) · [Gemini Scheduled Actions](https://support.google.com/gemini/answer/17094710)

</details>

---

## Privacy & Safety Boundaries

- Student data lives in a **private workspace outside the repository**; this public repo contains only sanitized examples.
- University passwords, 2FA sessions, tokenized `.ics` URLs, and browser profiles remain strictly inside your local authorized profile or credential store.
- Course registration, exam enrollment, official graded submissions, and outgoing emails **always require direct student action or explicit approval**.

## Testing & License

```sh
python -m unittest discover -s tests -v
```

GitHub Actions tests **Linux / macOS / Windows × Python 3.10–3.14 & Node 20 / 22 / 24** on every push and PR. Licensed under [MIT](LICENSE); see [CHANGELOG](CHANGELOG.md) for release history. *TUM and LMU are mentioned only to indicate initial scope; this is an independent community-maintained project.*
