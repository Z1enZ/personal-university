import json
import re
import sqlite3
import subprocess
import sys
import unittest
from contextlib import closing
from datetime import datetime, timedelta, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch


REPO = Path(__file__).resolve().parents[1]
CLI = REPO / "skills" / "personal-university-bootstrap" / "scripts" / "campus.py"
sys.path.insert(0, str(CLI.parent))
import campus


COURSE = "Schaltungen / KÜ 中文"
NOW = datetime(2026, 11, 27, 12, tzinfo=timezone.utc)


class CampusTests(unittest.TestCase):
    def setUp(self):
        private = TemporaryDirectory()
        self.addCleanup(private.cleanup)
        self.root = Path(private.name) / "学生 workspace"
        self.profile = campus.initialize(self.root, "TUM", "2026-WiSe", [COURSE, "CON", "A / B", "A\\B"], storage_mode="full-private")

    def test_presentation_and_three_separation_rules_propagate_to_templates(self):
        tutor_md = (self.root / "roles" / "tutor.md").read_text(encoding="utf-8")
        handoff_md = (self.root / "roles" / "handoff.md").read_text(encoding="utf-8")
        handoff_job = (self.root / "jobs" / "handoff-check.md").read_text(encoding="utf-8")
        gem_example = (REPO / "examples" / "TUTOR_GEM_INSTRUCTIONS.example.md").read_text(encoding="utf-8")
        for text in (tutor_md, gem_example):
            self.assertIn("教学呈现与交互", text)
            self.assertIn("结构化作答卡", text)
            self.assertIn("Canvas", text)
        for text in (handoff_md, handoff_job):
            self.assertIn("diff = 0", text)
            self.assertIn("handoff_history.md", text)
        for name in campus.JOBS:
            job_text = (self.root / "jobs" / f"{name}.md").read_text(encoding="utf-8")
            self.assertIn("严禁硬编码", job_text)
            self.assertIn("diff = 0", job_text)

    def test_default_storage_is_mastery_only(self):
        root = self.root.parent / "fresh"
        self.cli("init", root, "--school", "TUM", "--term", "winter", "--course", COURSE)
        self.assertEqual(campus.doctor(root)["profile"]["storage_mode"], "mastery-only")
        with self.assertRaisesRegex(ValueError, "full-private"):
            campus.record(root, self.attempt())
        for fields in ({"notes": {"answer": "secret"}}, {"next_question": "score: 90"},
                       {"exposure": {"parts": []}}, {"course": {"answer": "text"}}):
            with self.assertRaises(ValueError):
                campus.import_handoff(root, self.handoff(**fields))
        campus.import_handoff(root, self.handoff())
        self.assertEqual(campus.resume(root, COURSE)["handoff"], self.handoff())
        with closing(sqlite3.connect(root / "campus.sqlite3")) as db:
            self.assertEqual(db.execute("SELECT count(*) FROM attempts").fetchone()[0], 0)
        self.assertFalse((root / "mastery_state.json").exists())

    def test_explicit_mode_switch_preserves_private_history(self):
        campus.record(self.root, self.attempt())
        def configure(mode=None):
            return campus.initialize(self.root, "TUM", "2026-WiSe", [COURSE], storage_mode=mode)
        self.assertEqual(configure()["profile"]["storage_mode"], "full-private")
        configure("mastery-only")
        self.assertIsNone(campus.resume(self.root, COURSE)["attempt"])
        with self.assertRaises(ValueError):
            campus.record(self.root, self.attempt())
        configure("full-private")
        self.assertEqual(campus.resume(self.root, COURSE)["attempt"], self.attempt())

    def test_stores_never_merge_implicitly(self):
        target = self.root / "mastery_state.json"
        target.write_text("{}", encoding="utf-8")
        self.assertEqual(campus.doctor(self.root)["blockers"][0]["code"], "storage_conflict")
        with self.assertRaises(ValueError):
            campus.import_handoff(self.root, self.handoff())
        self.assertEqual(target.read_text(encoding="utf-8"), "{}")

    def test_interactive_tutor_templates(self):
        rules = (CLI.parents[1] / "references/interactive-tutor.md").read_text(encoding="utf-8").strip()
        for path in (self.root / "roles/tutor.md", REPO / "examples/TUTOR_GEM_INSTRUCTIONS.example.md"):
            content = path.read_text(encoding="utf-8")
            self.assertIn(rules, content)
            self.assertEqual(content.count("### 教学呈现与交互"), 1)
        self.assertNotIn(rules, (self.root / "roles/registrar.md").read_text(encoding="utf-8"))

    def test_minimal_learning_state_round_trip(self):
        gem = (REPO / "examples/TUTOR_GEM_INSTRUCTIONS.example.md").read_text(encoding="utf-8")
        payload = campus.parse_handoff(gem)
        payload["course"] = COURSE
        campus.import_handoff(self.root, payload)
        result = campus.resume(self.root, COURSE)
        self.assertIsNone(result["attempt"])
        self.assertEqual(result["handoff"]["learning_state"], payload["learning_state"])
        out = self.root / "brief.md"
        campus.export_brief(self.root, out)
        self.assertNotIn("learning_state", out.read_text(encoding="utf-8"))

    def test_learning_state_validation(self):
        state = dict(module="KCL", mastery="partial", errors=["formula"], review=[], follow_up="variant")
        for change in (dict(answer="x"), dict(score=2), dict(review=[{}]), dict(errors=["other"]),
                       dict(mastery="ok"), dict(follow_up="advance"), dict(module=" ")):
            with self.subTest(change=change), self.assertRaises(ValueError):
                campus.import_handoff(self.root, self.handoff(learning_state={**state, **change}))
        for extra in (dict(notes={"score": 1}), dict(exposure={"answer": "x"})):
            with self.assertRaises(ValueError):
                campus.import_handoff(self.root, self.handoff(learning_state=state, **extra))
        self.assertIsNone(campus.resume(self.root, COURSE)["handoff"])

    def deadline(self, identifier, due, **changes):
        return {
            "id": identifier, "title": identifier, "course": COURSE,
            "due_at": due.isoformat() if due else None,
            "type": "assignment", "source": "calendar-course-deadlines",
            "url": "https://example.invalid/mod/assign/view.php?id=42",
            **changes,
        }

    def snapshot(self, checked_at="2026-11-25T08:00:00Z", **changes):
        return {
            "source": "calendar-lectures", "course": campus.GLOBAL_SCOPE,
            "status": "ok", "checked_at": checked_at,
            "items": [{"id": "event", "title": "Room update", "url": None, "version": "v1"}],
            **changes,
        }

    def handoff(self, **changes):
        return {
            "id": "handoff-1", "course": COURSE, "base_revision": 0,
            "base_handoff_revision": 0, "next_question": "下一题：完成逐步推导。",
            "source": "teaching-gem", "not_yet_verified": ["独立推导"], **changes,
        }

    def attempt(self):
        return {
            "id": "attempt-1", "course": COURSE, "question": "原题",
            "answer": "逐字保留我的回答", "parts": [{"label": "item-1", "score": 1, "max": 2}],
            "next_question": "原定下一题",
        }

    def test_aliases_are_stable_unique_and_safe(self):
        aliases = self.profile["course_aliases"]
        self.assertEqual(len(set(aliases.values())), 4)
        for slug in aliases.values():
            self.assertRegex(slug, r"^[a-z0-9-]+$")
            self.assertTrue((self.root / "courses" / slug).is_dir())
        self.assertNotEqual(aliases["CON"].upper(), "CON")
        readback = campus.initialize(self.root, "TUM", "2026-WiSe", [COURSE])
        self.assertEqual(readback["course_aliases"], aliases)
        self.assertEqual(campus.resume(self.root, aliases[COURSE])["course"], COURSE)

    def test_global_calendar_sources_and_unavailable_round(self):
        self.assertEqual(campus.scan(self.root, self.snapshot())["updates"], [])
        other = self.snapshot(source="calendar-assignments")
        campus.scan(self.root, other)
        equivalent = self.snapshot("2026-11-25T09:00:00+01:00")
        self.assertEqual(campus.scan(self.root, equivalent)["status"], "ignored-old-or-repeated")
        new = self.snapshot("2026-11-26T08:00:00Z", status="unavailable", items=[])
        campus.scan(self.root, new)
        sources = {item["source"]: item for item in campus.status(self.root)["sources"]}
        self.assertEqual(sources["calendar-assignments"]["status"], "ok")
        self.assertEqual(sources["calendar-lectures"]["status"], "unavailable")
        self.assertTrue(sources["calendar-lectures"]["last_success"].startswith("2026-11-25"))
        after = self.snapshot("2026-11-27T08:00:00Z")
        after["items"][0]["version"] = "v2"
        update, = campus.scan(self.root, after)["updates"]
        self.assertEqual(update["previous_version"], "v1")

    def test_global_scope_for_classes_is_reserved(self):
        with self.assertRaises(ValueError):
            campus.initialize(self.root, "TUM", "2026-WiSe", [campus.GLOBAL_SCOPE])
        with self.assertRaises(ValueError):
            campus.resume(self.root, campus.GLOBAL_SCOPE)

    def test_deadline_filter_completion_and_idempotent_refresh(self):
        global_item = self.deadline("global", NOW + timedelta(days=2), course=campus.GLOBAL_SCOPE)
        future = self.deadline("future", NOW + timedelta(hours=10), student_status="pending")
        old = self.deadline("past", NOW - timedelta(seconds=1))
        undated = self.deadline("undated", None)
        campus.upsert_deadlines(self.root, [old, global_item, future, undated])
        campus.mark_deadline_done(self.root, "future")
        campus.mark_deadline_done(self.root, "future")
        future.pop("student_status")
        campus.upsert_deadlines(self.root, {**future, "title": "updated due time"})
        all_items = campus.list_deadlines(self.root, now=NOW)
        self.assertEqual([item["id"] for item in all_items], ["past", "future", "global", "undated"])
        self.assertEqual(all_items[1]["student_status"], "done")
        self.assertEqual(all_items[1]["title"], "updated due time")
        self.assertEqual([item["id"] for item in campus.list_deadlines(self.root, True, now=NOW)], ["global", "undated"])
        self.assertEqual(len(campus.list_deadlines(self.root, course=self.profile["course_aliases"][COURSE])), 3)

    def test_deadline_input_checks_and_batch_rollback(self):
        valid = self.deadline("valid", NOW)
        invalid = self.deadline("invalid", NOW, opens_at="2026-11-26T11:00:00")
        with self.assertRaises(ValueError):
            campus.upsert_deadlines(self.root, [valid, invalid])
        self.assertEqual(campus.list_deadlines(self.root), [])
        self.assertEqual(campus.parse_instant("2026-11-27T13:00:00+01:00"), NOW)
        self.assertEqual(campus.parse_instant("2026-11-27T12:00:00Z"), NOW)
        with self.assertRaises(ValueError):
            campus.upsert_deadlines(self.root, self.deadline("wrong", NOW, opens_at="2026-11-27T13:00:00Z"))

    def test_brief_has_dynamic_group_boundaries_and_preserves_safe_links(self):
        campus.upsert_deadlines(self.root, [
            self.deadline("exact 72 hours", NOW + timedelta(hours=72)),
            self.deadline("just beyond 72 hours", NOW + timedelta(hours=72, seconds=1)),
            self.deadline("exact 7 days", NOW + timedelta(days=7)),
            self.deadline("just beyond 7 days", NOW + timedelta(days=7, seconds=1)),
            self.deadline("earlier", NOW - timedelta(seconds=1)),
            self.deadline("completed", NOW + timedelta(hours=1), student_status="done"),
            self.deadline("no date", None),
        ])
        campus.record(self.root, self.attempt())
        campus.scan(self.root, self.snapshot(status="unavailable", items=[]))
        output = self.root / "备考 简报.md"
        result = campus.export_brief(self.root, output, now=NOW)
        self.assertEqual(result["counts"], {"<=72h": 1, "<=7d": 2, "later": 2, "archived": 2})
        contents = output.read_text(encoding="utf-8")
        self.assertEqual(re.findall(r"^## `([^`]+)`", contents, re.MULTILINE), ["<=72h", "<=7d", "later", "archived"])
        self.assertIn("?id=42", contents)
        self.assertIn("本轮不可核", contents)
        self.assertNotIn(self.attempt()["answer"], contents)
        next_week = campus.export_brief(self.root, output, now=NOW + timedelta(days=8))
        self.assertEqual(next_week["counts"]["archived"], 6)

    def test_credentials_are_rejected_in_nested_and_encoded_fields(self):
        bad = "https://example.invalid/calendar?%61uthtoken%3Dfake-secret"
        with self.assertRaisesRegex(ValueError, "Credential-like") as raised:
            campus.upsert_deadlines(self.root, self.deadline("private", NOW, url=bad))
        self.assertNotIn("fake-secret", str(raised.exception))
        with self.assertRaises(ValueError):
            campus.scan(self.root, self.snapshot(items=[{"id":"x", "title":"Secret", "url":bad, "version":"v1"}]))
        with self.assertRaises(ValueError):
            campus.import_handoff(self.root, self.handoff(source=bad))
        with self.assertRaises(ValueError):
            campus.upsert_deadlines(self.root, self.deadline("auth", NOW, url="https://user:pw@example.invalid"))
        with self.assertRaises(ValueError):
            campus.upsert_deadlines(self.root, self.deadline(
                "ics", NOW, url="https://calendar.google.com/calendar/ical/example/private-fake/basic.ics",
            ))
        self.assertEqual(campus.list_deadlines(self.root), [])
        self.assertEqual(campus.status(self.root)["sources"], [])

    def test_record_preserves_ordinary_code_and_math_assignments(self):
        answers = ["int sig = 1;", "token = strtok(buffer, delim);", "password = x + 1",
                   "Please see https://example.invalid/math?id=7.\nsig = sin(t)"]
        for i, answer in enumerate(answers):
            with self.subTest(answer=answer):
                attempt = {**self.attempt(), "id": f"answer-{i}", "answer": answer}
                campus.record(self.root, attempt)
                self.assertEqual(campus.resume(self.root, COURSE)["attempt"]["answer"], answer)

    def test_record_still_rejects_secret_queries_and_unambiguous_credentials(self):
        answers = [
            "See https://example.invalid/?id=7&sig=example-secret",
            "See https://example.invalid/?ToKeN%3Dexample-secret",
            "See https://example.invalid/?id=7&amp;password=example-secret",
            "authtoken=example-secret", "wstoken=example-secret", "sesskey=example-secret",
            "private-example-secret/basic.ics", "user:example-secret@",
        ]
        for answer in answers:
            with self.subTest(answer=answer):
                with self.assertRaisesRegex(ValueError, "Credential-like") as error:
                    campus.record(self.root, {**self.attempt(), "answer": answer})
                self.assertNotIn("example-secret", str(error.exception))
        for key in ("url", "clean_url"):
            with self.subTest(key=key):
                with self.assertRaisesRegex(ValueError, "Credential-like"):
                    campus.record(self.root, {**self.attempt(), key: "token=example-secret"})
        self.assertIsNone(campus.resume(self.root, COURSE)["attempt"])

    def test_brief_pointers_roundtrip_and_read_receipts(self):
        public_question = "独立画电路。\n  写出 KCL 并代回。"
        study = self.attempt()
        revision = campus.record(self.root, study)["revision"]
        first = self.snapshot(course=COURSE, items=[
            {"id": "sheet", "title": "Sheet 1", "url": None, "version": "v1"},
            {"id": "unchanged", "title": "Baseline-only file", "url": None, "version": "v1"},
        ])
        campus.scan(self.root, first)
        latest = self.snapshot("2026-11-26T08:00:00Z", course=COURSE, items=[
            {"id": "sheet", "title": "Sheet 2", "url": None, "version": "v2"},
            {"id": "announcement", "title": "Tutorial update", "url": None, "version": "v1"},
        ])
        read, unread = campus.scan(self.root, latest)["updates"]
        campus.acknowledge(self.root, read["id"])
        handoff = self.handoff(base_revision=revision, next_question=public_question,
                               pace_mode="catchup", lecture_checkpoint="已核讲到 KCL", deferred_gaps=["旧题单位"])
        receipt = campus.import_handoff(self.root, handoff)
        brief = self.root / "handoff-brief.md"
        campus.export_brief(self.root, brief, now=NOW)
        contents = brief.read_text(encoding="utf-8")
        self.assertIn("## 学习接续指针", contents)
        self.assertRegex(contents, rf"update\.id={read['id']}[^\n]+Tutor 已读")
        self.assertRegex(contents, rf"update\.id={unread['id']}[^\n]+Tutor 未读")
        for private in (study["answer"], study["question"], study["parts"][0]["label"], '"score"', '"parts"'):
            self.assertNotIn(private, contents)
        pointers = {pointer["course"]: pointer for pointer in map(json.loads, re.findall(r"```json\n(.*?)\n```", contents, re.S))}
        pointer = pointers[COURSE]
        self.assertEqual(len(pointers), len(self.profile["courses"]))
        self.assertEqual(pointer["revision"], revision)
        self.assertEqual(pointer["handoff_revision"], receipt["handoff_revision"])
        self.assertEqual(pointer["next_question"], public_question)
        for key in ("pace_mode", "lecture_checkpoint", "not_yet_verified", "deferred_gaps"):
            self.assertEqual(pointer[key], handoff[key])
        self.assertEqual(pointer["recent_material_titles"], ["Sheet 2", "Tutorial update", "Baseline-only file"])
        self.assertIsNone(pointers["CON"]["next_question"])
        followup = self.handoff(id="next-session", base_revision=pointer["revision"],
                                base_handoff_revision=pointer["handoff_revision"], pace_mode="normal")
        campus.import_handoff(self.root, campus.parse_handoff("[HANDOFF]\n" + json.dumps(followup) + "\n[/HANDOFF]"))
        self.assertEqual(campus.resume(self.root, COURSE)["handoff"], followup)
        self.assertEqual(campus.resume(self.root, COURSE)["attempt"], study)

    def test_brief_fixed_offset_changes_every_rendered_time_but_not_buckets(self):
        now = NOW.replace(microsecond=987654)
        campus.scan(self.root, self.snapshot("2026-11-26T23:15:00.987654Z"))
        campus.upsert_deadlines(self.root, self.deadline("time", now + timedelta(hours=30),
                                                       opens_at="2026-11-27T00:20:00.123456Z"))
        brief = self.root / "offset.md"
        offset = campus.export_brief(self.root, brief, now=now, display_offset="+01:00")
        contents = brief.read_text(encoding="utf-8")
        for stamp in ("2026-11-27T13:00:00+01:00", "2026-11-27T00:15:00+01:00",
                      "2026-11-27T01:20:00+01:00", "2026-11-28T19:00:00+01:00"):
            self.assertIn(stamp, contents)
        self.assertNotRegex(contents, r"\d{2}:\d{2}:\d{2}\.\d+")
        self.assertEqual(offset["counts"], campus.export_brief(self.root, brief, now=now)["counts"])
        self.cli("export-brief", self.root, "--out", brief, "--display-offset=-05:30")
        self.assertIn("-05:30", brief.read_text(encoding="utf-8"))
        with self.assertRaisesRegex(ValueError, "display-offset"):
            campus.export_brief(self.root, brief, display_offset="+24:00")

    def test_schema_v2_migration_rebuilds_titles_and_rolls_back_on_failure(self):
        old = self.root.parent / "v02"
        old.mkdir()
        db_file = old / "campus.sqlite3"
        with closing(sqlite3.connect(db_file)) as db, db:
            db.executescript(campus.SCHEMA.replace("tutor_read_at", "friday_read_at"))
            db.execute("PRAGMA user_version = 2")
            db.execute("INSERT INTO courses VALUES (?)", (COURSE,))
            db.execute("INSERT INTO versions VALUES (?, ?, ?, ?)", ("moodle", COURSE, "1", "v2"))
            db.execute("INSERT INTO updates(payload) VALUES (?)", (json.dumps({
                "source": "moodle", "course": COURSE, "resource_id": "1", "version": "v2",
                "title": "Migrated sheet", "checked_at": "2026-11-26T10:00:00+01:00",
            }),))
        with patch.object(campus, "restore_material_titles", side_effect=RuntimeError("simulated failure")):
            with self.assertRaisesRegex(RuntimeError, "simulated failure"):
                campus.status(old)
        with closing(sqlite3.connect(db_file)) as db:
            self.assertEqual(db.execute("PRAGMA user_version").fetchone()[0], 2)
            self.assertEqual(len(db.execute("PRAGMA table_info(versions)").fetchall()), 4)
        campus.export_brief(old, old / "brief.md", now=NOW)
        self.assertIn('"recent_material_titles": [\n    "Migrated sheet"', (old / "brief.md").read_text(encoding="utf-8"))
        with closing(sqlite3.connect(db_file)) as db:
            self.assertEqual(db.execute("PRAGMA user_version").fetchone()[0], 4)

    def test_schema_v3_migrates_receipts_and_read_timestamps_explicitly(self):
        baseline = self.snapshot((NOW - timedelta(hours=2)).isoformat())
        campus.scan(self.root, baseline)
        for minutes, resource_version in ((60, "v2"), (0, "v3")):
            baseline["checked_at"] = (NOW - timedelta(minutes=minutes)).isoformat()
            baseline["items"][0]["version"] = resource_version
            campus.scan(self.root, baseline)
        campus.record(self.root, self.attempt())
        for role in ("coordinator", "reviewer", "handoff"):
            campus.bind(self.root, {"kind": "role", "name": role, "status": "verified",
                                    "entry": "fixture-entry", "mode": "fixture", "evidence": "receipt"})
        job = {"kind": "job", "name": "mail-brief", "external_id": "job-1", "schedule": "daily",
               "timezone": "UTC", "evidence": "delivery", "status": "verified"}
        path = self.root / "campus.sqlite3"
        timestamp = "2026-11-27T13:00:00.123456+01:00"
        receipts = {}
        with closing(sqlite3.connect(path)) as db, db:
            db.execute("ALTER TABLE updates RENAME COLUMN tutor_read_at TO friday_read_at")
            db.execute("PRAGMA user_version = 3")
            db.execute("UPDATE updates SET friday_read_at = ? WHERE id = 1", (timestamp,))
            db.execute("INSERT INTO bindings VALUES ('job', 'mail-brief', ?)",
                       (json.dumps({**job, "role": "jarvis"}),))
            for name in ("friday", "jarvis"):
                receipt = {"kind": "role", "name": name, "status": "verified", "mode": "fixture",
                           "entry": f"private-{name}-entry", "evidence": {"receipt": f"{name}-proof"}}
                receipts[name] = receipt
                db.execute("INSERT INTO bindings VALUES ('role', ?, ?)", (name, json.dumps(receipt)))
        before = path.read_bytes(), path.stat().st_mtime_ns, set(self.root.iterdir())
        report = self.cli("doctor", self.root)
        self.assertEqual(report["schema_version"], 3)
        self.assertFalse(report["ready_for_interactive_use"])
        self.assertEqual(report["blockers"][0]["code"], "unsupported_schema")
        self.assertIn("run status", report["blockers"][0]["action"])
        self.assertEqual(before, (path.read_bytes(), path.stat().st_mtime_ns, set(self.root.iterdir())))

        result = self.cli("status", self.root)
        self.assertEqual([row["tutor_read_at"] for row in result["updates"]], [timestamp, None])
        self.assertEqual(set(result["roles"]), set(campus.ROLES))
        for name, old_name in (("tutor", "friday"), ("registrar", "jarvis")):
            self.assertEqual(result["roles"][name],
                             {"purpose": campus.ROLES[name], **receipts[old_name], "name": name})
        with closing(sqlite3.connect(path)) as db:
            self.assertEqual(db.execute("PRAGMA user_version").fetchone()[0], 4)
            columns = {row[1] for row in db.execute("PRAGMA table_info(updates)")}
            self.assertIn("tutor_read_at", columns)
            self.assertNotIn("friday_read_at", columns)
            self.assertEqual({row[0] for row in db.execute("SELECT name FROM bindings WHERE kind = 'role'")},
                             set(campus.ROLES))
        self.assertEqual(result["jobs"]["mail-brief"]["role"], "registrar")
        self.assertEqual(result["jobs"]["mail-brief"]["external_id"], job["external_id"])
        self.assertEqual(self.cli("status", self.root), result)
        self.assertEqual(campus.resume(self.root, COURSE)["attempt"], self.attempt())
        campus.acknowledge(self.root, 1)
        self.assertEqual(campus.status(self.root)["updates"][0]["tutor_read_at"], timestamp)
        report = campus.doctor(self.root, now=NOW)
        self.assertEqual(report["schema_version"], 4)
        self.assertEqual(report["roles"]["statuses"], dict.fromkeys(campus.ROLES, "verified"))
        self.assertEqual(report["updates"], {"total": 2, "unread_count": 1})
        self.assertTrue(report["ready_for_autonomous_loop"])

    def test_schema_v3_preserves_new_receipts_and_legacy_private_templates(self):
        old_template = self.root / "roles" / "jarvis.md"
        (self.root / "roles" / "registrar.md").rename(old_template)
        old_template.write_text("custom private instructions", encoding="utf-8")
        receipt = {"kind": "role", "name": "tutor", "status": "configured",
                   "entry": "new-custom-entry", "mode": "local"}
        campus.bind(self.root, receipt)
        legacy = json.dumps({**receipt, "name": "friday", "entry": "old-custom-entry"})
        path = self.root / "campus.sqlite3"
        with closing(sqlite3.connect(path)) as db, db:
            db.execute("PRAGMA user_version = 3")
            db.execute("ALTER TABLE updates ADD COLUMN friday_read_at TEXT")
            db.execute("INSERT INTO bindings VALUES ('role', 'friday', ?)", (legacy,))
            db.execute("INSERT INTO updates VALUES (1, '{}', 'new-read', 'old-read')")
            db.execute("INSERT INTO updates VALUES (2, '{}', NULL, 'old-only')")

        migrated = campus.status(self.root)
        self.assertEqual(migrated["roles"]["tutor"]["entry"], "new-custom-entry")
        self.assertEqual(migrated["roles"]["registrar"]["entry"], str(old_template.resolve()))
        self.assertEqual([row["tutor_read_at"] for row in migrated["updates"]], ["new-read", "old-only"])
        with closing(sqlite3.connect(path)) as db:
            self.assertEqual(db.execute("SELECT payload FROM bindings WHERE kind = 'role' AND name = 'friday'")
                             .fetchone()[0], legacy)
            self.assertEqual(db.execute("SELECT friday_read_at FROM updates WHERE id = 1").fetchone()[0], "old-read")
        campus.initialize(self.root, "TUM", "2026-WiSe", [COURSE])
        self.assertFalse((self.root / "roles" / "registrar.md").exists())
        campus.initialize(self.root, "TUM", "2026-WiSe", [COURSE], refresh_templates=True)
        self.assertTrue((self.root / "roles" / "registrar.md").is_file())
        self.assertEqual(old_template.read_text(encoding="utf-8"), "custom private instructions")

    def test_demo_runs_global_scan_deadlines_export_and_handoff(self):
        result = self.cli("demo", self.root.parent / "demo")
        self.assertTrue(result["doctor"]["ready_for_interactive_use"])
        self.assertFalse(result["doctor"]["ready_for_autonomous_loop"])
        self.assertIn("no_verified_jobs", [item["code"] for item in result["doctor"]["blockers"]])
        self.assertEqual(result["mode"], "offline-fixture")
        self.assertTrue(any(source["course"] == campus.GLOBAL_SCOPE for source in result["workspace"]["sources"]))
        self.assertEqual(result["handoff"]["handoff"]["pace_mode"], "catchup")
        self.assertEqual(len(result["active_deadlines"]), 1)
        self.assertTrue(Path(result["brief"]["out"]).is_file())

    def test_export_filters_legacy_credential_url(self):
        old = {"title": "Material", "course": COURSE, "checked_at": "2026-11-26T08:00:00Z",
               "url": "https://example.invalid/calendar?authtoken=legacy-secret"}
        with closing(sqlite3.connect(self.root / "campus.sqlite3")) as db, db:
            db.execute("INSERT INTO updates(payload) VALUES (?)", (json.dumps(old),))
        output = self.root / "brief.md"
        campus.export_brief(self.root, output, now=NOW)
        self.assertIn("Material", output.read_text(encoding="utf-8"))
        self.assertNotIn("legacy-secret", output.read_text(encoding="utf-8"))

    def test_handoff_text_parsing_and_retry(self):
        payload = self.handoff(course=self.profile["course_aliases"][COURSE])
        contents = f"下面是接续\n\n[HANDOFF]\n```json\n{json.dumps(payload)}\n```\n[/HANDOFF]\n备注"
        self.assertEqual(campus.parse_handoff(contents), payload)
        first = campus.import_handoff(self.root, payload)
        retry = campus.import_handoff(self.root, {**payload, "course": COURSE})
        self.assertEqual(first["handoff_revision"], retry["handoff_revision"])
        self.assertEqual(retry["status"], "unchanged")
        progress = campus.resume(self.root, COURSE)
        self.assertIsNone(progress["attempt"])
        self.assertEqual(progress["handoff"]["next_question"], payload["next_question"])
        with self.assertRaises(ValueError):
            campus.parse_handoff(contents + "\n" + contents)

    def test_handoff_stale_revisions_and_no_grade_override(self):
        campus.import_handoff(self.root, self.handoff())
        with self.assertRaisesRegex(ValueError, "Newer handoff"):
            campus.import_handoff(self.root, self.handoff(id="stale-handoff"))
        revision = campus.record(self.root, self.attempt())["revision"]
        with self.assertRaisesRegex(ValueError, "Newer study evidence"):
            campus.import_handoff(self.root, self.handoff(id="stale-attempt"))
        self.assertIsNone(campus.resume(self.root, COURSE)["handoff"])
        with self.assertRaisesRegex(ValueError, "Use record"):
            campus.import_handoff(self.root, self.handoff(id="bad", base_revision=revision, score=100))
        campus.import_handoff(self.root, self.handoff(id="new", base_revision=revision))
        self.assertEqual(campus.resume(self.root, COURSE)["attempt"], self.attempt())

    def test_v01_migration_preserves_evidence_and_comparable_offset(self):
        old = self.root.parent / "v01"
        old.mkdir()
        with closing(sqlite3.connect(old / "campus.sqlite3")) as db, db:
            db.executescript("""
                CREATE TABLE courses(name TEXT PRIMARY KEY);
                CREATE TABLE attempts(revision INTEGER PRIMARY KEY, id TEXT UNIQUE, course TEXT, payload TEXT);
                CREATE TABLE sources(source TEXT, course TEXT, checked_at TEXT, status TEXT, last_success TEXT,
                                     PRIMARY KEY(source, course));
            """)
            db.execute("INSERT INTO courses VALUES (?)", (COURSE,))
            db.execute("INSERT INTO attempts VALUES (?, ?, ?, ?)", (7, "attempt-1", COURSE, json.dumps(self.attempt())))
            instant = "2026-11-25T09:00:00+01:00"
            db.execute("INSERT INTO sources VALUES (?, ?, ?, ?, ?)", ("moodle", COURSE, instant, "ok", instant))
        self.assertEqual(campus.resume(old, COURSE)["revision"], 7)
        self.assertEqual(campus.resume(old, COURSE)["attempt"], self.attempt())
        self.assertIn(COURSE, campus.status(old)["course_aliases"])
        result = campus.scan(old, self.snapshot("2026-11-25T08:30:00Z", source="moodle", course=COURSE))
        self.assertEqual(result["status"], "ok")
        self.assertEqual(campus.list_deadlines(old), [])

    def test_cli_reads_bom_and_runs_all_new_commands(self):
        item = self.deadline("cli-deadline", NOW + timedelta(days=1), course=campus.GLOBAL_SCOPE)
        deadlines = self.root / "deadlines.json"
        deadlines.write_text(json.dumps(item, ensure_ascii=False), encoding="utf-8-sig")
        handoff = self.root / "tutor.handoff.md"
        handoff.write_text(f"[HANDOFF]\n{json.dumps(self.handoff(), ensure_ascii=False)}\n[/HANDOFF]\n",
                           encoding="utf-8-sig")
        brief = self.root / "私有 简报.md"
        self.cli("deadline", "upsert", self.root, deadlines)
        self.assertEqual(len(self.cli("deadline", "list", self.root)), 1)
        self.cli("deadline", "mark-done", self.root, "cli-deadline")
        self.assertEqual(self.cli("deadline", "list", self.root, "--active-only"), [])
        self.assertEqual(self.cli("export-brief", self.root, "--out", brief)["counts"]["archived"], 1)
        self.cli("import-handoff", self.root, handoff)
        self.assertEqual(self.cli("resume", self.root, "--course", COURSE)["handoff"], self.handoff())

    def test_doctor_missing_and_empty_workspace(self):
        missing = self.root.parent / "missing"
        report = self.cli("doctor", missing)
        self.assertFalse(missing.exists())
        self.assertEqual(report["blockers"][0]["code"], "missing_workspace")
        self.assertIsNone(report["schema_version"])
        campus.initialize(missing, "LMU", "example", [])
        report = self.cli("doctor", missing)
        self.assertEqual(report["profile"]["school"], "LMU")
        self.assertEqual(report["schema_version"], 4)
        self.assertEqual(report["courses_count"], 0)
        self.assertFalse(report["ready_for_interactive_use"])
        self.assertFalse(report["ready_for_autonomous_loop"])
        self.assertEqual(set(report["roles"]["unverified_roles"]), set(campus.ROLES))
        self.assertEqual(set(report["jobs"]["statuses"].values()), {"planned"})
        self.assertIn("no_courses", [b["code"] for b in report["blockers"]])

    def test_doctor_partial_unread_and_deadline_boundaries(self):
        baseline = self.snapshot((NOW - timedelta(days=1)).isoformat())
        campus.scan(self.root, baseline)
        baseline["checked_at"] = NOW.isoformat()
        baseline["items"][0]["version"] = "v2"
        event, = campus.scan(self.root, baseline)["updates"]
        campus.upsert_deadlines(self.root, [
            self.deadline("due", NOW), self.deadline("urgent", NOW + timedelta(hours=72)),
            self.deadline("later", NOW + timedelta(hours=72, seconds=1)),
            self.deadline("unknown", None), self.deadline("past", NOW - timedelta(seconds=1)),
            self.deadline("done", NOW + timedelta(hours=1), student_status="done"),
        ])
        report = campus.doctor(self.root, now=NOW)
        self.assertEqual(report["updates"], {"total": 1, "unread_count": 1})
        self.assertEqual(report["deadlines"], {"active_count": 4, "urgent_72h_count": 2, "unknown_status_count": 5})
        self.assertTrue(report["ready_for_interactive_use"])
        self.assertFalse(report["ready_for_autonomous_loop"])
        campus.acknowledge(self.root, event["id"])
        campus.bind(self.root, {"kind": "role", "name": "tutor", "status": "blocked", "reason": "Offline"})
        report = campus.doctor(self.root, now=NOW)
        self.assertEqual(report["updates"]["unread_count"], 0)
        self.assertFalse(report["ready_for_interactive_use"])

    def test_doctor_verified_loop_then_lost_source(self):
        for role in campus.ROLES:
            campus.bind(self.root, {"kind": "role", "name": role, "status": "verified",
                                    "entry": "fixture-entry", "mode": "fixture", "evidence": "private-receipt"})
        job = {"kind": "job", "name": "portal-check", "external_id": "job-1", "schedule": "daily", "timezone": "UTC"}
        campus.bind(self.root, {**job, "status": "registered-unverified"})
        campus.scan(self.root, self.snapshot((NOW - timedelta(hours=48)).isoformat()))
        self.assertFalse(campus.doctor(self.root, now=NOW)["ready_for_autonomous_loop"])
        campus.bind(self.root, {**job, "status": "verified", "evidence": "private-delivery"})
        report = campus.doctor(self.root, now=NOW)
        self.assertTrue(report["ready_for_autonomous_loop"])
        self.assertEqual(report["blockers"], [])
        self.assertEqual(report["sources"]["stale_sources"], [])
        self.assertEqual(report["jobs"]["unverified_jobs"], [name for name in campus.JOBS if name != "portal-check"])
        self.assertNotIn("private-", json.dumps(report))
        stale = campus.doctor(self.root, max_stale_hours=47, now=NOW)
        self.assertTrue(stale["ready_for_autonomous_loop"])
        self.assertEqual(stale["sources"]["stale_sources"][0]["source"], "calendar-lectures")
        with self.assertRaises(ValueError):
            campus.doctor(self.root, -1)
        campus.scan(self.root, self.snapshot(NOW.isoformat(), source="mail", status="unavailable", items=[]))
        report = campus.doctor(self.root, now=NOW)
        self.assertEqual(report["sources"]["total"], 2)
        self.assertEqual(report["sources"]["ok"], 1)
        self.assertTrue(report["ready_for_interactive_use"])
        self.assertFalse(report["ready_for_autonomous_loop"])
        self.assertEqual(report["sources"]["stale_sources"], report["sources"]["unavailable_sources"])
        self.assertEqual([b["code"] for b in report["blockers"]], ["source_unavailable"])

    def test_doctor_never_opens_live_database_or_migrates(self):
        path = self.root / "campus.sqlite3"
        for version in (4, 3, 2, 0, 5):
            with self.subTest(version=version):
                with closing(sqlite3.connect(path)) as db:
                    db.execute(f"PRAGMA user_version = {version}")
                before = path.read_bytes(), path.stat().st_mtime_ns, set(self.root.iterdir())
                with patch.object(campus, "migrate", side_effect=AssertionError("unexpected migration")):
                    report = campus.doctor(self.root)
                self.assertEqual(before, (path.read_bytes(), path.stat().st_mtime_ns, set(self.root.iterdir())))
                self.assertEqual(report["schema_version"], version)
                if version != 4:
                    self.assertIsNone(report["courses_count"])
                    self.assertFalse(report["ready_for_autonomous_loop"])
                    self.assertEqual(report["blockers"][0]["code"], "unsupported_schema")

    def test_doctor_reads_committed_wal_without_touching_original_sidecars(self):
        path = self.root / "campus.sqlite3"
        with closing(sqlite3.connect(path)) as db:
            self.assertEqual(db.execute("PRAGMA journal_mode=WAL").fetchone()[0], "wal")
            db.execute("INSERT INTO courses VALUES ('wal-only')")
            db.commit()
            def file_state():
                return {p.name: (p.read_bytes(), p.stat().st_mtime_ns) for p in self.root.glob("campus.sqlite3*")}
            before = file_state()
            self.assertIn("campus.sqlite3-wal", before)
            report = self.cli("doctor", self.root, "--max-stale-hours", "24")
            self.assertEqual(report["courses_count"], 5)
            self.assertEqual(before, file_state())

    def test_doctor_fails_closed_on_unstable_snapshot_and_corrupt_file(self):
        with patch.object(campus, "matching_bytes", return_value=False):
            report = campus.doctor(self.root)
        self.assertFalse(report["ready_for_interactive_use"])
        self.assertEqual(report["blockers"][0]["code"], "unreadable_snapshot")
        (self.root / "campus.sqlite3").write_bytes(b"fixture-unreadable")
        self.assertFalse(self.cli("doctor", self.root)["ready_for_autonomous_loop"])

    def test_doctor_preserves_real_course_labels(self):
        names = [
            "Analysis 1 (EI) WS 2026/27 [MA9411]",
            "Lineare Algebra (EI) [MA9409]",
            "Grundlagen der Informatik, Teil 1: Logik & Mengen",
            COURSE,
        ]
        campus.initialize(self.root, "TUM", "2026-WiSe", names)
        for name in names:
            campus.scan(self.root, self.snapshot(course=name, status="unavailable", items=[]))
        report = self.cli("doctor", self.root)
        for field in ("stale_sources", "unavailable_sources"):
            self.assertCountEqual([row["course"] for row in report["sources"][field]], names)
        self.assertCountEqual(
            [row["course"] for row in report["blockers"] if row["code"] == "source_unavailable"], names
        )

    def test_doctor_redacts_legacy_inputs(self):
        sensitive = [
            "https://example.invalid/?authtoken=private",
            "https://example.invalid/2026/27",
            "student@example.invalid",
            r"C:\Users\student\archive",
            "D:/Users/student/archive",
            "E:private",
            "~/archive",
            "/Users/student/archive",
            "archive/private",
            "room authtoken=private",
            "Authorization: Bearer private",
            "Authorization: bAsIc private",
        ]
        with closing(sqlite3.connect(self.root / "campus.sqlite3")) as db, db:
            db.executemany("INSERT INTO sources VALUES (?, ?, ?, 'unavailable', NULL)",
                           [(value, value, NOW.isoformat()) for value in sensitive])
            db.execute("UPDATE profile SET value = ? WHERE key = 'term'", (sensitive[0],))
        report = campus.doctor(self.root)
        self.assertEqual(report["profile"]["term"], "[redacted]")
        redacted = {"source": "[redacted]", "course": "[redacted]"}
        for field in ("unavailable_sources", "stale_sources"):
            self.assertEqual(report["sources"][field], [redacted] * len(sensitive))
        for blocker in report["blockers"]:
            if blocker["code"] == "source_unavailable":
                self.assertEqual({key: blocker[key] for key in redacted}, redacted)

    def test_import_handoff_accepts_null_lecture_checkpoint(self):
        handoff = self.handoff(pace_mode=None, lecture_checkpoint=None)
        file = self.root / "tutor.handoff.md"
        file.write_text(f"[HANDOFF]\n{json.dumps(handoff, ensure_ascii=False)}\n[/HANDOFF]\n", encoding="utf-8")
        self.assertEqual(self.cli("import-handoff", self.root, file)["status"], "imported")
        self.assertEqual(self.cli("import-handoff", self.root, file)["status"], "unchanged")
        self.assertEqual(campus.resume(self.root, COURSE)["handoff"], handoff)
        brief = self.root / "brief.md"
        campus.export_brief(self.root, brief, now=NOW)
        contents = brief.read_text(encoding="utf-8")
        self.assertIn(handoff["next_question"], contents)
        self.assertNotIn('"lecture_checkpoint"', contents)
        self.assertNotIn('"pace_mode"', contents)

    def test_import_handoff_rejects_malformed_optional_fields(self):
        for field, invalid in {"lecture_checkpoint": [42, [], "", "  "],
                               "not_yet_verified": ["single", None, ["ok", 1]],
                               "deferred_gaps": [{}, None, [False]]}.items():
            for value in invalid:
                with self.subTest(field=field, value=value), self.assertRaisesRegex(ValueError, field):
                    campus.import_handoff(self.root, self.handoff(**{field: value}))
        self.assertEqual(campus.resume(self.root, COURSE)["handoff_revision"], 0)
        good = self.handoff(lecture_checkpoint="Lecture 2", not_yet_verified=[], deferred_gaps=["unit check"])
        campus.import_handoff(self.root, good)
        self.assertEqual(campus.resume(self.root, COURSE)["handoff"], good)

    def test_init_refresh_replaces_only_managed_templates_on_request(self):
        paths = list((self.root / "roles").glob("*.md")) + list((self.root / "jobs").glob("*.md"))
        expected = {p: p.read_bytes() for p in paths}
        self.assertEqual(len(expected), 12)
        for path in paths:
            path.write_text("custom", encoding="utf-8")
        extra = self.root / "roles" / "personal.md"
        extra.write_text("keep", encoding="utf-8")
        args = ("init", self.root, "--school", "TUM", "--term", "2026-WiSe", "--course", COURSE)
        campus.record(self.root, self.attempt())
        self.cli(*args)
        self.assertTrue(all(path.read_text(encoding="utf-8") == "custom" for path in paths))
        self.cli(*args, "--refresh-templates")
        for path in paths:
            self.assertEqual(path.read_bytes(), expected[path])
        self.assertEqual(extra.read_text(encoding="utf-8"), "keep")
        self.assertEqual(campus.resume(self.root, COURSE)["attempt"], self.attempt())

    def test_seven_job_templates_share_current_route_rules(self):
        expected = {
            "portal-check": ("coordinator", "1 小时"),
            "mail-brief": ("registrar", "事实晨报"),
            "weekly-review": ("reviewer", "当前无法可靠量化概率"),
            "weekly-plan": ("registrar", "本周有效摘要"),
            "daily-plan": ("registrar", "唯一导航"),
            "portal-evening": ("coordinator", "实际讲授"),
            "handoff-check": ("handoff", "不发探测消息"),
        }
        status = campus.status(self.root)
        self.assertEqual(set(status["jobs"]), set(expected))
        for name, (role, rule) in expected.items():
            with self.subTest(job=name):
                job = status["jobs"][name]
                contents = (self.root / "jobs" / f"{name}.md").read_text(encoding="utf-8")
                self.assertEqual(job["role"], role)
                self.assertEqual(job["optional"], name not in campus.CORE_JOBS)
                self.assertEqual(job["status"], "planned")
                self.assertIn("动态解析", contents)
                self.assertIn(rule, contents)
        receipt = {"kind": "job", "name": "handoff-check", "status": "registered-unverified",
                   "external_id": "handoff-job", "schedule": "weekly", "timezone": "UTC"}
        campus.bind(self.root, receipt)
        self.assertEqual(campus.status(self.root)["jobs"]["handoff-check"]["external_id"], "handoff-job")
        self.assertEqual(campus.doctor(self.root)["jobs"]["statuses"]["handoff-check"], "registered-unverified")

    def cli(self, *arguments):
        result = subprocess.run([sys.executable, str(CLI), *(str(arg) for arg in arguments)],
                                capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads(result.stdout)


if __name__ == "__main__":
    unittest.main()
