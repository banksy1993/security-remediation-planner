from copy import deepcopy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import remediation_planner as planner


def finding(**overrides):
    data = {
        "id": "F-001", "title": "Synthetic finding", "asset": "fictional-portal",
        "severity": "high", "business_criticality": "standard",
        "internet_exposed": False, "owner": "Example Team", "status": "open",
        "due_date": "2026-12-12",
    }
    data.update(overrides)
    return data


class PlanTests(unittest.TestCase):
    def test_due_date_boundaries(self):
        source = [finding(id="past", due_date="2026-12-11"), finding(id="today"), finding(id="future", due_date="2026-12-13")]
        result = planner.build_plan(source, "2026-12-12")
        rows = {r["finding"]["id"]: r["planning"] for r in result["findings"]}
        self.assertEqual((rows["past"]["due_state"], rows["past"]["days_overdue"]), ("overdue", 1))
        self.assertEqual((rows["today"]["due_state"], rows["today"]["days_overdue"]), ("due_today", 0))
        self.assertEqual((rows["future"]["due_state"], rows["future"]["days_overdue"]), ("upcoming", 0))

    def test_policy_precedence_over_lateness(self):
        source = [finding(id="low-overdue", severity="low", due_date="2020-01-01"), finding(id="critical-upcoming", severity="critical", due_date="2027-01-01")]
        result = planner.build_plan(source, "2026-12-12")
        self.assertEqual([r["finding"]["id"] for r in result["findings"]], ["critical-upcoming", "low-overdue"])
        self.assertEqual(result["summary"]["overdue"], 1)

    def test_all_ordering_tiers(self):
        source = [
            finding(id="standard", due_date="2020-01-01"),
            finding(id="criticality", business_criticality="critical", due_date="2027-01-01"),
            finding(id="exposed", internet_exposed=True, due_date="2027-01-01"),
            finding(id="a-tie"), finding(id="b-tie"),
        ]
        ids = [r["finding"]["id"] for r in planner.build_plan(source, "2026-12-12")["findings"]]
        self.assertEqual(ids, ["criticality", "exposed", "standard", "a-tie", "b-tie"])

    def test_resolved_excluded_from_active_flags(self):
        result = planner.build_plan([finding(status="resolved", due_date="2000-01-01", owner=None)], "2026-12-12")
        self.assertEqual(result["summary"], {"total": 1, "active": 0, "resolved": 1, "overdue": 0, "due_today": 0, "unassigned_active": 0, "by_status": {"open": 0, "in_progress": 0, "resolved": 1}})
        self.assertIsNone(result["findings"][0]["planning"]["queue_position"])
        self.assertEqual(result["findings"][0]["planning"]["due_state"], "resolved")
        self.assertEqual(result["findings"][0]["finding"]["due_date"], "2000-01-01")

    def test_active_before_resolved_and_resolved_by_id(self):
        source = [finding(id="Z", status="resolved", severity="critical"), finding(id="A", status="resolved"), finding(id="active", status="in_progress", severity="informational")]
        result = planner.build_plan(source, "2026-12-12")
        self.assertEqual([r["finding"]["id"] for r in result["findings"]], ["active", "A", "Z"])
        self.assertEqual(result["summary"]["by_status"]["in_progress"], 1)

    def test_input_preserved_and_not_mutated(self):
        source = [finding(title="  Title preserved  ", owner=None)]
        before = deepcopy(source)
        result = planner.build_plan(source, "2026-12-12")
        self.assertEqual(source, before)
        self.assertEqual(result["findings"][0]["finding"], before[0])
        self.assertEqual(result["summary"]["unassigned_active"], 1)

    def test_deterministic_under_input_permutation(self):
        source = [finding(id="B"), finding(id="A"), finding(id="Z", status="resolved")]
        a = planner.build_plan(source, "2026-12-12")
        b = planner.build_plan(list(reversed(source)), "2026-12-12")
        self.assertEqual(a, b)
        self.assertEqual(planner.render_html(a), planner.render_html(b))

    def test_empty_does_not_assert_security(self):
        result = planner.build_plan([], "2026-12-12")
        self.assertEqual(result["summary"]["total"], 0)
        self.assertIn("No findings supplied", planner.render_html(result))
        self.assertIn("does not establish", planner.render_html(result))

    def test_escape_all_user_text(self):
        unsafe = '<script>alert("x")</script>'
        result = planner.build_plan([finding(id=unsafe, title=unsafe, asset=unsafe, owner=unsafe)], "2026-12-12")
        rendered = planner.render_html(result)
        self.assertNotIn("<script>", rendered)
        self.assertIn("&lt;script&gt;alert(&quot;x&quot;)&lt;/script&gt;", rendered)
        self.assertEqual(result["findings"][0]["finding"]["title"], unsafe)

    def test_exact_date_format_and_calendar(self):
        for invalid in ("20261212", "2026-1-01", "2026-02-29", "2026-12-12T00:00:00Z", None, 20261212):
            with self.subTest(invalid=invalid), self.assertRaises(planner.ValidationError):
                planner.build_plan([finding(due_date=invalid)], "2026-12-12")
        self.assertEqual(planner.parse_date("2024-02-29", "date").day, 29)

    def test_invalid_snapshot_date(self):
        with self.assertRaises(planner.ValidationError):
            planner.build_plan([], "2026-02-30")

    def test_strict_boolean(self):
        for invalid in (0, 1, "false", [], None):
            with self.subTest(invalid=invalid), self.assertRaises(planner.ValidationError):
                planner.build_plan([finding(internet_exposed=invalid)], "2026-12-12")

    def test_invalid_enums_and_owner(self):
        for changes in ({"severity": "urgent"}, {"severity": []}, {"status": "closed"}, {"business_criticality": "low"}, {"owner": " "}, {"owner": 1}):
            with self.subTest(changes=changes), self.assertRaises(planner.ValidationError):
                planner.build_plan([finding(**changes)], "2026-12-12")

    def test_schema_and_required_text(self):
        missing = finding()
        del missing["asset"]
        for invalid in ({}, [None], [missing], [finding(extra=True)], [finding(id=" ")], [finding(asset=4)], [finding(title="")]):
            with self.subTest(invalid=invalid), self.assertRaises(planner.ValidationError):
                planner.build_plan(invalid, "2026-12-12")

    def test_duplicate_and_whitespace_ids(self):
        for source in ([finding(), finding()], [finding(id=" F-001")]):
            with self.assertRaises(planner.ValidationError):
                planner.build_plan(source, "2026-12-12")
        self.assertEqual(planner.build_plan([finding(id="A"), finding(id="a")], "2026-12-12")["summary"]["total"], 2)

    def test_duplicate_json_keys_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "input.json"
            path.write_text('[{"id":"A","id":"B"}]', encoding="utf-8")
            with self.assertRaisesRegex(planner.ValidationError, "duplicate JSON key"):
                planner.read_findings(path)


class CliTests(unittest.TestCase):
    def run_cli(self, *args):
        return subprocess.run([sys.executable, str(Path(planner.__file__)), *map(str, args)], text=True, capture_output=True)

    def test_valid_cli_produces_outputs(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "input.json"
            source.write_text(json.dumps([finding()]), encoding="utf-8")
            result = self.run_cli(source, "--as-of", "2026-12-12", "--output-dir", root / "out")
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(json.loads((root / "out/plan.json").read_text())["summary"]["active"], 1)
            self.assertIn("<!doctype html>", (root / "out/plan.html").read_text())

    def test_as_of_is_required(self):
        result = self.run_cli("does-not-exist.json")
        self.assertEqual(result.returncode, 2)
        self.assertIn("--as-of", result.stderr)

    def test_invalid_input_does_not_create_output_directory(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "input.json"
            source.write_text("{broken", encoding="utf-8")
            result = self.run_cli(source, "--as-of", "2026-12-12", "--output-dir", root / "out")
            self.assertEqual(result.returncode, 1)
            self.assertIn("invalid JSON", result.stderr)
            self.assertFalse((root / "out").exists())

    def test_validation_failure_preserves_existing_outputs(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "input.json"
            source.write_text(json.dumps([finding(), finding()]), encoding="utf-8")
            for name in ("plan.json", "plan.html"):
                (root / name).write_text("previous output", encoding="utf-8")
            result = self.run_cli(source, "--as-of", "2026-12-12", "--output-dir", root)
            self.assertEqual(result.returncode, 1)
            for name in ("plan.json", "plan.html"):
                self.assertEqual((root / name).read_text(), "previous output")

    def test_missing_input_has_concise_error(self):
        result = self.run_cli("does-not-exist.json", "--as-of", "2026-12-12")
        self.assertEqual(result.returncode, 1)
        self.assertIn("Error:", result.stderr)
        self.assertNotIn("Traceback", result.stderr)

    def test_input_output_collision_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "plan.json"
            original = json.dumps([finding()])
            source.write_text(original, encoding="utf-8")
            result = self.run_cli(source, "--as-of", "2026-12-12", "--output-dir", root)
            self.assertEqual(result.returncode, 1)
            self.assertEqual(source.read_text(), original)
            self.assertFalse((root / "plan.html").exists())

    def test_json_parser_limits_have_concise_errors(self):
        for document in ("[" * 2000 + "]" * 2000, "[" + "9" * 5000 + "]"):
            with self.subTest(document_size=len(document)), tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                source = root / "input.json"
                source.write_text(document, encoding="utf-8")
                result = self.run_cli(source, "--as-of", "2026-12-12", "--output-dir", root / "out")
                self.assertEqual(result.returncode, 1)
                self.assertIn("Error:", result.stderr)
                self.assertNotIn("Traceback", result.stderr)
                self.assertFalse((root / "out").exists())


if __name__ == "__main__":
    unittest.main()
