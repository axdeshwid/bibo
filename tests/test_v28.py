"""Tests for the v2.8.0 project templates, doctor and packaging wrappers."""

from __future__ import annotations

import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
KINDS = ("cli", "web", "api", "gui", "game2d", "game3d", "mobile", "ml")
TESTED_KINDS = ("cli", "web", "api", "game2d", "game3d", "ml")


def cli(*args: str, cwd=None, timeout: int = 90, env_extra=None) -> subprocess.CompletedProcess[str]:
    env = os.environ.copy()
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONUTF8"] = "1"
    existing = env.get("PYTHONPATH", "")
    env["PYTHONPATH"] = str(PROJECT_ROOT) + (os.pathsep + existing if existing else "")
    if env_extra:
        env.update(env_extra)
    return subprocess.run(
        [sys.executable, "-m", "bibo", *args],
        cwd=str(cwd or PROJECT_ROOT),
        capture_output=True,
        text=True,
        encoding="utf-8",
        env=env,
        timeout=timeout,
    )


class NewProjectTests(unittest.TestCase):
    def test_new_list_help_and_errors(self):
        listed = cli("new", "--list")
        self.assertEqual(listed.returncode, 0, listed.stderr)
        for kind in KINDS:
            self.assertIn(kind, listed.stdout)
        helped = cli("new", "--help")
        self.assertEqual(helped.returncode, 0)
        self.assertIn("bibo new <kind> <folder>", helped.stdout)
        self.assertEqual(cli("new").returncode, 2)
        missing = cli("new", "cli")
        self.assertEqual(missing.returncode, 2)
        self.assertIn("usage: bibo new <kind> <folder>", missing.stderr)
        with tempfile.TemporaryDirectory() as folder:
            unknown = cli("new", "bogus", str(Path(folder) / "project"))
            self.assertEqual(unknown.returncode, 2)
            self.assertIn("unknown project kind 'bogus'", unknown.stderr)
            target = Path(folder) / "not-empty"
            target.mkdir()
            (target / "file.txt").write_text("x", encoding="utf-8")
            busy = cli("new", "cli", str(target))
            self.assertEqual(busy.returncode, 2)
            self.assertIn("is not empty", busy.stderr)
            file_target = Path(folder) / "file-target"
            file_target.write_text("x", encoding="utf-8")
            not_folder = cli("new", "cli", str(file_target))
            self.assertEqual(not_folder.returncode, 2)
            self.assertIn("is not a folder", not_folder.stderr)

    def test_all_templates_create_expected_files(self):
        required = {
            "cli": ["README.md", "lib.bibo", "main.bibo", "tests/test_lib.bibo"],
            "web": ["README.md", "app.bibo", "main.bibo", "tests/test_app.bibo"],
            "api": ["README.md", "app.bibo", "main.bibo", "tests/test_app.bibo"],
            "gui": ["README.md", "main.bibo"],
            "game2d": ["README.md", "lib.bibo", "main.bibo", "tests/test_lib.bibo"],
            "game3d": ["README.md", "lib.bibo", "main.bibo", "tests/test_lib.bibo"],
            "mobile": ["README.md", "main.py", "main.bibo", "buildozer.spec"],
            "ml": ["README.md", "lib.bibo", "main.bibo", "tests/test_ml.bibo"],
        }
        with tempfile.TemporaryDirectory() as folder:
            for kind in KINDS:
                with self.subTest(kind=kind):
                    target = Path(folder) / kind
                    created = cli("new", kind, str(target))
                    self.assertEqual(created.returncode, 0, created.stdout + created.stderr)
                    self.assertIn(f"Created {kind} project", created.stdout)
                    for relative in required[kind]:
                        self.assertTrue((target / relative).is_file(), msg=f"{kind}: missing {relative}")

    def test_template_tests_run_for_testable_kinds(self):
        with tempfile.TemporaryDirectory() as folder:
            for kind in TESTED_KINDS:
                with self.subTest(kind=kind):
                    target = Path(folder) / kind
                    created = cli("new", kind, str(target))
                    self.assertEqual(created.returncode, 0, created.stdout + created.stderr)
                    tested = cli("test", cwd=target)
                    self.assertEqual(tested.returncode, 0, tested.stdout + tested.stderr)
                    self.assertIn("0 failed.", tested.stdout)

    def test_template_entry_points(self):
        with tempfile.TemporaryDirectory() as folder:
            cli_target = Path(folder) / "cli"
            cli("new", "cli", str(cli_target))
            ran = cli("run", "main.bibo", "Ada", cwd=cli_target)
            self.assertEqual(ran.returncode, 0, ran.stderr)
            self.assertEqual(ran.stdout.strip(), "Hello, Ada!")
            ml_target = Path(folder) / "ml"
            cli("new", "ml", str(ml_target))
            ran = cli("run", "main.bibo", cwd=ml_target)
            self.assertEqual(ran.returncode, 0, ran.stderr)
            self.assertIn("sum near 1: true", ran.stdout)
            self.assertIn("highest class: true", ran.stdout)
            mobile_target = Path(folder) / "mobile"
            cli("new", "mobile", str(mobile_target))
            compiled = subprocess.run(
                [sys.executable, "-m", "py_compile", str(mobile_target / "main.py")],
                capture_output=True,
                text=True,
                timeout=30,
            )
            self.assertEqual(compiled.returncode, 0, compiled.stderr)
            if shutil.which("kivy") is None and importlib.util.find_spec("kivy") is None:
                ran_mobile = cli("run", "main.bibo", cwd=mobile_target)
                self.assertEqual(ran_mobile.returncode, 0, ran_mobile.stderr)
                self.assertIn("Kivy is not installed", ran_mobile.stdout)

    def test_game_templates_run_headless(self):
        has_pygame = importlib.util.find_spec("pygame") is not None
        env = os.environ.copy()
        env["PYTHONIOENCODING"] = "utf-8"
        env["PYTHONUTF8"] = "1"
        env["PYTHONPATH"] = str(PROJECT_ROOT)
        with tempfile.TemporaryDirectory() as folder:
            for kind in ("game2d", "game3d"):
                with self.subTest(kind=kind):
                    target = Path(folder) / kind
                    cli("new", kind, str(target))
                    completed = subprocess.run(
                        [sys.executable, "-m", "bibo", "run", "main.bibo", "--headless"],
                        cwd=str(target),
                        capture_output=True,
                        text=True,
                        encoding="utf-8",
                        env=env,
                        timeout=60,
                    )
                    self.assertEqual(completed.returncode, 0, completed.stdout + completed.stderr)
                    if has_pygame:
                        self.assertIn(f"{kind} ok 60", completed.stdout)
                    else:
                        self.assertIn("pygame is not installed", completed.stdout)


class DoctorTests(unittest.TestCase):
    def test_doctor_json_and_text(self):
        result = cli("doctor", "--json")
        self.assertEqual(result.returncode, 0, result.stderr)
        report = json.loads(result.stdout)
        self.assertIn("bibo", report)
        self.assertTrue(report["python"]["ok"])
        self.assertEqual(report["python"]["required"], ">=3.10")
        packages = {item["name"]: item for item in report["packages"]}
        for name in ("tkinter", "numpy", "torch", "pygame", "PIL", "PyInstaller", "kivy"):
            self.assertIn(name, packages)
            self.assertIn("hint", packages[name])
        self.assertEqual(packages["numpy"]["available"], importlib.util.find_spec("numpy") is not None)
        tools = {item["name"]: item for item in report["tools"]}
        for name in ("git", "ffmpeg", "buildozer", "briefcase"):
            self.assertIn(name, tools)
        self.assertEqual(tools["git"]["available"], shutil.which("git") is not None)
        summary = report["summary"]
        self.assertEqual(summary["packages_available"] + summary["packages_missing"], len(packages))
        self.assertEqual(summary["tools_available"] + summary["tools_missing"], len(tools))

        text = cli("doctor")
        self.assertEqual(text.returncode, 0, text.stderr)
        self.assertIn("Bibo doctor", text.stdout)
        self.assertIn("Python", text.stdout)
        self.assertIn("Optional packages", text.stdout)
        self.assertIn("External tools", text.stdout)
        self.assertIn("numpy", text.stdout)
        self.assertIn("Summary:", text.stdout)

        strict = cli("doctor", "--strict")
        missing = summary["packages_missing"] > 0 or summary["tools_missing"] > 0
        self.assertEqual(strict.returncode, 1 if missing else 0)
        unknown = cli("doctor", "--bogus")
        self.assertEqual(unknown.returncode, 2)
        self.assertIn("unknown option", unknown.stderr)


class BuildTests(unittest.TestCase):
    def test_desktop_build_dry_run_and_errors(self):
        with tempfile.TemporaryDirectory() as folder:
            project = Path(folder) / "cli-app"
            cli("new", "cli", str(project))
            planned = cli("build", "desktop", str(project), "--name", "DemoWidget", "--dry-run")
            self.assertEqual(planned.returncode, 0, planned.stdout + planned.stderr)
            self.assertIn("Desktop build plan", planned.stdout)
            self.assertIn("PyInstaller", planned.stdout)
            self.assertIn("--name DemoWidget", planned.stdout)
            self.assertIn("--add-data", planned.stdout)
            self.assertIn("main.bibo", planned.stdout)
            self.assertIn("lib.bibo", planned.stdout)
            self.assertNotIn("test_lib.bibo", planned.stdout)
            self.assertIn("bibo_desktop_launcher.py", planned.stdout)
            launcher = project / "build" / "bibo_desktop_launcher.py"
            self.assertTrue(launcher.is_file())
            launcher_text = launcher.read_text(encoding="utf-8")
            self.assertIn("from bibo import run", launcher_text)
            self.assertIn("argv=sys.argv[1:]", launcher_text)

            windowed = cli("build", "desktop", str(project), "--windowed", "--dry-run")
            self.assertEqual(windowed.returncode, 0)
            self.assertIn("--windowed", windowed.stdout)

            bad_tool = cli("build", "desktop", str(project), "--tool", "buildozer")
            self.assertEqual(bad_tool.returncode, 2)
            self.assertIn("only for mobile builds", bad_tool.stderr)
            bad_release = cli("build", "desktop", str(project), "--release")
            self.assertEqual(bad_release.returncode, 2)
            bad_name = cli("build", "mobile", str(project), "--name", "X")
            self.assertEqual(bad_name.returncode, 2)
            self.assertIn("only for desktop builds", bad_name.stderr)
            missing_main = Path(folder) / "empty"
            missing_main.mkdir()
            failed = cli("build", "desktop", str(missing_main), "--dry-run")
            self.assertEqual(failed.returncode, 2)
            self.assertIn("needs main.bibo", failed.stderr)
            if importlib.util.find_spec("PyInstaller") is None:
                real = cli("build", "desktop", str(project), "--name", "DemoWidget")
                self.assertEqual(real.returncode, 2)
                self.assertIn("PyInstaller is not installed", real.stderr)

    def test_mobile_build_dry_run_and_errors(self):
        with tempfile.TemporaryDirectory() as folder:
            project = Path(folder) / "mobile-app"
            cli("new", "mobile", str(project))
            planned = cli("build", "mobile", str(project), "--dry-run")
            self.assertEqual(planned.returncode, 0, planned.stdout + planned.stderr)
            self.assertIn("Mobile build plan", planned.stdout)
            self.assertIn("Buildozer", planned.stdout)
            self.assertIn("android", planned.stdout)
            self.assertIn("debug", planned.stdout)
            self.assertIn("bin", planned.stdout)

            release = cli("build", "mobile", str(project), "--release", "--dry-run")
            self.assertEqual(release.returncode, 0)
            self.assertIn("release", release.stdout)

            briefcase_missing = cli("build", "mobile", str(project), "--tool", "briefcase", "--dry-run")
            self.assertEqual(briefcase_missing.returncode, 2)
            self.assertIn("needs pyproject.toml", briefcase_missing.stderr)
            (project / "pyproject.toml").write_text("[project]\nname = \"demo\"\n", encoding="utf-8")
            briefcase_plan = cli("build", "mobile", str(project), "--tool", "briefcase", "--release", "--dry-run")
            self.assertEqual(briefcase_plan.returncode, 0, briefcase_plan.stdout + briefcase_plan.stderr)
            self.assertIn("Briefcase", briefcase_plan.stdout)
            self.assertIn("create", briefcase_plan.stdout)
            self.assertIn("build", briefcase_plan.stdout)
            self.assertIn("package", briefcase_plan.stdout)

            wrong_tool = cli("build", "mobile", str(project), "--tool", "nope")
            self.assertEqual(wrong_tool.returncode, 2)
            self.assertIn("--tool must be", wrong_tool.stderr)

            if shutil.which("buildozer") is None:
                real = cli("build", "mobile", str(project))
                self.assertEqual(real.returncode, 2)
                self.assertIn("Buildozer is not installed", real.stderr)

    def test_desktop_build_invokes_pyinstaller_module(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            fake = root / "fake_pyinstaller"
            (fake / "PyInstaller").mkdir(parents=True)
            (fake / "PyInstaller" / "__init__.py").write_text("", encoding="utf-8")
            (fake / "PyInstaller" / "__main__.py").write_text(
                "import sys\nprint('FAKE_PYINSTALLER', ' '.join(sys.argv[1:]))\nsys.exit(0)\n",
                encoding="utf-8",
            )
            project = root / "demo"
            cli("new", "cli", str(project))
            py_path = str(fake) + os.pathsep + str(PROJECT_ROOT)
            built = cli(
                "build", "desktop", str(project), "--name", "FakeApp", "--windowed",
                env_extra={"PYTHONPATH": py_path},
            )
            self.assertEqual(built.returncode, 0, built.stdout + built.stderr)
            self.assertIn("Desktop build finished", built.stdout)
            self.assertIn("FAKE_PYINSTALLER", built.stdout)
            self.assertIn("--onefile", built.stdout)
            self.assertIn("--name FakeApp", built.stdout)
            self.assertIn("--windowed", built.stdout)
            self.assertIn("main.bibo", built.stdout)
            self.assertIn("lib.bibo", built.stdout)
            self.assertNotIn("test_lib.bibo", built.stdout)

            failing = root / "fake_fail"
            (failing / "PyInstaller").mkdir(parents=True)
            (failing / "PyInstaller" / "__init__.py").write_text("", encoding="utf-8")
            (failing / "PyInstaller" / "__main__.py").write_text(
                "import sys\nprint('pyinstaller broke', file=sys.stderr)\nsys.exit(3)\n",
                encoding="utf-8",
            )
            failed = cli(
                "build", "desktop", str(project), "--name", "FakeApp",
                env_extra={"PYTHONPATH": str(failing) + os.pathsep + str(PROJECT_ROOT)},
            )
            self.assertEqual(failed.returncode, 3)
            self.assertIn("PyInstaller failed with exit code 3.", failed.stderr)
            self.assertIn("pyinstaller broke", failed.stderr)

    def test_mobile_build_invokes_fake_tools(self):
        def make_tool(directory: Path, name: str, label: str, code: int) -> None:
            directory.mkdir(parents=True, exist_ok=True)
            if os.name == "nt":
                path = directory / f"{name}.cmd"
                path.write_text(
                    f"@echo off\r\necho {label} %*\r\nexit /b {code}\r\n",
                    encoding="utf-8",
                )
            else:
                path = directory / name
                path.write_text(f'#!/bin/sh\necho {label} "$@"\nexit {code}\n', encoding="utf-8")
                path.chmod(0o755)

        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            project = root / "mobile-app"
            cli("new", "mobile", str(project))
            ok_bin = root / "ok-bin"
            make_tool(ok_bin, "buildozer", "FAKE_BUILDOZER", 0)
            make_tool(ok_bin, "briefcase", "FAKE_BRIEFCASE", 0)
            env = {"PATH": str(ok_bin) + os.pathsep + os.environ.get("PATH", "")}
            debug = cli("build", "mobile", str(project), env_extra=env)
            self.assertEqual(debug.returncode, 0, debug.stdout + debug.stderr)
            self.assertIn("FAKE_BUILDOZER -y android debug", debug.stdout)
            self.assertIn("Mobile build finished", debug.stdout)
            release = cli("build", "mobile", str(project), "--release", env_extra=env)
            self.assertEqual(release.returncode, 0, release.stdout + release.stderr)
            self.assertIn("FAKE_BUILDOZER -y android release", release.stdout)

            (project / "pyproject.toml").write_text("[project]\nname = \"demo\"\n", encoding="utf-8")
            briefcase = cli("build", "mobile", str(project), "--tool", "briefcase", "--release", env_extra=env)
            self.assertEqual(briefcase.returncode, 0, briefcase.stdout + briefcase.stderr)
            for step in ("create", "build", "package"):
                self.assertIn(f"FAKE_BRIEFCASE {step}", briefcase.stdout)
            self.assertIn("Mobile build finished", briefcase.stdout)

            fail_bin = root / "fail-bin"
            make_tool(fail_bin, "buildozer", "FAKE_BAD_BUILDOZER", 3)
            make_tool(fail_bin, "briefcase", "FAKE_BAD_BRIEFCASE", 3)
            fail_env = {"PATH": str(fail_bin) + os.pathsep + os.environ.get("PATH", "")}
            bad = cli("build", "mobile", str(project), env_extra=fail_env)
            self.assertEqual(bad.returncode, 3)
            self.assertIn("Buildozer failed with exit code 3.", bad.stderr)
            bad_briefcase = cli("build", "mobile", str(project), "--tool", "briefcase", env_extra=fail_env)
            self.assertEqual(bad_briefcase.returncode, 3)
            self.assertIn("Briefcase failed with exit code 3.", bad_briefcase.stderr)

    def test_missing_tool_messages_without_mocks_in_path(self):
        from unittest import mock

        from bibo import devtools

        with tempfile.TemporaryDirectory() as folder:
            project = Path(folder) / "missing-tools"
            cli("new", "mobile", str(project))
            with mock.patch("bibo.devtools.importlib.util.find_spec", return_value=None):
                planned_code, planned = devtools.build_desktop(project, name="Demo", dry_run=True)
                real_code, real = devtools.build_desktop(project, name="Demo")
            self.assertEqual(planned_code, 0)
            self.assertIn("PyInstaller is not installed. Install it with: python -m pip install pyinstaller", planned)
            self.assertEqual(real_code, 2)
            self.assertEqual(real, "Error: PyInstaller is not installed. Install it with: python -m pip install pyinstaller\n")

            (project / "pyproject.toml").write_text("[project]\nname = \"demo\"\n", encoding="utf-8")
            with mock.patch("bibo.devtools.shutil.which", return_value=None):
                plan_code, plan = devtools.build_mobile(project, dry_run=True)
                debug_code, debug = devtools.build_mobile(project)
                br_plan_code, br_plan = devtools.build_mobile(project, tool="briefcase", dry_run=True)
                br_code, br = devtools.build_mobile(project, tool="briefcase", release=True)
            self.assertEqual(plan_code, 0)
            self.assertIn("Buildozer: missing", plan)
            self.assertEqual(debug_code, 2)
            self.assertIn("Error: Buildozer is not installed. Install it with: python -m pip install buildozer", debug)
            self.assertEqual(br_plan_code, 0)
            self.assertIn("Briefcase: missing", br_plan)
            self.assertEqual(br_code, 2)
            self.assertIn("Error: Briefcase is not installed. Install it with: python -m pip install briefcase", br)

    def test_help_lists_new_commands(self):
        result = cli("--help")
        self.assertEqual(result.returncode, 0)
        self.assertIn("bibo new <kind> <folder>", result.stdout)
        self.assertIn("bibo doctor", result.stdout)
        self.assertIn("bibo build <desktop|mobile>", result.stdout)


if __name__ == "__main__":
    unittest.main()
