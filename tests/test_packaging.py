import pathlib
import tempfile
import unittest
import zipfile

import build_packages as pkg


class TestPackaging(unittest.TestCase):
    def test_builds_both_os_zips(self):
        with tempfile.TemporaryDirectory() as tmp:
            archives = pkg.build_all_packages(output_dir=tmp)
            self.assertIn("Windows", archives)
            self.assertIn("macOS", archives)
            self.assertTrue(archives["Windows"].is_file())
            self.assertTrue(archives["macOS"].is_file())
            self.assertEqual(archives["Windows"].name, "UTAR-Timetable-Bot-Windows.zip")
            self.assertEqual(archives["macOS"].name, "UTAR-Timetable-Bot-macOS.zip")

    def test_windows_zip_contents_and_excludes_secrets_and_md(self):
        with tempfile.TemporaryDirectory() as tmp:
            archives = pkg.build_all_packages(output_dir=tmp)
            with zipfile.ZipFile(archives["Windows"], "r") as zf:
                names = sorted(zf.namelist())
                expected = sorted(
                    f"UTAR-Timetable-Bot-Windows/{name}"
                    for name in pkg.COMMON_FILES + pkg.PACKAGES["Windows"]["extra_files"]
                )
                self.assertEqual(names, expected)
                for name in names:
                    self.assertNotIn("config.json", name)
                    self.assertNotIn(".venv", name)
                    self.assertNotIn("__pycache__", name)
                    self.assertFalse(name.endswith(".md"))
                    self.assertFalse(name.endswith(".command"))

                self.assertIn("UTAR-Timetable-Bot-Windows/Manuals/User Manual.html", names)
                self.assertIn("UTAR-Timetable-Bot-Windows/Manuals/User Manual (中文).pdf", names)
                self.assertIn("UTAR-Timetable-Bot-Windows/Manuals/User Manual (English).pdf", names)

                for bat_name in ("Windows Install/Install UTAR Bot.bat", "Windows Install/Run UTAR Bot.bat"):
                    data = zf.read(f"UTAR-Timetable-Bot-Windows/{bat_name}")
                    self.assertIn(b"\r\n", data)
                    self.assertIn(b"bid_timetable_bot_V2.py", data)

    def test_macos_zip_contents_lf_and_executable_mode(self):
        with tempfile.TemporaryDirectory() as tmp:
            archives = pkg.build_all_packages(output_dir=tmp)
            with zipfile.ZipFile(archives["macOS"], "r") as zf:
                names = sorted(zf.namelist())
                expected = sorted(
                    f"UTAR-Timetable-Bot-macOS/{name}"
                    for name in pkg.COMMON_FILES + pkg.PACKAGES["macOS"]["extra_files"]
                )
                self.assertEqual(names, expected)
                for name in names:
                    self.assertNotIn("config.json", name)
                    self.assertNotIn(".venv", name)
                    self.assertNotIn("__pycache__", name)
                    self.assertFalse(name.endswith(".md"))
                    self.assertFalse(name.endswith(".bat"))

                self.assertIn("UTAR-Timetable-Bot-macOS/Manuals/User Manual.html", names)
                self.assertIn("UTAR-Timetable-Bot-macOS/Manuals/User Manual (中文).pdf", names)
                self.assertIn("UTAR-Timetable-Bot-macOS/Manuals/User Manual (English).pdf", names)

                for cmd_name in ("Mac Install/Install UTAR Bot.command", "Mac Install/Run UTAR Bot.command"):
                    arcname = f"UTAR-Timetable-Bot-macOS/{cmd_name}"
                    data = zf.read(arcname)
                    self.assertNotIn(b"\r\n", data)
                    self.assertIn(b"ROOT_DIR", data)
                    info = zf.getinfo(arcname)
                    self.assertEqual(info.create_system, 3)
                    self.assertEqual((info.external_attr >> 16) & 0o777, 0o755)

    def test_dual_language_html_and_pdf_manuals(self):
        manuals_dir = pathlib.Path(pkg.BASE_DIR) / "Manuals"
        html = (manuals_dir / "User Manual.html").read_text(encoding="utf-8")
        self.assertIn("mode-zh", html)
        self.assertIn("mode-en", html)
        self.assertIn("TTAP", html)
        self.assertIn("https://get-ttap.surge.sh/", html)
        self.assertIn("风险声明", html)
        self.assertIn("Risk Declaration", html)
        self.assertIn("Windows Install", html)
        self.assertIn("Mac Install", html)
        self.assertIn("优先级", html)
        self.assertIn("Priority", html)

        for pdf_name in ("User Manual (中文).pdf", "User Manual (English).pdf"):
            pdf_bytes = (manuals_dir / pdf_name).read_bytes()
            self.assertTrue(pdf_bytes.startswith(b"%PDF-"), f"{pdf_name} missing %PDF- header")
            self.assertGreater(len(pdf_bytes), 10_000, f"{pdf_name} unexpectedly small")


if __name__ == "__main__":
    unittest.main()
