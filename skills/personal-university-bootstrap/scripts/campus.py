"""Initialize and exercise a private personal-university workspace."""

import argparse
import hashlib
import json
import re
import shutil
import sqlite3
import unicodedata
from contextlib import closing
from datetime import datetime, timedelta, timezone
from html import escape, unescape
from pathlib import Path
from tempfile import NamedTemporaryFile, TemporaryDirectory
from urllib.parse import unquote_plus, urlsplit


ROLES = {
    "tutor": "教学、评分与停点",
    "registrar": "课务、邮箱与通知",
    "coordinator": "巡检、版本与送达",
    "reviewer": "独立审查",
    "handoff": "档案接续",
}
LEGACY_ROLE_NAMES = {"tutor": "friday", "registrar": "jarvis"}
JOBS = {
    "portal-check": ("coordinator", "每日晨间，汇总课务事实"),
    "mail-brief": ("registrar", "每日晨间，供总指挥合并"),
    "weekly-review": ("reviewer", "每周，或每日同一任务含周趋势"),
    "weekly-plan": ("registrar", "每周"),
    "daily-plan": ("registrar", "每日，复用当日导航"),
    "portal-evening": ("coordinator", "课后晚间"),
    "handoff-check": ("handoff", "每周，只读检查"),
}
CORE_JOBS = ("portal-check", "mail-brief", "weekly-review")
GLOBAL_SCOPE = "__global__"
DEADLINE_STATUSES = {"unknown", "pending", "in-progress", "done"}
DEADLINE_FIELDS = ("id", "course", "type", "title", "opens_at", "due_at", "url", "source", "student_status")
SECRET_ASSIGNMENT = re.compile(
    r"(?i)(?:^|[^\w-])(?:auth[_-]?token|wstoken|sesskey)\s*="
)
URL_SECRET_ASSIGNMENT = re.compile(
    r"(?i)(?:^|[^\w-])(?:access[_-]?token|refresh[_-]?token|id[_-]?token|"
    r"token|api[_-]?key|password|signature|sig|x-amz-signature|x-goog-signature)\s*="
)
URL_QUERY = re.compile(r"(?i)\b(?:https?|webcals?)://[^\s<>\"'?#]+\?([^#\s<>\"']*)")
PRIVATE_URL = re.compile(
    r"(?i)(?:\b(?:https?|webcals?)://[^/?#@\s]+@|\b[\w.%+-]+:[^:/@\\\s<>\"'()]+@|"
    r"\bprivate-[^/\s?#]+/basic\.ics\b|\bcalendar\.google\.com/[^\s?#]*?/private-[^/\s]+/)"
)
SCHEMA_VERSION = 4
PACE_MODES = {"normal", "catchup"}
POINTER_LIST_FIELDS = ("not_yet_verified", "deferred_gaps")
SCHEMA = """
CREATE TABLE IF NOT EXISTS profile (key TEXT PRIMARY KEY, value TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS courses (name TEXT PRIMARY KEY);
CREATE TABLE IF NOT EXISTS bindings (kind TEXT, name TEXT, payload TEXT NOT NULL,
    PRIMARY KEY (kind, name));
CREATE TABLE IF NOT EXISTS sources (
    source TEXT, course TEXT, checked_at TEXT, status TEXT, last_success TEXT,
    PRIMARY KEY (source, course)
);
CREATE TABLE IF NOT EXISTS versions (
    source TEXT, course TEXT, item TEXT, version TEXT,
    PRIMARY KEY (source, course, item)
);
CREATE TABLE IF NOT EXISTS updates (
    id INTEGER PRIMARY KEY, payload TEXT NOT NULL, tutor_read_at TEXT
);
CREATE TABLE IF NOT EXISTS attempts (
    revision INTEGER PRIMARY KEY, id TEXT UNIQUE NOT NULL,
    course TEXT NOT NULL, payload TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS course_aliases (course TEXT PRIMARY KEY, slug TEXT UNIQUE NOT NULL);
CREATE TABLE IF NOT EXISTS deadlines (
    id TEXT PRIMARY KEY, course TEXT NOT NULL, type TEXT NOT NULL, title TEXT NOT NULL,
    opens_at TEXT, due_at TEXT, url TEXT, source TEXT NOT NULL, student_status TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS deadlines_due ON deadlines(due_at, id);
CREATE TABLE IF NOT EXISTS handoffs (
    revision INTEGER PRIMARY KEY, id TEXT UNIQUE NOT NULL, course TEXT NOT NULL,
    base_revision INTEGER NOT NULL, payload TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS handoffs_course ON handoffs(course, base_revision, revision);
"""


def timestamp():
    return utc_text(datetime.now(timezone.utc))


def utc_text(value):
    return value.astimezone(timezone.utc).isoformat(timespec="microseconds")


def parse_instant(value):
    if not isinstance(value, str):
        raise ValueError("A timestamp must be an ISO 8601 string with an explicit UTC offset.")
    parsed = datetime.fromisoformat(value[:-1] + "+00:00" if value.endswith("Z") else value)
    if parsed.tzinfo is None:
        raise ValueError("A timestamp must include an explicit UTC offset.")
    return parsed.astimezone(timezone.utc)


def nonempty(value, field):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field} must be a non-empty string.")
    return value


def has_secret(value, *, url_field=False):
    # Ambiguous assignments such as sig or token are sensitive only in a URL context.
    while True:
        if SECRET_ASSIGNMENT.search(value) or PRIVATE_URL.search(value):
            return True
        if url_field and URL_SECRET_ASSIGNMENT.search(value):
            return True
        if any(URL_SECRET_ASSIGNMENT.search(match.group(1)) for match in URL_QUERY.finditer(value)):
            return True
        decoded = unescape(unquote_plus(value))
        if decoded == value:
            return False
        value = decoded


def reject_secrets(value, *, url_field=False):
    if isinstance(value, str):
        if has_secret(value, url_field=url_field):
            raise ValueError("Credential-like data in input. Replace private subscription URLs with a source ID.")
    elif isinstance(value, dict):
        for key, item in value.items():
            reject_secrets(f"{key}=")
            name = key.casefold()
            reject_secrets(item, url_field=url_field or name == "url" or name.endswith("_url"))
    elif isinstance(value, list):
        for item in value:
            reject_secrets(item, url_field=url_field)


def safe_url(value):
    if value is None:
        return None
    if has_secret(nonempty(value, "url"), url_field=True):
        raise ValueError("Credential-like URL. Use a clean original link.")
    parsed = urlsplit(value)
    if (
        parsed.scheme not in {"http", "https"} or not parsed.hostname
        or parsed.username is not None or parsed.password is not None
        or any(character.isspace() or ord(character) < 32 for character in value)
    ):
        raise ValueError("Use an absolute HTTP(S) source URL without credentials.")
    return value


def encode(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True)


def open_workspace(root, *, create=False):
    if (root / "mastery_state.json").exists():
        raise ValueError("Standalone mastery_state.json found. Use a separate SQLite workspace.")
    path = root / "campus.sqlite3"
    if create:
        root.mkdir(parents=True, exist_ok=True)
    elif not path.is_file():
        raise ValueError("Initialize this workspace first.")
    db = sqlite3.connect(path)
    db.row_factory = sqlite3.Row
    try:
        migrate(db)
    except BaseException:
        db.close()
        raise
    return db


def migrate(db):
    version = db.execute("PRAGMA user_version").fetchone()[0]
    if version > SCHEMA_VERSION:
        raise ValueError("Workspace was created by a newer CLI version.")
    if version == SCHEMA_VERSION:
        return
    with db:
        db.execute("BEGIN IMMEDIATE")
        version = db.execute("PRAGMA user_version").fetchone()[0]
        if version > SCHEMA_VERSION:
            raise ValueError("Workspace was created by a newer CLI version.")
        if version < 2:
            for statement in SCHEMA.split(";"):
                if statement.strip():
                    db.execute(statement)
            for row in db.execute("SELECT name FROM courses"):
                course = row["name"]
                db.execute(
                    "INSERT INTO course_aliases VALUES (?, ?) ON CONFLICT(course) DO NOTHING",
                    (course, course_slug(course)),
                )
        if version < 3:
            db.execute("ALTER TABLE versions ADD COLUMN title TEXT")
            db.execute("ALTER TABLE versions ADD COLUMN registered_at TEXT")
            restore_material_titles(db)
        if version < 4:
            migrate_role_names(db)
            db.execute(f"PRAGMA user_version = {SCHEMA_VERSION}")


def migrate_role_names(db):
    columns = {row["name"] for row in db.execute("PRAGMA table_info(updates)")}
    if "friday_read_at" in columns:
        if "tutor_read_at" in columns:
            db.execute("UPDATE updates SET tutor_read_at = friday_read_at "
                       "WHERE tutor_read_at IS NULL AND friday_read_at IS NOT NULL")
        else:
            db.execute("ALTER TABLE updates RENAME COLUMN friday_read_at TO tutor_read_at")

    for name, old_name in LEGACY_ROLE_NAMES.items():
        old = db.execute(
            """SELECT payload FROM bindings WHERE kind = 'role' AND name = ?
               AND NOT EXISTS (SELECT 1 FROM bindings WHERE kind = 'role' AND name = ?)""",
            (old_name, name),
        ).fetchone()
        if old is not None:
            payload = {**json.loads(old["payload"]), "name": name}
            db.execute(
                "UPDATE bindings SET name = ?, payload = ? WHERE kind = 'role' AND name = ?",
                (name, encode(payload), old_name),
            )


def restore_material_titles(db):
    # Old archives only retained titles for items that produced an update.
    for row in db.execute("SELECT payload FROM updates ORDER BY id DESC"):
        item = json.loads(row["payload"])
        values = {key: item.get(key) for key in ("title", "source", "course", "resource_id", "version")}
        checked_at = item.get("checked_at")
        if not isinstance(values["title"], str) or checked_at is None:
            continue
        db.execute(
            """UPDATE versions SET title = :title, registered_at = :checked_at
               WHERE source = :source AND course = :course AND item = :resource_id
                 AND version = :version AND title IS NULL""",
            {**values, "checked_at": utc_text(parse_instant(checked_at))},
        )


def course_slug(course):
    normalized = unicodedata.normalize("NFKD", course.casefold()).encode("ascii", "ignore").decode("ascii")
    stem = re.sub(r"[^a-z0-9]+", "-", normalized).strip("-")[:52].rstrip("-") or "course"
    digest = hashlib.sha256(course.encode("utf-8")).hexdigest()[:12]
    return f"{stem}-{digest}"


STORAGE_MODES = ("mastery-only", "full-private")


def learning_mode(db):
    row = db.execute("SELECT value FROM profile WHERE key='storage_mode'").fetchone()
    return row[0] if row and row[0] in STORAGE_MODES else "mastery-only"


def initialize(root, school, term, courses, *, refresh_templates=False, storage_mode=None):
    if storage_mode is not None and storage_mode not in STORAGE_MODES:
        raise ValueError("Invalid storage mode.")
    profile = {"school": school, "term": term, "timezone": "Europe/Berlin"}
    courses = [nonempty(course, "course") for course in courses]
    reject_secrets([profile, courses])
    if GLOBAL_SCOPE in courses:
        raise ValueError(f"{GLOBAL_SCOPE} is reserved for campus-wide records.")
    with closing(open_workspace(root, create=True)) as db:
        with db:
            db.execute("BEGIN IMMEDIATE")
            existing = dict(db.execute("SELECT key, value FROM profile"))
            existing.pop("storage_mode", None)
            if existing and existing != profile:
                raise ValueError("Workspace belongs to a different school or term.")
            db.execute("INSERT OR REPLACE INTO profile(key,value) VALUES ('storage_mode', ?)",
                       (storage_mode or learning_mode(db),))
            db.executemany("INSERT OR IGNORE INTO profile VALUES (?, ?)", profile.items())
            db.executemany("INSERT OR IGNORE INTO courses VALUES (?)", [(c,) for c in courses])
            db.executemany(
                "INSERT INTO course_aliases VALUES (?, ?) ON CONFLICT(course) DO NOTHING",
                [(course, course_slug(course)) for course in courses],
            )
    write_starters(root, refresh_templates)
    result = status(root)
    for slug in result["course_aliases"].values():
        (root / "courses" / slug).mkdir(parents=True, exist_ok=True)
    return result


def write_once(path, contents):
    try:
        with path.open("x", encoding="utf-8", newline="\n") as output:
            output.write(contents)
    except FileExistsError:
        pass


def write_starters(root, refresh_templates=False):
    references = Path(__file__).resolve().parents[1] / "references"
    role_sections = (references / "roles.md").read_text(encoding="utf-8-sig").split("\n## ")[1:]
    state_rules = (references / "state.md").read_text(encoding="utf-8-sig")
    roles, jobs = root / "roles", root / "jobs"
    roles.mkdir(exist_ok=True)
    jobs.mkdir(exist_ok=True)
    write = write_text_atomic if refresh_templates else write_once
    sections = dict(zip(ROLES, role_sections, strict=True))
    tutor_rules = (references / "interactive-tutor.md").read_text(encoding="utf-8-sig")
    # Keep the short role guide usable alone, but embed the full protocol only once.
    intro = tutor_rules.split("### 教学呈现与交互", 1)[1].split("### 讲解与出题", 1)[0]
    sections["tutor"] = sections["tutor"].replace("### 教学呈现与交互" + intro, "") + "\n\n#" + tutor_rules
    for name, section in sections.items():
        local = roles / f"{name}.md" if refresh_templates else role_template(root, name)
        write(local, f"# {section.strip()}\n\n{state_rules}")
    task_rules = (references / "scheduled-tasks.md").read_text(encoding="utf-8-sig")
    task_sections = dict(section.split("\n", 1) for section in task_rules.split("\n## ")[1:])
    common_rules = task_sections.pop("通用规则").strip()
    if set(task_sections) != set(JOBS):
        raise ValueError("Scheduled task templates do not match the job catalog.")
    for name, (role, schedule) in JOBS.items():
        write(
            jobs / f"{name}.md",
            f"# {name}\n\n执行角色：{role}\n\n建议频率：{schedule}\n\n"
            "安装时附上该学生实际可读的角色规则、唯一主档案、周路线、来源和通知入口。"
            "每轮重读需要的局部。\n\n"
            f"## 通用规则\n\n{common_rules}\n\n## 本任务规则\n\n{task_sections[name].strip()}\n",
        )


def require_course(db, course, *, allow_global=False):
    if course == GLOBAL_SCOPE:
        if allow_global:
            return course
        raise ValueError("Campus-wide scope is unavailable for course-specific learning records.")
    row = db.execute("SELECT name FROM courses WHERE name = ?", (course,)).fetchone()
    if row:
        return row["name"]
    row = db.execute("SELECT course FROM course_aliases WHERE slug = ?", (course,)).fetchone()
    if row:
        return row["course"]
    raise ValueError("Unknown course or alias. Check status for the registered course names.")


def scan(root, snapshot):
    reject_secrets(snapshot)
    source, course = snapshot["source"], snapshot["course"]
    checked_at = utc_text(parse_instant(snapshot["checked_at"]))
    result = snapshot["status"]
    if result not in {"ok", "unavailable"}:
        raise ValueError("Snapshot status must be ok or unavailable.")
    with closing(open_workspace(root)) as db, db:
        db.execute("BEGIN IMMEDIATE")
        course = require_course(db, course, allow_global=True)
        previous = db.execute(
            "SELECT checked_at, last_success FROM sources WHERE source = ? AND course = ?",
            (source, course),
        ).fetchone()
        if previous and parse_instant(previous["checked_at"]) >= parse_instant(checked_at):
            return {"status": "ignored-old-or-repeated", "updates": []}
        last_success = previous["last_success"] if previous else None
        updates = []
        if result == "ok":
            last_success = checked_at
            seen = set()
            for item in snapshot["items"]:
                url = safe_url(item["url"])
                if item["id"] in seen:
                    raise ValueError(f"Duplicate resource in snapshot: {item['id']}")
                seen.add(item["id"])
                key = (source, course, item["id"])
                old = db.execute(
                    "SELECT version, title FROM versions WHERE source = ? AND course = ? AND item = ?", key
                ).fetchone()
                version = item["version"]
                title = nonempty(item["title"], "title")
                same_version = old is not None and old["version"] == version
                if same_version and old["title"] == title:
                    continue
                db.execute(
                    "INSERT OR REPLACE INTO versions(source, course, item, version, title, registered_at) "
                    "VALUES (?, ?, ?, ?, ?, ?)", (*key, version, title, checked_at),
                )
                if not same_version and previous and previous["last_success"]:
                    evidence = {
                        "source": source, "course": course, "checked_at": checked_at,
                        "title": title, "url": url, "resource_id": item["id"],
                        "previous_version": old["version"] if old else None, "version": version,
                    }
                    cursor = db.execute("INSERT INTO updates(payload) VALUES (?)", (encode(evidence),))
                    updates.append({"id": cursor.lastrowid, **evidence})
        db.execute(
            "INSERT OR REPLACE INTO sources VALUES (?, ?, ?, ?, ?)",
            (source, course, checked_at, result, last_success),
        )
    return {"status": result, "updates": updates}


def acknowledge(root, event_id):
    with closing(open_workspace(root)) as db, db:
        cursor = db.execute(
            "UPDATE updates SET tutor_read_at = COALESCE(tutor_read_at, ?) WHERE id = ?",
            (timestamp(), event_id),
        )
        if not cursor.rowcount:
            raise ValueError(f"Unknown update: {event_id}")


def status(root):
    with closing(open_workspace(root)) as db:
        bindings = {
            (row["kind"], row["name"]): json.loads(row["payload"])
            for row in db.execute("SELECT * FROM bindings")
        }
        return {
            "profile": {**dict(db.execute("SELECT key, value FROM profile")), "storage_mode": learning_mode(db)},
            "courses": [row["name"] for row in db.execute("SELECT name FROM courses ORDER BY name")],
            "course_aliases": dict(db.execute("SELECT course, slug FROM course_aliases ORDER BY course")),
            "roles": {
                name: {"purpose": purpose, **bindings.get(("role", name), role_status(root, name))}
                for name, purpose in ROLES.items()
            },
            "jobs": {
                name: {"suggested_schedule": schedule,
                       "template": str((root / "jobs" / f"{name}.md").resolve()),
                       **bindings.get(("job", name), {"status": "planned"}), "role": role,
                       "optional": name not in CORE_JOBS}
                for name, (role, schedule) in JOBS.items()
            },
            "sources": [dict(row) for row in db.execute("SELECT * FROM sources ORDER BY source, course")],
            "updates": [
                {**json.loads(row["payload"]), "id": row["id"], "tutor_read_at": row["tutor_read_at"]}
                for row in db.execute("SELECT * FROM updates ORDER BY id")
            ],
        }


def role_template(root, name):
    path = root / "roles" / f"{name}.md"
    if not path.is_file() and name in LEGACY_ROLE_NAMES:
        legacy = path.with_name(f"{LEGACY_ROLE_NAMES[name]}.md")
        if legacy.is_file():
            return legacy
    return path


def role_status(root, name):
    path = role_template(root, name)
    if path.is_file():
        return {"status": "configured", "mode": "local-template", "entry": str(path.resolve())}
    return {"status": "planned"}


def snapshot_files(path):
    # Never open the live database with SQLite. Even mode=ro can touch WAL shared memory.
    journal = path.with_name(path.name + "-journal")
    if journal.exists() and journal.stat().st_size:
        with journal.open("rb") as stream:
            if any(stream.read(28)):
                raise ValueError("Rollback journal in use.")
    wal = path.with_name(path.name + "-wal")
    files = [path, wal] if wal.exists() else [path]
    stamps = {}
    for file in files:
        info = file.stat()
        stamps[file] = (info.st_ino, info.st_size, info.st_mtime_ns)
    return stamps


def matching_bytes(original, copy):
    with original.open("rb") as left, copy.open("rb") as right:
        while True:
            chunk = left.read(1024 * 1024)
            if chunk != right.read(1024 * 1024):
                return False
            if not chunk:
                return True


def doctor(root, max_stale_hours=48, *, now=None):
    if type(max_stale_hours) is not int or max_stale_hours < 0:
        raise ValueError("max-stale-hours must be a nonnegative integer.")
    now = now or datetime.now(timezone.utc)
    report = {
        "schema_version": None, "profile": None, "courses_count": None,
        "roles": {"statuses": dict.fromkeys(ROLES), "unverified_roles": list(ROLES)},
        "sources": {"total": None, "ok": None, "unavailable_sources": [], "stale_sources": []},
        "jobs": {"statuses": dict.fromkeys(JOBS), "unverified_jobs": list(JOBS)},
        "updates": {"total": None, "unread_count": None},
        "deadlines": {"active_count": None, "urgent_72h_count": None, "unknown_status_count": None},
        "ready_for_interactive_use": False, "ready_for_autonomous_loop": False, "blockers": [],
    }
    path = root / "campus.sqlite3"
    try:
        if (root / "mastery_state.json").exists():
            report["blockers"].append({"code": "storage_conflict", "action": "Separate standalone JSON from SQLite."})
            return report
        if not path.is_file():
            report["blockers"].append({"code": "missing_workspace", "action": "Initialize the student workspace with init."})
            return report
        # A private copy lets SQLite build its own WAL index. Detect concurrent changes
        # across the copy and comparison passes, and discard unstable snapshots.
        with TemporaryDirectory() as scratch:
            before = snapshot_files(path)
            local = Path(scratch).resolve() / path.name
            for source in before:
                shutil.copyfile(source, local.with_name(source.name))
            if (before != snapshot_files(path)
                    or not all(matching_bytes(p, local.with_name(p.name)) for p in before)
                    or before != snapshot_files(path)):
                raise ValueError("Snapshot changed.")
            with closing(sqlite3.connect(local.as_uri() + "?mode=ro", uri=True)) as db:
                db.row_factory = sqlite3.Row
                db.execute("PRAGMA query_only = ON")
                db.execute("BEGIN")
                version = db.execute("PRAGMA user_version").fetchone()[0]
                report["schema_version"] = version
                if version != SCHEMA_VERSION:
                    action = ("Back up this workspace and run status explicitly to migrate it."
                              if version < SCHEMA_VERSION else "Use a CLI supporting this newer schema.")
                    report["blockers"].append({"code": "unsupported_schema", "action": action})
                    return report
                return inspect_readiness(db, root, version, now, max_stale_hours)
    except (OSError, sqlite3.Error, ValueError, KeyError, TypeError, OverflowError):
        report["blockers"].append({"code": "unreadable_snapshot",
                                   "action": "Retry after writers finish. If it persists, check archive integrity and access."})
        return report


def report_label(value, *, timezone_label=False):
    # Project identifiers only. Legacy archives can contain raw URLs, paths or account identifiers.
    if not isinstance(value, str) or not 0 < len(value) <= 100 or has_secret(value):
        return "[redacted]"
    if re.search(r"(?i)^[a-z]:(?! )|\b[a-z]: */|\b(?:bearer|basic)\s+\S+", value):
        return "[redacted]"
    if timezone_label:
        candidate, pattern = value, r"[\w+-]+(?:/[\w+-]+)*"
    else:
        # Permit a term such as 2026/27 without allowing arbitrary unspaced path separators.
        candidate = re.sub(r"(?<!\w)([0-9]{4})/([0-9]{2}(?:[0-9]{2})?)(?!\w)", r"\1-\2", value)
        pattern = r"[\w()+\[\]-][\w .()+\[\],:&-]*(?: / [\w .()+\[\],:&-]+)*"
    return value if re.fullmatch(pattern, candidate) else "[redacted]"


def inspect_readiness(db, root, version, now, max_stale_hours):
    profile = {key: report_label(value, timezone_label=key == "timezone") for key, value in db.execute("SELECT key, value FROM profile")
               if key in {"school", "term", "timezone"}}
    profile["storage_mode"] = learning_mode(db)
    courses = db.execute("SELECT COUNT(*) FROM courses").fetchone()[0]
    roles = {name: role_status(root, name)["status"] for name in ROLES}
    jobs = dict.fromkeys(JOBS, "planned")
    for kind, name, payload in db.execute("SELECT kind, name, payload FROM bindings"):
        states = {"role": roles, "job": jobs}.get(kind, {})
        if name in states:
            state = json.loads(payload)["status"]
            allowed = {"blocked", "verified", "configured" if kind == "role" else "registered-unverified"}
            states[name] = state if state in allowed else "unknown"
    unverified_roles = [name for name, state in roles.items() if state != "verified"]
    unverified_jobs = [name for name, state in jobs.items() if state != "verified"]
    total = ok = 0
    unavailable, stale = [], []
    for source, course, status_value, last in db.execute(
        "SELECT source, course, status, last_success FROM sources ORDER BY source, course"
    ):
        total += 1
        label = {"source": report_label(source), "course": report_label(course)}
        if status_value == "ok" and last:
            ok += 1
        else:
            unavailable.append(label)
        if not last or (now - parse_instant(last)).total_seconds() > max_stale_hours * 3600:
            stale.append(label)
    updates, unread = db.execute("SELECT COUNT(*), COUNT(*) - COUNT(tutor_read_at) FROM updates").fetchone()
    active = urgent = unknown = 0
    for due_at, student_status in db.execute("SELECT due_at, student_status FROM deadlines"):
        group = deadline_group({"due_at": due_at, "student_status": student_status}, now)
        active += group != "archived"
        urgent += group == "<=72h"
        unknown += student_status == "unknown"
    blockers = []
    if not courses:
        blockers.append({"code": "no_courses", "action": "Register at least one course with init."})
    for role in unverified_roles:
        blockers.append({"code": "unverified_role", "role": role, "action": "Read back the role entry and bind its evidence."})
    if not ok:
        blockers.append({"code": "no_ok_sources", "action": "Read a selected source and scan its actual baseline."})
    for item in unavailable:
        blockers.append({"code": "source_unavailable", **item, "action": "Restore authorized access and scan again."})
    if len(unverified_jobs) == len(jobs):
        blockers.append({"code": "no_verified_jobs", "action": "Run an authorized job and bind its first delivery receipt."})
    return {
        "profile": profile, "courses_count": courses, "schema_version": version,
        "roles": {"statuses": roles, "unverified_roles": unverified_roles},
        "sources": {"total": total, "ok": ok, "unavailable_sources": unavailable, "stale_sources": stale},
        "jobs": {"statuses": jobs, "unverified_jobs": unverified_jobs},
        "updates": {"total": updates, "unread_count": unread},
        "deadlines": {"active_count": active, "urgent_72h_count": urgent, "unknown_status_count": unknown},
        "ready_for_interactive_use": bool(courses and ok and roles["tutor"] in {"configured", "verified"}),
        "ready_for_autonomous_loop": not blockers, "blockers": blockers,
    }


def bind(root, receipt):
    reject_secrets(receipt)
    kind, name, state = receipt["kind"], receipt["name"], receipt["status"]
    required = {
        "role": {"configured": ("entry", "mode"), "verified": ("entry", "mode", "evidence")},
        "job": {
            "registered-unverified": ("external_id", "schedule", "timezone"),
            "verified": ("external_id", "schedule", "timezone", "evidence"),
        },
    }
    names = {"role": ROLES, "job": JOBS}
    if kind not in names or name not in names[kind] or state not in {"blocked", *required[kind]}:
        raise ValueError("Unknown binding kind, name, or status.")
    fields = ("reason",) if state == "blocked" else required[kind][state]
    if any(not receipt.get(field) for field in fields):
        raise ValueError(f"Missing receipt data: {', '.join(fields)}")
    with closing(open_workspace(root)) as db, db:
        db.execute("BEGIN IMMEDIATE")
        row = db.execute("SELECT payload FROM bindings WHERE kind = ? AND name = ?", (kind, name)).fetchone()
        existing = json.loads(row["payload"]) if row else {}
        merged = {**existing, **receipt}
        db.execute("INSERT OR REPLACE INTO bindings VALUES (?, ?, ?)", (kind, name, encode(merged)))
    return merged


def record(root, attempt):
    reject_secrets(attempt)
    if attempt["answer"] is None and attempt["parts"]:
        raise ValueError("An unsubmitted attempt cannot receive grades.")
    for part in attempt["parts"]:
        if not 0 <= part["score"] <= part["max"]:
            raise ValueError("A score must be within its rubric bounds.")
    with closing(open_workspace(root)) as db, db:
        db.execute("BEGIN IMMEDIATE")
        if learning_mode(db) != "full-private":
            raise ValueError("mastery-only: use import-handoff. record requires explicit full-private consent.")
        course = require_course(db, attempt["course"])
        attempt = {**attempt, "course": course}
        payload = encode(attempt)
        existing = db.execute(
            "SELECT revision, payload FROM attempts WHERE id = ?", (attempt["id"],)
        ).fetchone()
        if existing:
            if existing["payload"] != payload:
                raise ValueError("An attempt ID already has different original evidence.")
            return {"revision": existing["revision"], "attempt_id": attempt["id"]}
        cursor = db.execute(
            "INSERT INTO attempts(id, course, payload) VALUES (?, ?, ?)",
            (attempt["id"], attempt["course"], payload),
        )
        return {"revision": cursor.lastrowid, "attempt_id": attempt["id"]}


def resume(root, course):
    with closing(open_workspace(root)) as db, db:
        db.execute("BEGIN")
        return resume_course(db, require_course(db, course))


def resume_course(db, course):
    row = latest_attempt(db, course)
    revision = row["revision"] if row else 0
    handoff = latest_handoff(db, course, revision)
    # Pre-0.4 workspaces retain private read access until a mode is set.
    legacy = db.execute("SELECT 1 FROM profile WHERE key='storage_mode'").fetchone() is None
    private = legacy or learning_mode(db) == "full-private"
    return {
        "course": course, "revision": revision, "attempt": json.loads(row["payload"]) if row and private else None,
        "handoff_revision": handoff["revision"] if handoff else 0,
        "handoff": json.loads(handoff["payload"]) if handoff else None,
    }


def latest_attempt(db, course):
    return db.execute(
        "SELECT revision, payload FROM attempts WHERE course = ? ORDER BY revision DESC LIMIT 1", (course,),
    ).fetchone()


def latest_handoff(db, course, base_revision):
    return db.execute(
        "SELECT revision, payload FROM handoffs WHERE course = ? AND base_revision = ? ORDER BY revision DESC LIMIT 1",
        (course, base_revision),
    ).fetchone()


def parse_handoff(contents):
    if contents.lstrip().startswith("{"):
        return json.loads(contents)
    markers = list(re.finditer(r"(?m)^[ \t]*\[(/?)HANDOFF\][ \t]*$", contents))
    if [marker.group(1) for marker in markers] != ["", "/"]:
        raise ValueError("Supply one [HANDOFF]…[/HANDOFF] block or a JSON object.")
    payload = contents[markers[0].end():markers[1].start()].strip()
    fenced = re.fullmatch(r"```(?:json)?[ \t]*\n(.*?)\n```", payload, re.DOTALL)
    return json.loads(fenced.group(1) if fenced else payload)


MINIMAL_FIELDS = {"id", "course", "base_revision", "base_handoff_revision", "next_question",
                   "source", "learning_state", "pace_mode", "lecture_checkpoint", "exposure",
                   *POINTER_LIST_FIELDS}


def learning_strings(value):
    if isinstance(value, str):
        yield value
    elif isinstance(value, (dict, list)):
        for item in (value.values() if isinstance(value, dict) else value):
            yield from learning_strings(item)


def validate_learning_state(state):
    fields = {"module", "mastery", "errors", "review", "follow_up"}
    if not isinstance(state, dict) or set(state) != fields:
        raise ValueError("learning_state requires only module, mastery, errors, review, follow_up.")
    nonempty(state["module"], "module")
    if state["mastery"] not in ("unverified", "partial", "verified"):
        raise ValueError("Invalid mastery.")
    if state["follow_up"] not in ("pending", "advance", "variant", "reteach", "prerequisite"):
        raise ValueError("Invalid follow_up.")
    if state["follow_up"] == "advance" and state["mastery"] != "verified":
        raise ValueError("Advancing requires verified mastery.")
    errors = ("concept", "formula", "calculation", "unit", "expression")
    if not isinstance(state["errors"], list) or any(e not in errors for e in state["errors"]):
        raise ValueError("Invalid errors.")
    if not isinstance(state["review"], list):
        raise ValueError("review must be a list.")
    for item in state["review"]:
        nonempty(item, "review item")


def import_handoff(root, handoff):
    if not isinstance(handoff, dict):
        raise ValueError("A handoff must be a JSON object.")
    reject_secrets(handoff)
    if "learning_state" in handoff:
        validate_learning_state(handoff["learning_state"])
    identifier = nonempty(handoff["id"], "id")
    nonempty(handoff["next_question"], "next_question")
    nonempty(handoff["source"], "source")
    pace = handoff.get("pace_mode")
    if pace is not None and (not isinstance(pace, str) or pace not in PACE_MODES):
        raise ValueError("pace_mode must be normal or catchup.")
    checkpoint = handoff.get("lecture_checkpoint")
    if checkpoint is not None:
        nonempty(checkpoint, "lecture_checkpoint")
    for field in POINTER_LIST_FIELDS:
        if field in handoff:
            values = handoff[field]
            if not isinstance(values, list) or not all(isinstance(item, str) for item in values):
                raise ValueError(f"{field} must be a list of strings.")
    base_revision = handoff["base_revision"]
    base_handoff_revision = handoff["base_handoff_revision"]
    for revision in (base_revision, base_handoff_revision):
        if type(revision) is not int or revision < 0:
            raise ValueError("Handoff base revisions must be nonnegative integers from resume.")
    if {"answer", "parts", "score", "attempt"}.intersection(handoff):
        raise ValueError("Use record for original answers and grades. A handoff can reference their IDs.")
    with closing(open_workspace(root)) as db, db:
        db.execute("BEGIN IMMEDIATE")
        if "learning_state" in handoff or learning_mode(db) == "mastery-only":
            if set(handoff) - MINIMAL_FIELDS:
                raise ValueError("Unexpected field in mastery-only handoff.")
            if "exposure" in handoff:
                nonempty(handoff["exposure"], "exposure")
            nonempty(handoff["course"], "course")
            if re.search(r"(?i)(?:^|[\s,，;；])(?:score|answer|得分|原答|分数)\s*[:：=]",
                         " ".join(learning_strings(handoff))):
                raise ValueError("Remove answer or score annotations from mastery metadata.")
        course = require_course(db, handoff["course"])
        payload = encode({**handoff, "course": course})
        existing = db.execute("SELECT revision, payload FROM handoffs WHERE id = ?", (identifier,)).fetchone()
        if existing:
            if existing["payload"] != payload:
                raise ValueError("A handoff ID already has different contents.")
            return {"id": identifier, "handoff_revision": existing["revision"], "status": "unchanged"}
        attempt = latest_attempt(db, course)
        if base_revision != (attempt["revision"] if attempt else 0):
            raise ValueError("Newer study evidence exists. Run resume and reconcile the handoff.")
        current = latest_handoff(db, course, base_revision)
        if base_handoff_revision != (current["revision"] if current else 0):
            raise ValueError("Newer handoff exists. Run resume and reconcile the handoff.")
        cursor = db.execute(
            "INSERT INTO handoffs(id, course, base_revision, payload) VALUES (?, ?, ?, ?)",
            (identifier, course, base_revision, payload),
        )
        return {"id": identifier, "handoff_revision": cursor.lastrowid, "status": "imported"}


def upsert_deadlines(root, payload):
    items = payload if isinstance(payload, list) else [payload]
    reject_secrets(items)
    with closing(open_workspace(root)) as db, db:
        db.execute("BEGIN IMMEDIATE")
        ids = set()
        for item in items:
            if not isinstance(item, dict):
                raise ValueError("A deadline must be a JSON object.")
            identifier = nonempty(item["id"], "id")
            if identifier in ids:
                raise ValueError("Duplicate deadline ID in the same input.")
            ids.add(identifier)
            values = {key: nonempty(item[key], key) for key in ("id", "course", "type", "title", "source")}
            values["course"] = require_course(db, values["course"], allow_global=True)
            values["url"] = safe_url(item.get("url"))
            for field in ("opens_at", "due_at"):
                value = item.get(field)
                values[field] = utc_text(parse_instant(value)) if value is not None else None
            if values["opens_at"] and values["due_at"] and values["opens_at"] > values["due_at"]:
                raise ValueError("opens_at cannot be after due_at.")
            existing = db.execute("SELECT student_status FROM deadlines WHERE id = ?", (identifier,)).fetchone()
            student_status = item.get("student_status", existing["student_status"] if existing else "unknown")
            if student_status not in DEADLINE_STATUSES:
                raise ValueError("student_status must be unknown, pending, in-progress, or done.")
            values["student_status"] = student_status
            db.execute(
                """INSERT INTO deadlines VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                   ON CONFLICT(id) DO UPDATE SET course=excluded.course, type=excluded.type,
                   title=excluded.title, opens_at=excluded.opens_at, due_at=excluded.due_at,
                   url=excluded.url, source=excluded.source, student_status=excluded.student_status""",
                tuple(values[field] for field in DEADLINE_FIELDS),
            )
    return {"upserted": len(ids)}


def list_deadlines(root, active_only=False, course=None, *, now=None):
    now = now if now is not None else datetime.now(timezone.utc)
    with closing(open_workspace(root)) as db:
        if course is not None:
            course = require_course(db, course, allow_global=True)
        return deadline_rows(db, now, active_only, course)


def deadline_rows(db, now, active_only, course=None):
    rows = db.execute(
        """SELECT * FROM deadlines
           WHERE (? IS NULL OR course = ?)
             AND (NOT ? OR (student_status <> 'done' AND (due_at IS NULL OR due_at >= ?)))
           ORDER BY due_at IS NULL, due_at, id""", (course, course, active_only, utc_text(now)),
    )
    return [dict(row) for row in rows]


def mark_deadline_done(root, identifier):
    reject_secrets(identifier)
    with closing(open_workspace(root)) as db, db:
        cursor = db.execute("UPDATE deadlines SET student_status = 'done' WHERE id = ?", (identifier,))
        if not cursor.rowcount:
            raise ValueError("Unknown deadline ID.")
    return {"id": identifier, "student_status": "done"}


def deadline_group(item, now):
    due = parse_instant(item["due_at"]) if item["due_at"] else None
    if item["student_status"] == "done" or (due is not None and due < now):
        return "archived"
    if due is None:
        return "later"
    if due - now <= timedelta(hours=72):
        return "<=72h"
    if due - now <= timedelta(days=7):
        return "<=7d"
    return "later"


def shareable_text(value):
    if not isinstance(value, str):
        return None
    return "[已移除私有字段]" if has_secret(value) else value


def brief_text(value):
    value = shareable_text(value) if value is not None else "未核"
    return re.sub(r"([\\`*_{}\[\]|])", r"\\\1", escape(" ".join((value or "").split()), quote=False))


def brief_link(url):
    try:
        checked = safe_url(url)
    except ValueError:
        return ""
    if checked is None:
        return ""
    return f" · [原文](<{checked.replace('<', '%3C').replace('>', '%3E')}>)"


def parse_display_offset(value):
    match = re.fullmatch(r"([+-])([01]\d|2[0-3]):([0-5]\d)", value, re.ASCII)
    if not match:
        raise ValueError("display-offset must be ±HH:MM, for example +01:00 or -05:00.")
    sign, hours, minutes = match.groups()
    delta = timedelta(hours=int(hours), minutes=int(minutes))
    return timezone(-delta if sign == "-" else delta)


def display_timestamp(value, display_zone):
    if value is None:
        return "未核"
    if isinstance(value, str):
        value = parse_instant(value)
    return value.astimezone(display_zone).isoformat(timespec="seconds")


def shareable_list(value):
    if isinstance(value, str):
        value = [value]
    return [shareable_text(item) for item in value if isinstance(item, str)] if isinstance(value, list) else []


def continuation_pointer(db, course):
    progress = resume_course(db, course)
    current = progress["handoff"] or progress["attempt"] or {}
    titles = db.execute(
        """SELECT title FROM versions WHERE course = ? AND title IS NOT NULL
           GROUP BY title ORDER BY MAX(registered_at) DESC, title LIMIT 5""", (course,),
    )
    pointer = {
        "course": shareable_text(course),
        "revision": progress["revision"],
        "handoff_revision": progress["handoff_revision"],
        "next_question": shareable_text(current.get("next_question")),
        "not_yet_verified": shareable_list(current.get("not_yet_verified")),
        "recent_material_titles": [shareable_text(row["title"]) for row in titles],
    }
    pace = current.get("pace_mode")
    if isinstance(pace, str) and pace in PACE_MODES:
        pointer["pace_mode"] = pace
    checkpoint = shareable_text(current.get("lecture_checkpoint"))
    if checkpoint is not None:
        pointer["lecture_checkpoint"] = checkpoint
    if "deferred_gaps" in current:
        pointer["deferred_gaps"] = shareable_list(current["deferred_gaps"])
    return pointer


def export_brief(root, output, *, now=None, display_offset="+00:00"):
    now = now if now is not None else datetime.now(timezone.utc)
    if output.suffix.lower() != ".md":
        raise ValueError("Export to a .md file.")
    display_zone = parse_display_offset(display_offset)
    with closing(open_workspace(root)) as db, db:
        db.execute("BEGIN")
        profile = dict(db.execute("SELECT key, value FROM profile"))
        groups = {"<=72h": [], "<=7d": [], "later": [], "archived": []}
        for item in deadline_rows(db, now, False):
            groups[deadline_group(item, now)].append(item)
        sources = db.execute("SELECT * FROM sources ORDER BY source, course").fetchall()
        updates = db.execute("SELECT id, payload, tutor_read_at FROM updates ORDER BY id DESC LIMIT 20").fetchall()
        pointers = [continuation_pointer(db, row["name"]) for row in db.execute("SELECT name FROM courses ORDER BY name")]
    lines = [
        "# 个人大学 · 共享简报", "",
        f"{brief_text(profile.get('school'))} · {brief_text(profile.get('term'))}"
        f" · 生成时间 `{display_timestamp(now, display_zone)}`",
        "", f"显示偏移为 UTC{display_offset}。来源的公告时间和学生本人完成状态分别记录。", "",
    ]
    for group, items in groups.items():
        lines.extend([f"## `{group}`", ""])
        for item in items:
            lines.append(
                f"- **{brief_text(item['title'])}** · {brief_text(item['course'])} · {brief_text(item['type'])}"
                f" · 开放 {display_timestamp(item['opens_at'], display_zone)}"
                f" · 截止 {display_timestamp(item['due_at'], display_zone)}"
                f" · {brief_text(item['student_status'])} · 来源 {brief_text(item['source'])}"
                f"{brief_link(item['url'])}"
            )
        if not items:
            lines.append("无记录。")
        lines.append("")
    lines.extend(["## 来源检查", ""])
    for row in sources:
        checked = "检查成功" if row["status"] == "ok" else "本轮不可核"
        lines.append(
            f"- {brief_text(row['source'])} · {brief_text(row['course'])} · {checked}"
            f" · 本次 {display_timestamp(row['checked_at'], display_zone)}"
            f" · 最后成功 {display_timestamp(row['last_success'], display_zone)}"
        )
    if not sources:
        lines.append("暂无来源核验记录。")
    lines.extend(["", "## 最近资料或公告变化", ""])
    for row in updates:
        item = json.loads(row["payload"])
        read_at = row["tutor_read_at"]
        read_status = f"Tutor 已读 {display_timestamp(read_at, display_zone)}" if read_at else "Tutor 未读"
        lines.append(
            f"- `update.id={row['id']}` · {brief_text(item['title'])} · {brief_text(item['course'])}"
            f" · {display_timestamp(item['checked_at'], display_zone)} · {read_status}"
            f"{brief_link(item.get('url'))}"
        )
    if not updates:
        lines.append("暂无已记录的变化。")
    lines.extend(["", "## 学习接续指针", "",
                  "资料标题仅反映档案中已登记的范围。课堂停点需单独核对。", ""])
    for pointer in pointers:
        lines.extend([f"### {brief_text(pointer['course'])}", "", "```json",
                      json.dumps(pointer, ensure_ascii=False, indent=2), "```", ""])
    if not pointers:
        lines.append("暂无已登记课程。")
    write_text_atomic(output, "\n".join(lines) + "\n")
    return {"out": str(output.resolve()), "counts": {group: len(items) for group, items in groups.items()}}


def write_text_atomic(output, contents):
    output.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(mode="w", encoding="utf-8", newline="\n", dir=output.parent, delete=False) as handle:
        temporary = Path(handle.name)
        try:
            handle.write(contents)
            handle.close()
            temporary.replace(output)
        finally:
            handle.close()
            temporary.unlink(missing_ok=True)


def demo(root):
    if (root / "campus.sqlite3").exists():
        raise ValueError("Demo requires a fresh workspace so that it cannot alter real records.")
    course = "Sample circuits"
    initialize(root, "TUM", "fixture", [course], storage_mode="full-private")
    now = datetime.now(timezone.utc)
    scan(root, {
        "source": "fixture-calendar", "course": GLOBAL_SCOPE, "status": "ok",
        "checked_at": utc_text(now - timedelta(days=1)),
        "items": [{"id": "registration", "title": "Sample registration window", "url": None, "version": "v1"}],
    })
    snapshot = {"source": "fixture-moodle", "course": course, "status": "ok"}
    item = {"id": "sheet-1", "title": "Practice 1", "url": None}
    for days_ago, content in [(2, b"v1: current"), (1, b"v2: current and units")]:
        snapshot["checked_at"] = utc_text(now - timedelta(days=days_ago))
        snapshot["items"] = [{**item, "version": hashlib.sha256(content).hexdigest()}]
        result = scan(root, snapshot)
    repeated = scan(root, snapshot)
    event = result["updates"][0]
    if len(result["updates"]) != 1 or repeated["updates"]:
        raise RuntimeError("Update detection or deduplication failed.")
    if event != {k: v for k, v in status(root)["updates"][0].items() if k != "tutor_read_at"}:
        raise RuntimeError("The tutor could not read back the queued event.")
    acknowledge(root, event["id"])
    attempt = {
        "id": "fixture-first-attempt", "course": course,
        "question": "Find current for a 6 V drop across a 3 ohm resistor.",
        "answer": "I = 6 / 3 = 2 A",
        "parts": [{"label": "calculation and units", "score": 2, "max": 2}],
        "next_question": "Find the voltage drop of a 120 ohm resistor carrying 5 mA.",
    }
    first = record(root, attempt)
    if record(root, attempt) != first or resume(root, course)["attempt"] != attempt:
        raise RuntimeError("Evidence deduplication or handoff could not be verified.")
    handoff = {
        "id": "fixture-session-2", "course": course, "base_revision": first["revision"], "base_handoff_revision": 0,
        "source": "fixture-tutor", "next_question": "Use KCL to find the current in a new circuit.",
        "pace_mode": "catchup", "lecture_checkpoint": "Fixture lecture: KCL introduced.",
        "not_yet_verified": ["Independent KCL setup"], "deferred_gaps": ["Review unit conversions"],
    }
    import_handoff(root, parse_handoff(f"[HANDOFF]\n{encode(handoff)}\n[/HANDOFF]"))
    due = utc_text(now + timedelta(hours=48))
    upsert_deadlines(root, [
        {"id": "fixture-course-deadline", "course": course, "type": "assignment", "title": "Submit Practice 1",
         "source": "fixture-moodle", "due_at": due, "student_status": "pending"},
        {"id": "fixture-campus-deadline", "course": GLOBAL_SCOPE, "type": "registration", "title": "Sample registration",
         "source": "fixture-calendar", "due_at": due},
    ])
    mark_deadline_done(root, "fixture-campus-deadline")
    brief = export_brief(root, root / "shared-brief.md", now=now)
    progress = resume(root, course)
    if progress["handoff"] != handoff or brief["counts"]["<=72h"] != 1 or brief["counts"]["archived"] != 1:
        raise RuntimeError("The demo could not verify the shared brief or the imported handoff.")
    readiness = doctor(root)
    if (readiness["ready_for_interactive_use"] is not True or readiness["ready_for_autonomous_loop"] is not False
            or readiness["schema_version"] != SCHEMA_VERSION or readiness["sources"]["ok"] != 2
            or {item["code"] for item in readiness["blockers"]} != {"unverified_role", "no_verified_jobs"}):
        raise RuntimeError("The offline fixture must show source baselines and outstanding role and job checks.")
    return {"mode": "offline-fixture", "doctor": readiness, "workspace": status(root), "handoff": progress,
            "active_deadlines": list_deadlines(root, active_only=True, now=now), "brief": brief}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("init", "scan", "status", "doctor", "bind", "ack", "record", "resume", "demo", "export-brief", "import-handoff"):
        command = commands.add_parser(name)
        command.add_argument("workspace", type=Path)
        if name == "init":
            command.add_argument("--school", choices=("TUM", "LMU"), required=True)
            command.add_argument("--term", required=True)
            command.add_argument("--course", action="append", required=True)
            command.add_argument("--storage-mode", choices=STORAGE_MODES,
                                 help="New workspace defaults to mastery-only. full-private requires consent.")
            command.add_argument("--refresh-templates", action="store_true", help="Replace role and job Markdown templates.")
        if name == "doctor":
            command.add_argument("--max-stale-hours", type=int, default=48, metavar="HOURS")
        if name in {"scan", "bind", "record", "import-handoff"}:
            command.add_argument("input", type=Path)
        if name == "ack":
            command.add_argument("event_id", type=int)
        if name == "resume":
            command.add_argument("--course", required=True)
        if name == "export-brief":
            command.add_argument("--out", type=Path, required=True)
            command.add_argument("--display-offset", default="+00:00", metavar="±HH:MM",
                                 help="Fixed display offset, e.g. --display-offset=+01:00 (default UTC).")
    deadline_commands = commands.add_parser("deadline").add_subparsers(dest="deadline_command", required=True)
    for name in ("upsert", "list", "mark-done"):
        command = deadline_commands.add_parser(name)
        command.add_argument("workspace", type=Path)
        if name == "upsert":
            command.add_argument("input", type=Path)
        if name == "list":
            command.add_argument("--active-only", action="store_true")
            command.add_argument("--course")
        if name == "mark-done":
            command.add_argument("identifier")
    args = parser.parse_args()
    root = args.workspace
    try:
        match args.command:
            case "init":
                result = initialize(root, args.school, args.term, args.course, refresh_templates=args.refresh_templates, storage_mode=args.storage_mode)
            case "doctor":
                result = doctor(root, args.max_stale_hours)
            case "scan":
                result = scan(root, json.loads(args.input.read_text(encoding="utf-8-sig")))
            case "status":
                result = status(root)
            case "bind":
                result = bind(root, json.loads(args.input.read_text(encoding="utf-8-sig")))
            case "ack":
                acknowledge(root, args.event_id)
                result = {"acknowledged": args.event_id}
            case "record":
                result = record(root, json.loads(args.input.read_text(encoding="utf-8-sig")))
            case "resume":
                result = resume(root, args.course)
            case "demo":
                result = demo(root)
            case "export-brief":
                result = export_brief(root, args.out, display_offset=args.display_offset)
            case "import-handoff":
                result = import_handoff(root, parse_handoff(args.input.read_text(encoding="utf-8-sig")))
            case "deadline":
                match args.deadline_command:
                    case "upsert":
                        result = upsert_deadlines(root, json.loads(args.input.read_text(encoding="utf-8-sig")))
                    case "list":
                        result = list_deadlines(root, args.active_only, args.course)
                    case "mark-done":
                        result = mark_deadline_done(root, args.identifier)
    except (OSError, ValueError, KeyError, TypeError, sqlite3.Error) as error:
        parser.exit(1, f"{error}\n")
    print(json.dumps(result, ensure_ascii=True, indent=2))


if __name__ == "__main__":
    main()
