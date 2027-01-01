"""Tests for the Bibo IDE helpers, assets, CLI and (when a display exists) the Tk GUI."""

from __future__ import annotations

import os
import struct
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from bibo import ide_ui
from bibo.errors import BiboSyntaxError
from bibo.ide import (
    PACKAGE_ROOT,
    PROJECT_STARTER,
    PROJECTS_FOLDER_NAME,
    bibo_command,
    bibo_environment,
    completion_items,
    language_query,
    create_project,
    create_project_entry,
    default_projects_root,
    delete_project_entry,
    documents_directory,
    format_document,
    highlight_source,
    lint_diagnostics,
    matching_bracket,
    normalize_project_entry_name,
    outline_source,
    quick_open_files,
    rename_project_entry,
    search_project,
)

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEMO = 'fn add(a, b) {\n    return a + b\n}\n\nx = 2\ny = add(x, 5)\nprint("sum:", y)\n'


def cli(*args: str, timeout: int = 60) -> subprocess.CompletedProcess[str]:
    env = os.environ.copy()
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONUTF8"] = "1"
    env["PYTHONPATH"] = str(PROJECT_ROOT)
    return subprocess.run(
        [sys.executable, "-m", "bibo", *args],
        cwd=str(PROJECT_ROOT),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        env=env,
        timeout=timeout,
    )


def png_size(path: Path) -> tuple[int, int]:
    header = path.read_bytes()[:24]
    if header[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError("not a PNG")
    return struct.unpack(">II", header[16:24])


class IdeHelperTests(unittest.TestCase):
    def test_language_help_uses_unsaved_buffer_and_module_members(self):
        prefix, items = completion_items("import math\nmath.sq", None, 2, "math.sq")
        self.assertEqual(prefix, "sq")
        self.assertEqual(items[0]["label"], "sqrt")
        self.assertIn("sqrt(", items[0]["detail"])
        self.assertNotIn("print", [item["label"] for item in items])
        self.assertIn("print", language_query('print("abc")', None, 1, "pr", "hover")["contents"]["value"])
        local = "fn greet(name) { return name }\ngre"
        self.assertEqual(completion_items(local, None, 2, "gre")[1][0]["detail"], "fn greet(name)")
        self.assertEqual(language_query(DEMO, None, 6, "y = add", "definition")[0]["range"]["start"]["line"], 0)

    def test_token_colors_include_functions_and_variables(self):
        source = "fn add(value) { return value + 1 }"
        tokens = {source[span.start:span.end]: span.tag for span in highlight_source(source)}
        self.assertEqual(tokens["add"], "fn")
        self.assertEqual(tokens["value"], "var")
        self.assertTrue(set(tokens.values()).issubset(ide_ui.SYNTAX_COLORS))

    def test_highlight_spans(self):
        source = 'fn add(a, b) {\n    return a + b  # sum\n}\nprint("x # not comment", 1.5, f"v={a}")\n'
        spans = highlight_source(source)
        by_text = {}
        lines = source.split("\n")
        for span in spans:
            text = lines[span.line - 1][span.start : span.end]
            by_text.setdefault(text, span.tag)
        self.assertEqual(by_text["fn"], "kw")
        self.assertEqual(by_text["return"], "kw")
        self.assertEqual(by_text["print"], "bi")
        self.assertEqual(by_text["# sum"], "com")
        self.assertEqual(by_text['"x # not comment"'], "str")
        self.assertEqual(by_text['f"v={a}"'], "str")
        self.assertEqual(by_text["1.5"], "num")
        self.assertEqual(by_text["("], "br")
        self.assertEqual(by_text["+"], "op")
        self.assertNotIn("# not comment", by_text)

    def test_highlight_incomplete_source_does_not_crash(self):
        spans = highlight_source('print("unterminated\nif true {\n')
        self.assertTrue(any(span.tag == "str" for span in spans))
        self.assertTrue(any(span.tag == "kw" for span in spans))

    def test_outline_source(self):
        source = "x = 1\nfn add(a, b) {\n    return a + b\n}\nfn greet(name, greeting = \"hi\") {\n    return name\n}\n"
        items = outline_source(source)
        self.assertEqual([(item.name, item.line, item.detail) for item in items], [
            ("add", 2, "a, b"),
            ("greet", 5, "name, greeting=?"),
        ])
        self.assertEqual(outline_source("fn (\n"), [])
        self.assertEqual(outline_source("x = 1\n"), [])

    def test_lint_diagnostics(self):
        self.assertEqual(lint_diagnostics("x = 1\nprint(x)\n", "clean.bibo"), [])
        warnings = lint_diagnostics("import math\nx = 1\nprint(x)\n", "demo.bibo")
        self.assertEqual(len(warnings), 1)
        self.assertEqual((warnings[0].line, warnings[0].code, warnings[0].severity), (1, "W001", "warning"))
        self.assertIn("demo.bibo:1:1: warning W001", warnings[0].format("demo.bibo"))
        errors = lint_diagnostics("fn (\n", "bad.bibo")
        self.assertEqual(len(errors), 1)
        self.assertEqual((errors[0].code, errors[0].severity), ("E001", "error"))
        self.assertGreaterEqual(errors[0].line, 1)

    def test_format_document(self):
        self.assertEqual(format_document("x=1\n"), "x = 1\n")
        self.assertEqual(format_document("x = 1\n"), "x = 1\n")
        with self.assertRaises(BiboSyntaxError):
            format_document("fn (\n")

    def test_matching_bracket(self):
        source = 'print([1, {2: (3)}])\n# ] in comment\nprint("(")\n'
        self.assertEqual(matching_bracket(source, 1, 7), (1, 19))
        self.assertEqual(matching_bracket(source, 1, 19), (1, 7))
        self.assertEqual(matching_bracket(source, 1, 6), (1, 20))
        self.assertEqual(matching_bracket(source, 1, 15), (1, 17))
        self.assertIsNone(matching_bracket(source, 1, 1))
        self.assertIsNone(matching_bracket(source, 1, 8))
        self.assertIsNone(matching_bracket(source, 2, 3))
        self.assertIsNone(matching_bracket(source, 3, 8))
        self.assertIsNone(matching_bracket("x = (\n", 1, 5))

    def test_project_file_helpers(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "src").mkdir()
            (root / "node_modules").mkdir()
            (root / "node_modules" / "skip.js").write_text("needle\n", encoding="utf-8")
            (root / ".git").mkdir()
            (root / ".git" / "config").write_text("needle\n", encoding="utf-8")
            (root / "src" / "main.bibo").write_text("first line\nprint('needle')\n", encoding="utf-8")
            (root / "README.md").write_text("Needle docs\n", encoding="utf-8")
            (root / "image.png").write_bytes(b"\x89PNG")
            files = quick_open_files(root)
            self.assertIn("src/main.bibo", files)
            self.assertIn("README.md", files)
            self.assertNotIn("image.png", files)
            self.assertNotIn("node_modules/skip.js", files)
            self.assertNotIn(".git/config", files)
            matches = search_project(root, "needle")
            self.assertEqual([(match.rel_path, match.line, match.col) for match in matches], [
                ("README.md", 1, 1),
                ("src/main.bibo", 2, 8),
            ])
            self.assertEqual(matches[1].text, "print('needle')")
            self.assertEqual(search_project(root, "Needle", match_case=True)[0].rel_path, "README.md")
            self.assertEqual(search_project(root, "NEEDLE", match_case=True), [])
            self.assertEqual(len(search_project(root, "needle", max_results=1)), 1)
            self.assertEqual(search_project(root, ""), [])
            self.assertEqual(search_project(root / "missing", "needle"), [])

    def test_project_entry_helpers(self):
        self.assertEqual(normalize_project_entry_name("hello"), ("hello.bibo", None))
        self.assertEqual(normalize_project_entry_name("hello.bibo"), ("hello.bibo", None))
        self.assertEqual(normalize_project_entry_name("notes", is_folder=True), ("notes", None))
        for name in ("", "   ", "a/b", "a\\b", "bad:name", "what?", "trail.", "CON", "nul.txt"):
            clean, error = normalize_project_entry_name(name, is_folder=False)
            self.assertIsNone(clean, msg=name)
            self.assertIsNotNone(error, msg=name)
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            created = create_project_entry(root, "fresh")
            self.assertEqual(created.name, "fresh.bibo")
            self.assertTrue(created.is_file())
            self.assertEqual(created.read_text(encoding="utf-8"), "")
            with self.assertRaises(FileExistsError):
                create_project_entry(root, "fresh.bibo")
            folder_path = create_project_entry(root, "notes", is_folder=True)
            self.assertTrue(folder_path.is_dir())
            nested = create_project_entry(folder_path, "inside")
            self.assertEqual(nested.parent, folder_path)
            renamed = rename_project_entry(created, "renamed")
            self.assertEqual(renamed.name, "renamed.bibo")
            self.assertFalse(created.exists())
            self.assertTrue(renamed.is_file())
            with self.assertRaises(ValueError):
                rename_project_entry(renamed, "bad/name")
            other = create_project_entry(root, "other")
            with self.assertRaises(FileExistsError):
                rename_project_entry(renamed, other.name)
            delete_project_entry(other)
            with self.assertRaises(NotADirectoryError):
                create_project_entry(root / "missing", "x.bibo")
            delete_project_entry(folder_path)
            self.assertFalse(folder_path.exists())
            delete_project_entry(renamed)
            self.assertFalse(renamed.exists())

    def test_project_helpers_and_starter(self):
        docs = documents_directory()
        self.assertTrue(docs.is_absolute())
        self.assertEqual(default_projects_root(), docs / PROJECTS_FOLDER_NAME)
        self.assertIn("fn main()", PROJECT_STARTER)
        self.assertEqual(format_document(PROJECT_STARTER), PROJECT_STARTER)
        self.assertTrue(any(span.tag == "kw" for span in highlight_source(PROJECT_STARTER)))
        self.assertEqual([entry.name for entry in outline_source(PROJECT_STARTER)], ["main"])
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder) / "Bibo"
            project, main_path = create_project(root, "ilk-projem")
            self.assertEqual(project, root / "ilk-projem")
            self.assertEqual(main_path, project / "main.bibo")
            self.assertEqual(main_path.read_text(encoding="utf-8"), PROJECT_STARTER)
            with self.assertRaises(FileExistsError):
                create_project(root, "ilk-projem")
            for bad in ("", "bad/name", "bad\\name", "CON", "trail."):
                with self.assertRaises(ValueError, msg=bad):
                    create_project(root, bad)
            self.assertEqual(sorted(p.name for p in root.iterdir()), ["ilk-projem"])
            # A project starter actually runs with the Bibo CLI.
            done = cli("run", str(main_path))
            self.assertEqual(done.returncode, 0, done.stderr)
            self.assertIn("Hello, Bibo!", done.stdout)

    def test_bibo_command_environment(self):
        command = bibo_command(["run", "x.bibo"])
        self.assertEqual(command[0], sys.executable)
        self.assertEqual(command[1:4], ["-m", "bibo", "run"])
        env = bibo_environment()
        self.assertEqual(env["PYTHONUTF8"], "1")
        self.assertIn(str(PACKAGE_ROOT), env["PYTHONPATH"].split(os.pathsep))

    def test_logo_and_icons_are_shipped(self):
        self.assertTrue((ide_ui.ASSETS_DIR / "bibo.ico").is_file())
        for size in (24, 48, 64, 96, 128):
            path = ide_ui.ASSETS_DIR / f"logo-{size}.png"
            self.assertTrue(path.is_file(), path.name)
            self.assertEqual(png_size(path), (size, size))
        for name in (
            "run", "debug", "stop", "save", "search", "explorer", "docs", "file-bibo", "folder",
            "folder-open", "close", "error", "warning", "terminal", "output", "problems", "gear",
            "step-over", "step-into", "play-continue", "restart", "collapse", "refresh", "symbol",
        ):
            path = ide_ui.ICONS_DIR / f"{name}.png"
            self.assertTrue(path.is_file(), path.name)
            self.assertEqual(png_size(path), (20, 20))

    def test_ide_cli_help_and_errors(self):
        helped = cli("ide", "--help")
        self.assertEqual(helped.returncode, 0)
        self.assertIn("bibo ide", helped.stdout)
        self.assertIn("--folder", helped.stdout)
        self.assertIn("F8", helped.stdout)
        main_help = cli("--help")
        self.assertEqual(main_help.returncode, 0)
        self.assertIn("bibo ide [file.bibo]", main_help.stdout)
        self.assertIn("bibo repl", main_help.stdout)
        self.assertEqual(cli("ide", "--bogus").returncode, 2)
        self.assertEqual(cli("ide", "missing-file.bibo").returncode, 2)
        self.assertEqual(cli("ide", "--folder").returncode, 2)
        self.assertEqual(cli("ide", "--folder", "no-such-folder").returncode, 2)
        self.assertEqual(cli("ide", "a.bibo", "b.bibo").returncode, 2)


def _process_events(root):
    """Give Tk a bounded event turn even when Aqua keeps posting redraws."""
    import tkinter as tk

    done = tk.BooleanVar(master=root)
    root.after(20, done.set, True)
    root.wait_variable(done)


class IdeGuiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        try:
            import tkinter as tk

            root = tk.Tk()
            root.withdraw()
            _process_events(root)
            root.destroy()
        except Exception as error:  # noqa: BLE001
            raise unittest.SkipTest(f"Tk display is not available: {error}")

    def make_ide(self, *, initial_path: Path | None = None, initial_folder: Path | None = None):
        import tkinter as tk
        import tkinter.filedialog as filedialog
        import tkinter.messagebox as messagebox
        from tkinter import ttk

        from bibo.ide import BiboIDE

        root = tk.Tk()
        root.withdraw()
        ide = BiboIDE(
            root,
            tk,
            ttk,
            filedialog,
            messagebox,
            initial_path=initial_path,
            state_path=None,
            initial_folder=initial_folder,
        )
        self.addCleanup(ide.close)
        return root, ide

    @staticmethod
    def pump(root, condition=lambda: True, timeout: float = 15.0) -> bool:
        deadline = time.time() + timeout
        while time.time() < deadline:
            _process_events(root)
            if condition():
                return True
        _process_events(root)
        return bool(condition())

    def project(self) -> tuple[tempfile.TemporaryDirectory[str], Path, Path]:
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        root = Path(folder.name)
        (root / "src").mkdir()
        main = root / "src" / "main.bibo"
        main.write_text(DEMO, encoding="utf-8")
        util = root / "src" / "util.bibo"
        util.write_text('fn square(x) {\n    return x * x\n}\n', encoding="utf-8")
        (root / "README.md").write_text("# Demo project\n\nBack to the docs\n", encoding="utf-8")
        return folder, root, main

    def test_tabs_editor_outline_minimap_and_save(self):
        _folder, root_dir, main = self.project()
        root, ide = self.make_ide(initial_path=main)
        _process_events(root)
        self.pump(root, lambda: bool(ide.doc and ide.doc.outline_items))
        self.assertEqual(root.title(), "main.bibo - Bibo IDE")
        self.assertEqual([item.label for item in ide.editor_tabs.items], ["main.bibo"])
        self.assertEqual([item.name for item in ide.outline_items], ["add"])
        self.assertEqual(ide.project_folder, main.parent.resolve())
        self.assertEqual(ide.project_tree.get_children(""), (str(main.parent.resolve()),))
        self.assertTrue(ide.text.tag_ranges("kw"))
        self.assertTrue(ide.minimap.find_withtag("code"))
        self.assertIn("Ln 1, Col", ide.status_var.get())
        self.assertIn("Bibo", ide.status_left_var.get())

        util = root_dir / "src" / "util.bibo"
        self.assertTrue(ide.load_file(util))
        _process_events(root)
        self.pump(root, lambda: ide.doc is not None and ide.doc.path == util.resolve() and bool(ide.doc.outline_items))
        self.assertEqual([item.label for item in ide.editor_tabs.items], ["main.bibo", "util.bibo"])
        self.assertEqual([item.name for item in ide.outline_items], ["square"])
        self.assertTrue(ide.load_file(main))
        _process_events(root)
        self.assertEqual(len(ide.doc_order), 2)
        self.assertEqual(ide.doc.path, main.resolve())
        self.assertTrue(ide.close_document(ide.doc_order[1]))
        _process_events(root)
        self.assertEqual([item.label for item in ide.editor_tabs.items], ["main.bibo"])

        # Editor features on the active document.
        ide._set_text("if true {")
        ide.text.mark_set("insert", "1.end")
        ide._on_return()
        self.assertEqual(ide._get_text(), "if true {\n    ")
        ide._set_text("if true {\n    x = 1")
        ide.text.mark_set("insert", "2.end")
        ide._on_return()
        self.assertEqual(ide._get_text(), "if true {\n    x = 1\n    ")
        ide._set_text("x = 1\ny = 2\n")
        ide.text.tag_add("sel", "1.0", "2.end")
        ide._indent_selection(False)
        self.assertEqual(ide._get_text(), "    x = 1\n    y = 2\n")
        ide.text.tag_add("sel", "1.0", "2.end")
        ide._indent_selection(True)
        self.assertEqual(ide._get_text(), "x = 1\ny = 2\n")
        ide.text.tag_add("sel", "1.0", "2.end")
        ide.toggle_comment()
        self.assertEqual(ide._get_text(), "# x = 1\n# y = 2\n")
        ide.text.tag_add("sel", "1.0", "2.end")
        ide.toggle_comment()
        self.assertEqual(ide._get_text(), "x = 1\ny = 2\n")
        ide._set_text("print([1, 2])\n")
        ide.text.mark_set("insert", "1.11")
        ide._update_cursor(ide.doc)
        self.assertTrue(ide.text.tag_ranges("match"))

        # Modified flag and Save.
        ide._set_text("x = 1\n")
        ide.dirty = False
        ide.text.insert("end", "y = 2\n")
        _process_events(root)
        self.assertTrue(ide.dirty)
        self.assertIn("*", root.title())
        self.assertTrue(ide.editor_tabs.items[0].dirty)
        self.assertTrue(ide.save_file())
        self.assertFalse(ide.dirty)
        self.assertEqual(main.read_text(encoding="utf-8"), "x = 1\ny = 2\n")
        # Closing the last editor returns to the Welcome page.
        self.assertTrue(ide.close_document())
        _process_events(root)
        self.assertEqual([item.label for item in ide.editor_tabs.items], ["Start"])
        self.assertEqual(ide.welcome_frame.winfo_manager(), "pack")
        self.assertEqual(root.title(), "Bibo IDE")

    def test_find_quick_open_lint_format_and_save_as(self):
        _folder, root_dir, main = self.project()
        root, ide = self.make_ide(initial_path=main)
        _process_events(root)
        self.pump(root, lambda: ide.doc is not None and bool(ide.doc.outline_items))

        # Find and replace inside the active buffer.
        ide.show_find_dialog()
        self.assertTrue(ide.find_bar.visible)
        ide.find_bar.find_var.set("a + b")
        ide.find_bar._find(True)
        _process_events(root)
        self.assertEqual(ide.text.get("sel.first", "sel.last"), "a + b")
        self.assertTrue(ide.text.tag_ranges("searchhit"))
        ide.find_bar.replace_var.set("total")
        ide.find_bar._replace_all()
        _process_events(root)
        self.assertIn("return total", ide._get_text())
        ide._close_find()
        self.assertFalse(ide.find_bar.visible)

        # Lint warnings and syntax errors populate the Problems panel.
        ide._set_text("import math\nx = 1\nprint(x)\n")
        ide.check_problems()
        _process_events(root)
        self.assertEqual([p.code for p in ide.problems], ["W001"])
        self.assertEqual(ide.problem_lines, {1: "warning"})
        self.assertEqual(ide.problems_status_var.get(), "1 problem(s) found.")
        self.assertEqual(ide.status_problems_var.get(), "1 problems")
        self.assertEqual(len(ide.problems_tree.get_children()), 1)
        self.assertEqual(ide.panel_tabs.items[1].label, "Problems (1)")
        row = ide.problems_tree.get_children()[0]
        self.assertEqual(str(ide.problems_tree.item(row, "values")[2]), "1")
        ide.problems_tree.selection_set(row)
        ide._on_problem_activate()
        _process_events(root)
        self.assertEqual(ide.text.index("insert"), "1.0")

        ide._set_text("fn (\n")
        ide.check_problems()
        _process_events(root)
        self.assertEqual([p.severity for p in ide.problems], ["error"])
        self.assertEqual(ide.problems_tree.item(ide.problems_tree.get_children()[0], "values")[3], "E001")
        ide.format_code()
        _process_events(root)
        self.assertEqual(ide._get_text(), "fn (\n")
        self.assertEqual(ide.problems[0].severity, "error")

        ide._set_text("x=1\n")
        _process_events(root)
        ide.format_code()
        _process_events(root)
        self.assertEqual(ide._get_text(), "x = 1\n")
        self.assertEqual(ide.problems, [])
        self.assertEqual(ide.problems_status_var.get(), "No problems found.")

        # Quick open filters the project and opens the chosen file.
        ide.show_quick_open()
        self.assertTrue(ide.quick_open.is_open)
        ide.quick_open._filter("util")
        self.assertEqual(len(ide.quick_open._filtered), 1)
        self.assertIn("util.bibo", ide.quick_open._filtered[0][0])
        ide.quick_open._choose()
        _process_events(root)
        self.assertEqual(ide.doc.path, (root_dir / "src" / "util.bibo").resolve())

        # Save As for a new untitled file.
        ide.new_file("print(1)\n")
        _process_events(root)
        self.assertEqual(ide.doc.title, "Untitled-1")
        target = root_dir / "saved.bibo"
        with mock.patch.object(ide.filedialog, "asksaveasfilename", return_value=str(target)):
            self.assertTrue(ide.save_file())
        self.assertEqual(target.read_text(encoding="utf-8"), "print(1)\n")
        self.assertEqual(ide.doc.path, target.resolve())
        self.assertEqual(ide.doc.title, "saved.bibo")

    def test_run_debug_terminal_and_panels(self):
        _folder, root_dir, main = self.project()
        root, ide = self.make_ide(initial_path=main)
        _process_events(root)
        self.pump(root, lambda: bool(ide.doc and ide.doc.outline_items))

        ide.run_program()
        self.assertTrue(
            self.pump(
                root,
                lambda: "sum: 7" in ide.output_text.get("1.0", "end")
                and "exited with code 0" in ide.output_text.get("1.0", "end"),
            )
        )
        self.assertTrue(ide.panel_visible)
        self.assertEqual(ide.bottom_container.winfo_manager(), "grid")
        self.assertEqual(ide.current_panel_tab, "output")
        self.assertIn("fast Python backend", ide.output_text.get("1.0", "end"))
        self.assertNotIn("\r", ide.output_text.get("1.0", "end"))
        self.assertIn("Program exited with code 0", ide.status_left_var.get())

        ide.run_program(use_vm=True)
        self.assertTrue(
            self.pump(
                root,
                lambda: "reference VM" in ide.output_text.get("1.0", "end")
                and "exited with code 0" in ide.output_text.get("1.0", "end"),
            )
        )

        # Integrated terminal (Bibo REPL child process).
        self.assertTrue(self.pump(root, lambda: "bibo> " in ide.shell_text.get("1.0", "end"), timeout=15))
        ide.show_panel("terminal")
        _process_events(root)
        self.assertEqual(ide.current_panel_tab, "terminal")
        ide.shell_entry.insert(0, "print(6 * 7)")
        ide._shell_send()
        self.assertTrue(self.pump(root, lambda: "42" in ide.shell_text.get("1.0", "end"), timeout=15))
        self.assertIn("print(6 * 7)", ide.shell_text.get("1.0", "end"))
        self.assertEqual(ide._shell_history, ["print(6 * 7)"])
        ide.toggle_panel()
        _process_events(root)
        self.assertFalse(ide.panel_visible)
        self.assertEqual(ide.bottom_container.winfo_manager(), "")
        ide.toggle_panel()
        _process_events(root)
        self.assertTrue(ide.panel_visible)
        self.assertEqual(ide.bottom_container.winfo_manager(), "grid")

        # Debugging: starts, runs to the breakpoint automatically and stops there.
        ide.load_file(main)
        _process_events(root)
        ide.jump_to(5, 1)
        ide.toggle_breakpoint()
        self.assertEqual(ide.breakpoints, {5})
        self.assertEqual(ide.breakpoints_list.size(), 1)
        self.assertIn("main.bibo:5", ide.breakpoints_list.get(0))
        ide.start_debug()
        self.assertTrue(
            self.pump(
                root,
                lambda: ide._debug_waiting
                and ide.debug_line == 5
                and "Paused at" in ide.debug_state_label.cget("text")
                and ide.debug_bar.winfo_manager() == "place",
                timeout=15,
            )
        )
        self.assertEqual(str(ide.debug_entry.cget("state")), "normal")
        self.assertIn("main.bibo:5", ide.debug_state_label.cget("text"))
        self.assertEqual(ide.status_debug_var.get(), "Debugging")
        self.assertIn("Stopped at main.bibo:5 [breakpoint]", ide.debug_text.get("1.0", "end"))
        ide._debug_send("next")
        self.assertTrue(
            self.pump(root, lambda: ide._debug_waiting and ide.debug_line == 6, timeout=15)
        )
        ide._debug_send("continue")
        self.assertTrue(
            self.pump(root, lambda: "[debugger exited with code 0]" in ide.debug_text.get("1.0", "end"), timeout=15)
        )
        self.assertFalse(ide._debug_waiting)
        self.assertEqual(ide.debug_bar.winfo_manager(), "")
        self.assertEqual(ide.status_debug_var.get(), "")
        self.assertTrue(all(doc.debug_line is None for doc in ide.documents.values()))

    def test_explorer_search_menus_sidebar_and_unsaved_flow(self):
        _folder, root_dir, main = self.project()
        root, ide = self.make_ide(initial_folder=root_dir)
        _process_events(root)
        self.pump(root, lambda: False, 0.2)
        self.assertEqual([item.label for item in ide.editor_tabs.items], ["Start"])
        self.assertEqual(ide.welcome_frame.winfo_manager(), "pack")
        root_iid = str(root_dir.resolve())
        children = ide.project_tree.get_children(root_iid)
        child_texts = {ide.project_tree.item(item, "text"): item for item in children}
        self.assertIn("src", child_texts)
        self.assertIn("README.md", child_texts)
        src_iid = child_texts["src"]
        self.assertTrue(ide.project_tree.exists(f"{src_iid}::dummy"))
        ide._on_tree_open_by_iid(src_iid)
        src_children = {ide.project_tree.item(item, "text"): item for item in ide.project_tree.get_children(src_iid)}
        self.assertIn("main.bibo", src_children)
        ide.project_tree.selection_set(src_children["main.bibo"])
        ide._on_tree_activate()
        _process_events(root)
        self.assertEqual(ide.doc.path, main.resolve())
        self.assertEqual(ide.welcome_frame.winfo_manager(), "")

        # Project search view opens the selected hit at its line.
        ide.show_sidebar_view("search")
        ide.search_entry.insert(0, "return")
        ide._run_search_view()
        _process_events(root)
        self.assertEqual(len(ide.search_tree.get_children()), 2)
        self.assertIn("results in 2 files", ide.search_status.cget("text"))
        first_file = ide.search_tree.get_children()[0]
        first_match = ide.search_tree.get_children(first_file)[0]
        ide.search_tree.selection_set(first_match)
        ide._on_search_result_activate()
        _process_events(root)
        self.assertIsNotNone(ide.doc)
        self.assertIn(ide.doc.path.name, ("main.bibo", "util.bibo"))

        # Sidebar views and menus.
        ide.show_sidebar_view("run")
        self.assertEqual(ide.current_sidebar, "run")
        ide.show_sidebar_view("docs")
        self.assertEqual(ide.current_sidebar, "docs")
        ide.show_sidebar_view("explorer")
        self.assertEqual(ide.current_sidebar, "explorer")
        ide.toggle_sidebar()
        _process_events(root)
        self.assertFalse(ide.sidebar_visible)
        self.assertEqual(ide.sidebar.winfo_manager(), "")
        ide.toggle_sidebar()
        _process_events(root)
        self.assertEqual(ide.sidebar.winfo_manager(), "grid")
        self.assertIn("Run Active File", [item.label for item in ide._make_menu_items("Run")])
        self.assertIn("Debug on VM", [item.label for item in ide._make_menu_items("Run")])
        self.assertIn("Toggle Side Bar", [item.label for item in ide._make_menu_items("View")])
        ide._open_menu("File", ide.menu_buttons["File"])
        _process_events(root)
        self.assertIsNotNone(ide.popup_menu.window)
        ide.popup_menu.close()
        self.assertIsNone(ide.popup_menu.window)

        # Unsaved-changes flow: cancel keeps the editor, discard and save close it.
        ide._set_text("changed\n")
        ide.dirty = True
        with mock.patch("bibo.ide.ui.show_dialog", return_value="cancel"):
            self.assertFalse(ide.close_document())
        self.assertIn(ide.doc.id, ide.documents)
        with mock.patch("bibo.ide.ui.show_dialog", return_value="discard"):
            self.assertTrue(ide.close_document())
        self.assertEqual(ide.doc_order, [])
        self.assertEqual(ide.welcome_frame.winfo_manager(), "pack")

        self.assertTrue(ide.load_file(main))
        _process_events(root)
        ide._set_text("saved by dialog\n")
        ide.dirty = True
        with mock.patch("bibo.ide.ui.show_dialog", return_value="save"):
            self.assertTrue(ide.close_document())
        self.assertEqual(main.read_text(encoding="utf-8"), "saved by dialog\n")
        self.assertEqual(ide.doc_order, [])

    def test_explorer_creates_renames_and_deletes_files(self):
        _folder, root_dir, main = self.project()
        root, ide = self.make_ide(initial_path=main)
        _process_events(root)
        project = ide.project_folder
        self.assertEqual(project, main.parent.resolve())

        # Double-click on empty Explorer space starts a new file in the project.
        with mock.patch.object(ide.project_tree, "identify_row", return_value=""):
            ide._on_tree_double_click(SimpleNamespace(x=5, y=5, x_root=50, y_root=50))
        self.assertIsNotNone(ide._inline_entry)
        self.assertIsNotNone(ide._inline_state)
        ide._inline_entry.delete(0, "end")
        ide._inline_entry.insert(0, "fresh")
        ide._commit_inline_entry()
        _process_events(root)
        fresh = project / "fresh.bibo"
        self.assertTrue(fresh.is_file())
        self.assertIsNone(ide._inline_entry)
        self.assertEqual(ide.doc.path, fresh.resolve())
        self.assertIn("fresh.bibo", [item.label for item in ide.editor_tabs.items])
        self.assertTrue(ide.project_tree.exists(str(fresh.resolve())))
        self.assertIn("Created file fresh.bibo", ide.status_left_var.get())
        self.assertTrue(ide.close_document())
        _process_events(root)

        # Header action: new folder, then a new file inside that folder.
        ide.new_folder_in_explorer()
        self.assertIsNotNone(ide._inline_entry)
        ide._inline_entry.insert(0, "notes")
        ide._commit_inline_entry()
        _process_events(root)
        notes = project / "notes"
        self.assertTrue(notes.is_dir())
        self.assertIn("Created folder notes", ide.status_left_var.get())
        ide.new_file_in_explorer(notes)
        ide._inline_entry.insert(0, "inside.bibo")
        ide._commit_inline_entry()
        _process_events(root)
        inside = notes / "inside.bibo"
        self.assertTrue(inside.is_file())
        self.assertEqual(ide.doc.path, inside.resolve())
        self.assertTrue(ide.project_tree.exists(str(notes.resolve())))
        self.assertTrue(ide.project_tree.exists(str(inside.resolve())))

        # Escape cancels an inline entry without creating anything.
        ide.new_file_in_explorer(notes)
        ide._inline_entry.insert(0, "cancelled.bibo")
        ide._cancel_inline_entry()
        _process_events(root)
        self.assertFalse((notes / "cancelled.bibo").exists())
        self.assertIsNone(ide._inline_entry)

        # Invalid names keep the entry open and report an error.
        ide.new_file_in_explorer(notes)
        ide._inline_entry.delete(0, "end")
        ide._inline_entry.insert(0, "bad/name")
        with mock.patch("bibo.ide.ui.show_dialog", return_value="ok"):
            ide._commit_inline_entry()
        _process_events(root)
        self.assertIsNotNone(ide._inline_entry)
        self.assertIsNotNone(ide._inline_state)
        self.assertIn("Explorer:", ide.status_left_var.get())
        ide._cancel_inline_entry()
        _process_events(root)

        # Rename a file: the open document and tab follow the new path.
        ide.rename_in_explorer(inside)
        self.assertIsNotNone(ide._inline_entry)
        self.assertEqual(ide._inline_entry.get(), "inside.bibo")
        ide._inline_entry.delete(0, "end")
        ide._inline_entry.insert(0, "renamed")
        ide._commit_inline_entry()
        _process_events(root)
        renamed = notes / "renamed.bibo"
        self.assertFalse(inside.exists())
        self.assertTrue(renamed.is_file())
        self.assertEqual(ide.doc.path, renamed.resolve())
        self.assertIn("renamed.bibo", [item.label for item in ide.editor_tabs.items])
        self.assertIn("Renamed to renamed.bibo", ide.status_left_var.get())

        # Rename the folder: the open document path moves with it.
        ide.rename_in_explorer(notes)
        self.assertEqual(ide._inline_entry.get(), "notes")
        ide._inline_entry.delete(0, "end")
        ide._inline_entry.insert(0, "docs")
        ide._commit_inline_entry()
        _process_events(root)
        docs = project / "docs"
        self.assertFalse(notes.exists())
        self.assertTrue((docs / "renamed.bibo").is_file())
        self.assertEqual(ide.doc.path, (docs / "renamed.bibo").resolve())
        self.assertIn("renamed.bibo", [item.label for item in ide.editor_tabs.items])

        # Delete asks for confirmation; Cancel keeps the file, Delete removes it and closes clean tabs.
        with mock.patch("bibo.ide.ui.show_dialog", return_value="cancel"):
            ide.delete_in_explorer(docs / "renamed.bibo")
        self.assertTrue((docs / "renamed.bibo").is_file())
        with mock.patch("bibo.ide.ui.show_dialog", return_value="delete"):
            ide.delete_in_explorer(docs / "renamed.bibo")
        _process_events(root)
        self.assertFalse((docs / "renamed.bibo").exists())
        labels = [item.label for item in ide.editor_tabs.items]
        self.assertNotIn("renamed.bibo", labels)
        self.assertIn("main.bibo", labels)
        self.assertEqual(ide.doc.path, main.resolve())
        with mock.patch("bibo.ide.ui.show_dialog", return_value="delete"):
            ide.delete_in_explorer(docs)
        _process_events(root)
        self.assertFalse(docs.exists())

        # Context menu opens on empty space and the File menu has project creation entries.
        ide._on_tree_context_menu(SimpleNamespace(x=5, y=5, x_root=100, y_root=100))
        _process_events(root)
        self.assertIsNotNone(ide.popup_menu.window)
        ide.popup_menu.close()
        file_labels = [item.label for item in ide._make_menu_items("File")]
        self.assertIn("New File in Project Folder", file_labels)
        self.assertIn("New Folder in Project Folder", file_labels)

    def test_new_project_and_projects_folder(self):
        with tempfile.TemporaryDirectory() as folder:
            projects_root = Path(folder) / "Bibo"
            root, ide = self.make_ide()
            _process_events(root)
            calls: dict[str, object] = {}
            choice: dict[str, object] = {"result": None}

            def fake_dialog(_root, _tk, title, prompt, **kwargs):
                calls["title"] = title
                calls["prompt"] = prompt
                calls["validator"] = kwargs.get("validator")
                return choice["result"]

            with (
                mock.patch("bibo.ide.default_projects_root", return_value=projects_root),
                mock.patch("bibo.ide.ui.ask_text_dialog", side_effect=fake_dialog),
            ):
                self.assertEqual(ide._dialog_initial_dir(), projects_root)
                self.assertTrue(projects_root.is_dir())
                file_labels = [item.label for item in ide._make_menu_items("File")]
                self.assertIn("New Project...", file_labels)
                self.assertIn("Open Projects Folder", file_labels)

                # Save As on an untitled buffer starts in the projects folder and adopts it.
                ide.new_file("print(1)\n")
                _process_events(root)
                seen: dict[str, str] = {}

                def fake_save(**kwargs):
                    seen.update(kwargs)
                    return str(projects_root / "untitled.bibo")

                with mock.patch.object(ide.filedialog, "asksaveasfilename", side_effect=fake_save):
                    self.assertTrue(ide.save_file())
                _process_events(root)
                self.assertEqual(Path(seen["initialdir"]), projects_root)
                self.assertEqual(ide.project_folder, projects_root.resolve())
                self.assertTrue((projects_root / "untitled.bibo").is_file())

                # Cancel in the New Project dialog creates nothing; the validator rejects bad names.
                ide.new_project()
                _process_events(root)
                self.assertFalse((projects_root / "ilk-projem").exists())
                validator = calls["validator"]
                self.assertEqual(calls["title"], "New Project")
                self.assertIn(str(projects_root), str(calls["prompt"]))
                self.assertIsNotNone(validator(""))
                self.assertIsNotNone(validator("bad/name"))
                self.assertIsNotNone(validator("CON"))
                self.assertIsNone(validator("ilk-projem"))

                # New Project creates <root>/<name>/main.bibo and opens it.
                choice["result"] = "ilk-projem"
                ide.new_project()
                _process_events(root)
                project = projects_root / "ilk-projem"
                self.assertTrue((project / "main.bibo").is_file())
                self.assertIn("Hello, Bibo!", (project / "main.bibo").read_text(encoding="utf-8"))
                self.assertEqual(ide.project_folder, project.resolve())
                self.assertEqual(ide.doc.path, (project / "main.bibo").resolve())
                self.assertIn("main.bibo", [item.label for item in ide.editor_tabs.items])
                self.assertIn("Created project ilk-projem", ide.status_left_var.get())
                self.assertTrue(ide.project_tree.exists(str((project / "main.bibo").resolve())))
                self.assertIsNotNone(validator("ilk-projem"))

                # Open Projects Folder switches the workspace back to the projects root.
                ide.open_projects_folder()
                _process_events(root)
                self.assertEqual(ide.project_folder, projects_root.resolve())
                self.assertTrue(ide.project_tree.exists(str(project.resolve())))
                self.assertIn("main.bibo", [item.label for item in ide.editor_tabs.items])

    def test_split_lifecycle_and_dirty_tab_protection(self):
        _folder, _base, main = self.project()
        root, ide = self.make_ide(initial_path=main)
        _process_events(root)
        left = ide.doc
        ide.load_file(main.with_name("util.bibo"))
        right = ide.doc
        ide._activate_document(left.id)
        ide.toggle_split()
        self.assertEqual(ide.split_ids, [left.id, right.id])
        self.assertEqual(right.frame.winfo_manager(), "place")
        self.assertEqual(left.frame.winfo_manager(), "place")
        self.assertEqual(right.minimap.winfo_manager(), "")
        ide._focus_editor(left)
        left.text.insert("end", "print(3)\n")
        _process_events(root)
        self.assertTrue(left.dirty)
        self.assertFalse(right.dirty)
        with mock.patch.object(ide, "_confirm_save", return_value="cancel"):
            self.assertFalse(ide.close_document(left.id))
        self.assertIs(ide.doc, left)
        self.assertEqual(main.read_text(encoding="utf-8"), DEMO)
        ide.save_file()
        self.assertEqual(main.read_text(encoding="utf-8"), DEMO + "print(3)\n")
        self.assertTrue(ide.close_document(right.id))
        self.assertIs(ide.doc, left)
        self.assertEqual(ide.split_ids, [])
        self.assertEqual(left.minimap.winfo_manager(), "grid")

    def test_tab_order_wrap_and_open_editors(self):
        root, ide = self.make_ide()
        self.assertEqual(ide.explorer_placeholder.winfo_manager(), "pack")
        first = ide.new_file()
        ide.toggle_split()
        second = ide.doc
        self.assertIsNot(first, second)
        ide.toggle_split()
        ide._move_tab(first.id, second.id)
        ide._toggle_open_editors()
        self.assertEqual(ide.doc_order, [second.id, first.id])
        self.assertEqual(ide.open_list.size(), 2)
        ide._cycle_tab(1)
        self.assertIs(ide.doc, first)
        ide._preference("word_wrap")
        self.assertEqual(str(first.text.cget("wrap")), "word")
        self.assertEqual(str(second.text.cget("wrap")), "word")
        ide._preference("show_minimap")
        self.assertFalse(ide.new_file().minimap.winfo_manager())
        ide._reset_layout()
        _process_events(root)
        self.assertTrue(ide.show_minimap)

    def test_command_palette_symbols_and_no_matches(self):
        _folder, root_dir, main = self.project()
        root, ide = self.make_ide(initial_path=main, initial_folder=root_dir)
        self.pump(root, lambda: bool(ide.doc.outline_items))
        ide.jump_to(6)
        ide.show_commands()
        palette = ide.quick_open
        palette._filter(">toggle side bar")
        self.assertIn("Toggle Side Bar", palette._filtered[0][0])
        palette._choose()
        self.assertFalse(ide.sidebar_visible)
        ide.show_symbols()
        palette = ide.quick_open
        palette._filter("@xyzmissing")
        self.assertFalse(palette._filtered)
        palette._choose()
        self.assertTrue(palette.is_open)
        palette._filter("@add")
        palette._choose()
        self.assertEqual(ide.text.index("insert"), "1.0")
        ide.show_quick_open()
        ide.quick_open._filter("utlbbo")
        ide.quick_open._choose()
        self.assertEqual(ide.path.name, "util.bibo")

    def test_live_diagnostics_do_not_steal_focus_or_open_panel(self):
        root, ide = self.make_ide()
        doc = ide.new_file(DEMO)
        _process_events(root)
        doc.text.insert("end", "fn (\n")
        self.assertTrue(self.pump(root, lambda: bool(doc.problems)))
        self.assertEqual(doc.problems[0].code, "E001")
        self.assertFalse(ide.panel_visible)
        self.assertEqual(doc.outline_items[0].name, "add")
        doc.text.delete("8.0", "end")
        self.assertTrue(self.pump(root, lambda: not doc.problems))
        self.assertFalse(ide.problems_tree.get_children())
        ide._preference("live_check")
        ide._set_text("fn (\n")
        self.assertFalse(doc.problems)
        ide.check_problems()
        self.assertTrue(doc.problems)
        self.assertTrue(ide.panel_visible)

    def test_definition_and_pair_edits(self):
        _folder, _base, main = self.project()
        root, ide = self.make_ide(initial_path=main)
        _process_events(root)
        ide.jump_to(6, 6)
        ide.go_definition()
        self.assertEqual(ide.text.index("insert"), "1.0")
        ide._set_text("")
        doc = ide.doc
        ide._pair_key(doc, mock.Mock(char="{"))
        self.assertEqual(ide._get_text(), "{}")
        ide._erase_pair(doc)
        self.assertEqual(ide._get_text(), "")
        ide._set_text("word")
        doc.text.tag_add("sel", "1.0", "1.end")
        ide._pair_key(doc, mock.Mock(char='"'))
        self.assertEqual(ide._get_text(), '"word"')

    def test_line_operations_and_undo(self):
        _root, ide = self.make_ide()
        _process_events(_root)
        doc = ide.new_file("a\nb\nc\nd")
        doc.text.tag_add("sel", "2.0", "4.0")
        ide._move_lines(doc, -1)
        self.assertEqual(doc.get_text(), "b\nc\na\nd")
        ide._move_lines(doc, 1, copy=True)
        self.assertEqual(doc.get_text(), "b\nc\nb\nc\na\nd")
        doc.text.edit_undo()
        self.assertEqual(doc.get_text(), "b\nc\na\nd")
        doc.text.edit_undo()
        self.assertEqual(doc.get_text(), "a\nb\nc\nd")

    def test_layout_state_roundtrip(self):
        _folder, base, _main = self.project()
        _root, ide = self.make_ide()
        _process_events(_root)
        ide.state_path = base / "settings.json"
        ide.sidebar_width, ide.panel_height = 312, 264
        ide.word_wrap, ide.show_minimap, ide.live_check = True, False, False
        ide._save_state()
        ide.sidebar_width, ide.panel_height = 220, 135
        ide.word_wrap, ide.show_minimap, ide.live_check = False, True, True
        ide._load_state()
        self.assertEqual((ide.sidebar_width, ide.panel_height), (312, 264))
        self.assertEqual((ide.word_wrap, ide.show_minimap, ide.live_check), (True, False, False))
        ide.state_path.write_text('{"sidebar_width": -1, "panel_height": "bad", "live_check": "invalid"}')
        ide._load_state()
        self.assertEqual((ide.sidebar_width, ide.panel_height), (220, 264))
        self.assertFalse(ide.live_check)

    def test_folder_state_and_zoom(self):
        _folder, root_dir, main = self.project()
        root, ide = self.make_ide(initial_path=main)
        _process_events(root)
        initial_size = ide.editor_font_size
        ide.change_font_size(2)
        self.assertEqual(ide.editor_font_size, initial_size + 2)
        ide.reset_font_size()
        self.assertEqual(ide.editor_font_size, 10)
        self.assertTrue(ide.load_file(main))
        _process_events(root)
        # Overwrite protection for close flow is handled elsewhere; direct close is silent.
        ide.close()


if __name__ == "__main__":
    unittest.main()
