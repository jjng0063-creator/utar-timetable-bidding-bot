import json
import os
import pathlib
import tempfile
import unittest

import bid_timetable_bot_V2 as bot


SAMPLE_TIMETABLE = """\ufeffNOTE:
\tThe subjects below are ordered by their slots scarcity (a.k.a rareness).
\tSo, you should bid the TOPMOST subject first.

MPU34182
Massive Open Online Course (mooc)
    L(1) - To be arranged [Physical]
    -
    -

MPU3152
Penghayatan Etika & Peradaban (for Local Students)
    L(2) - LDK4 [Physical]
    -
    -

UAMG1043 Interpersonal Communication
    L(2) - EDK1 [Physical]
    T(7) - N103 [Physical]
    -
"""


class TestTimetableParsing(unittest.TestCase):
    def test_parse_bom_note_and_groups(self):
        courses = bot.parse_timetable_logic(SAMPLE_TIMETABLE)
        self.assertEqual(len(courses), 3)
        self.assertEqual(courses[0]["code"], "MPU34182")
        self.assertEqual(courses[0]["name"], "Massive Open Online Course (mooc)")
        self.assertEqual(courses[0]["groups"], {"L": "1"})

        self.assertEqual(courses[1]["code"], "MPU3152")
        self.assertEqual(courses[1]["groups"], {"L": "2"})

        self.assertEqual(courses[2]["code"], "UAMG1043")
        self.assertEqual(courses[2]["name"], "Interpersonal Communication")
        self.assertEqual(courses[2]["groups"], {"L": "2", "T": "7"})

    def test_empty_input(self):
        self.assertEqual(bot.parse_timetable_logic(""), [])
        self.assertEqual(bot.parse_timetable_logic("NOTE:\n  Nothing here"), [])


class TestCoursePriorities(unittest.TestCase):
    def setUp(self):
        self.courses = [
            {"code": "MPU34182", "name": "MOOC", "groups": {"L": "1"}},
            {"code": "MPU3152", "name": "Etika", "groups": {"L": "2"}},
            {"code": "UBMM1011", "name": "Sun Zi", "groups": {"L": "2"}},
            {"code": "UAMG1043", "name": "Interpersonal", "groups": {"L": "2", "T": "7"}},
        ]

    def test_hot_course_moves_to_front(self):
        ordered = bot.apply_course_priorities(self.courses, {"UAMG1043": 1})
        self.assertEqual(
            [c["code"] for c in ordered],
            ["UAMG1043", "MPU34182", "MPU3152", "UBMM1011"],
        )

    def test_multiple_priorities_and_tie_preservation(self):
        ordered = bot.apply_course_priorities(
            self.courses,
            {"ubmm1011": 2, "uamg1043": 1, "mpu3152": 2},
        )
        self.assertEqual(
            [c["code"] for c in ordered],
            ["UAMG1043", "MPU3152", "UBMM1011", "MPU34182"],
        )

    def test_ignores_invalid_priority_values_and_unknown_codes(self):
        ordered = bot.apply_course_priorities(
            self.courses,
            {"NONEXISTENT": 1, "MPU3152": 0, "UBMM1011": -1, "UAMG1043": True},
        )
        self.assertEqual(
            [c["code"] for c in ordered],
            ["MPU34182", "MPU3152", "UBMM1011", "UAMG1043"],
        )

    def test_badge_formatting(self):
        self.assertEqual(bot.format_priority_badge("uamg1043", {"UAMG1043": 1}), "[🔥 P1]")
        self.assertEqual(bot.format_priority_badge("MPU3152", {"UAMG1043": 1}), "[  默认]")


class TestConfigPersistence(unittest.TestCase):
    def test_load_missing_returns_defaults(self):
        with tempfile.TemporaryDirectory() as tmp:
            missing = os.path.join(tmp, "missing.json")
            cfg = bot.load_config(missing)
            self.assertEqual(cfg["accounts"], [])
            self.assertEqual(cfg["course_priorities"], {})
            self.assertTrue(cfg["auto_apply_backup"])
            self.assertTrue(cfg["fallback_same_slot_only"])

    def test_save_and_load_roundtrip_and_normalization(self):
        with tempfile.TemporaryDirectory() as tmp:
            cfg_path = os.path.join(tmp, "config.json")
            cfg = {
                "accounts": [{"student_id": "2500000", "password": "secret"}],
                "raw_timetable": "\ufeffUAMG1043\nComm\nL(1)\n",
                "raw_backup_timetable": "",
                "auto_apply_backup": False,
                "fallback_same_slot_only": False,
                "course_priorities": {"uamg1043": 1, "bad": 0, "flag": True},
            }
            bot.save_config(cfg, cfg_path)
            loaded = bot.load_config(cfg_path)
            self.assertEqual(loaded["accounts"], [{"student_id": "2500000", "password": "secret"}])
            self.assertFalse(loaded["raw_timetable"].startswith("\ufeff"))
            self.assertFalse(loaded["auto_apply_backup"])
            self.assertFalse(loaded["fallback_same_slot_only"])
            self.assertEqual(loaded["course_priorities"], {"UAMG1043": 1})
            self.assertFalse(os.path.exists(cfg_path + ".tmp"))


class TestTimeAndPathHelpers(unittest.TestCase):
    def test_extract_start_time_prefers_open_keyword(self):
        html = (
            "<div>Generated at 01/09/2026 08:00:00</div>"
            "<p>Registration is closed. It will open on 15/09/2026 09:30:00.</p>"
        )
        self.assertEqual(bot.extract_start_time(html), "2026-09-15 09:30:00")

    def test_extract_start_time_fallback_and_none(self):
        self.assertEqual(
            bot.extract_start_time("<p>16/09/2026 10:00:00</p>"),
            "2026-09-16 10:00:00",
        )
        self.assertIsNone(bot.extract_start_time("<html>closed</html>"))

    def test_normalize_dragged_path(self):
        self.assertEqual(
            bot.normalize_dragged_path('  "C:\\Users\\Student\\timetable.txt"  '),
            r"C:\Users\Student\timetable.txt",
        )
        self.assertEqual(
            bot.normalize_dragged_path(r"/Users/alice/My\ Timetable\ (1).txt"),
            "/Users/alice/My Timetable (1).txt",
        )


class TestReconciliationAndSecurity(unittest.TestCase):
    def test_failed_courses_and_reconciliation_report(self):
        courses = [
            {"code": "C1", "name": "Exact", "groups": {"L": "1", "T": "2"}},
            {"code": "C2", "name": "Fallback", "groups": {"L": "1", "T": "3"}},
            {"code": "C3", "name": "Partial", "groups": {"L": "1", "P": "2"}},
            {"code": "C4", "name": "Missing", "groups": {"L": "1"}},
        ]
        status = {
            "C1": {"name": "Exact", "groups": {"L": "1", "T": "2"}},
            "C2": {"name": "Fallback", "groups": {"L": "1", "T": "4"}},
            "C3": {"name": "Partial", "groups": {"L": "1"}},
        }
        failed = bot.failed_courses(courses, status)
        self.assertEqual([c["code"] for c in failed], ["C3", "C4"])

        report = bot.build_reconciliation_report(courses, status)
        joined = "\n".join(report)
        self.assertIn("[变动]", joined)
        self.assertIn("[缺失]", joined)
        self.assertIn("[失败]", joined)
        self.assertNotIn("C1", joined)

    def test_no_hardcoded_saved_accounts_in_source(self):
        src = pathlib.Path(bot.__file__).read_text(encoding="utf-8")
        self.assertNotIn("SAVED_ACCOUNTS", src)
        self.assertNotIn("RAW_TIMETABLE =", src)


if __name__ == "__main__":
    unittest.main()
