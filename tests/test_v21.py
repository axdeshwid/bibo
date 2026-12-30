"""Tests for the v2.1.0 release.

Covers structured error values and raise, files binary helpers, the
formatter (bibo fmt), REPL continuations, the language server (bibo lsp) and
the differential fuzzer.
"""

from __future__ import annotations

import contextlib
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from bibo import BiboError, run
from bibo.errors import BiboExit
from bibo.formatter import format_source
from bibo.lsp import BiboLanguageServer
from bibo.repl import run_repl

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def result_of(source: str, backend: str, base_dir=None):
    out = io.StringIO()
    try:
        run(source, stdout=out, stdin=io.StringIO(""), backend=backend, base_dir=base_dir)
        return ("ok", out.getvalue())
    except BiboExit as stop:
        return ("exit", out.getvalue(), stop.code)
    except BiboError as error:
        return (
            "error",
            out.getvalue(),
            error.kind,
            error.message,
            error.line,
            error.col,
            tuple(error.trace),
        )


def both(test: unittest.TestCase, source: str, base_dir=None):
    fast = result_of(source, "python", base_dir)
    vm = result_of(source, "vm", base_dir)
    test.assertEqual(fast, vm, msg=source)
    return fast


def both_output(test: unittest.TestCase, source: str, base_dir=None) -> str:
    result = both(test, source, base_dir)
    test.assertEqual(result[0], "ok", msg=f"{source}\n{result!r}")
    return result[1]


def both_error(test: unittest.TestCase, source: str, base_dir=None):
    result = both(test, source, base_dir)
    test.assertEqual(result[0], "error", msg=f"{source}\n{result!r}")
    return result


def repl_text(lines: list[str]) -> str:
    out = io.StringIO()
    run_repl(stdin=io.StringIO("".join(lines)), stdout=out)
    return out.getvalue()


def cli(*args: str, stdin: str = "") -> subprocess.CompletedProcess[str]:
    env = os.environ.copy()
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONUTF8"] = "1"
    return subprocess.run(
        [sys.executable, "-m", "bibo", *args],
        cwd=str(PROJECT_ROOT),
        input=stdin,
        capture_output=True,
        text=True,
        encoding="utf-8",
        env=env,
        timeout=60,
    )


def encode_lsp(message: dict) -> bytes:
    body = json.dumps(message).encode("utf-8")
    return f"Content-Length: {len(body)}\r\n\r\n".encode("ascii") + body


def decode_lsp(data: bytes) -> list[dict]:
    messages = []
    while data:
        separator = data.find(b"\r\n\r\n")
        if separator < 0:
            break
        header = data[:separator].decode("ascii")
        length = int(header.split(":", 1)[1].strip())
        body = data[separator + 4 : separator + 4 + length]
        messages.append(json.loads(body.decode("utf-8")))
        data = data[separator + 4 + length :]
    return messages


class StructuredErrorTests(unittest.TestCase):
    def test_catch_value_is_string_compatible_and_has_fields(self):
        source = (
            "try {\n"
            "    print(1 / 0)\n"
            "} catch err {\n"
            "    print(err)\n"
            "    print(err.kind, err.message, err.line, err.col, err.filename)\n"
            '    print("got: " + err)\n'
            '    print(err == "Division by zero is not allowed.")\n'
            "}\n"
        )
        output = both_output(self, source)
        self.assertIn("Division by zero is not allowed.\n", output)
        self.assertIn("RuntimeError Division by zero is not allowed. 2 ", output)
        self.assertIn("got: Division by zero is not allowed.\n", output)
        self.assertIn("true\n", output)

    def test_error_kind_and_trace_fields(self):
        source = (
            "fn inner(x) {\n"
            "    return x / 0\n"
            "}\n"
            "fn outer() {\n"
            "    return inner(1)\n"
            "}\n"
            "try {\n"
            "    outer()\n"
            "} catch err {\n"
            "    print(err.kind, err.message, err.line, len(err.trace))\n"
            "}\n"
        )
        self.assertEqual(both_output(self, source), "RuntimeError Division by zero is not allowed. 2 2\n")

    def test_raise_statement_and_builtin(self):
        for source, message in [
            ('raise "boom"\n', "boom"),
            ('raise("boom")\n', "boom"),
            ('raise 42\n', "42"),
            ('if true {\n    raise "inside"\n}\n', "inside"),
        ]:
            with self.subTest(source=source):
                result = both_error(self, source)
                self.assertEqual(result[3], message)
                self.assertEqual(result[2], "RuntimeError")

    def test_raise_caught_error_preserves_fields(self):
        source = (
            "try {\n"
            '    raise "inner"\n'
            "} catch first {\n"
            "    print(first.kind, first.message, first.line)\n"
            "    try {\n"
            "        raise first\n"
            "    } catch second {\n"
            "        print(second.kind, second.message, second.line)\n"
            "    }\n"
            "}\n"
        )
        self.assertEqual(both_output(self, source), "RuntimeError inner 2\nRuntimeError inner 2\n")

    def test_raise_is_compatible_with_old_identifier_uses(self):
        output = both_output(self, "raise = 5\nprint(raise)\n")
        self.assertEqual(output, "5\n")
        output = both_output(self, "fn raise(value) {\n    return value * 2\n}\nprint(raise(4))\n")
        self.assertEqual(output, "8\n")

    def test_unknown_error_member_message(self):
        source = 'try {\n    error("bad")\n} catch e {\n    print(e.nope)\n}\n'
        result = both_error(self, source)
        self.assertIn("Error value has no member 'nope'.", result[3])
        self.assertIn("kind, message, line, col, filename, trace", result[3])

    def test_raise_in_function_and_finally(self):
        source = (
            "fn check(n) {\n"
            "    if n < 0 {\n"
            '        raise "negative"\n'
            "    }\n"
            "    return n * 2\n"
            "}\n"
            "print(check(3))\n"
            "try {\n"
            "    print(check(-1))\n"
            "} catch err {\n"
            "    print(err.message, err.line)\n"
            "} finally {\n"
            '    print("done")\n'
            "}\n"
        )
        output = both_output(self, source)
        self.assertIn("6\n", output)
        self.assertIn("negative 3\n", output)
        self.assertIn("done\n", output)

    def test_raise_inside_finally_replaces_error(self):
        result = both_error(
            self,
            'try {\n    raise "first"\n} finally {\n    raise "second"\n}\n',
        )
        self.assertEqual(result[3], "second")


class BinaryFileTests(unittest.TestCase):
    def test_read_write_and_append_bytes(self):
        with tempfile.TemporaryDirectory() as folder:
            target = Path(folder) / "data.bin"
            empty = Path(folder) / "empty.bin"
            source = (
                "import files\n"
                f'files.write_bytes("{target.as_posix()}", [0, 1, 65, 127, 128, 255])\n'
                f'files.append_bytes("{target.as_posix()}", [66, 67])\n'
                f'print(files.read_bytes("{target.as_posix()}"))\n'
                f'files.write_bytes("{empty.as_posix()}", [])\n'
                f'print(len(files.read_bytes("{empty.as_posix()}")))\n'
            )
            output = both_output(self, source, base_dir=folder)
            self.assertEqual(output, "[0, 1, 65, 127, 128, 255, 66, 67]\n0\n")
            self.assertEqual(target.read_bytes(), bytes([0, 1, 65, 127, 128, 255, 66, 67]))
            self.assertEqual(empty.read_bytes(), b"")

    def test_binary_helpers_report_friendly_errors(self):
        with tempfile.TemporaryDirectory() as folder:
            target = (Path(folder) / "data.bin").as_posix()
            missing = (Path(folder) / "missing.bin").as_posix()
            cases = [
                (f'files.write_bytes("{target}", [256])', "needs byte values between 0 and 255, but item 0 is 256."),
                (f'files.write_bytes("{target}", ["a"])', "expects byte values (whole numbers 0-255), but item 0 is a string."),
                (f'files.write_bytes("{target}", "ab")', "expects a list of byte values (0-255), but got a string."),
                (f'files.write_bytes("{target}", [true])', "expects byte values (whole numbers 0-255), but item 0 is a boolean."),
                (f'files.read_bytes("{missing}")', f"File '{missing}' was not found."),
                (f'files.append_bytes("{target}", [-1])', "needs byte values between 0 and 255, but item 0 is -1."),
            ]
            for call, expected in cases:
                with self.subTest(call=call):
                    result = both_error(self, "import files\n" + call + "\n", base_dir=folder)
                    self.assertIn(expected, result[3])

    def test_text_read_of_binary_file_still_reports_utf8_error(self):
        with tempfile.TemporaryDirectory() as folder:
            target = Path(folder) / "data.bin"
            source = (
                "import files\n"
                f'files.write_bytes("{target.as_posix()}", [255, 254])\n'
                f'files.read("{target.as_posix()}")\n'
            )
            result = both_error(self, source, base_dir=folder)
            self.assertIn("is not valid UTF-8 text", result[3])


class FormatterTests(unittest.TestCase):
    def test_formats_spacing_and_indentation(self):
        messy = (
            "fn add(a,b=1){\n"
            "# sum\n"
            "x=a+b\n"
            "if x>2{\n"
            'print( "sum",x )\n'
            "}else{\n"
            "print('{' , -1,[1,2,3][0:2])\n"
            "}\n"
            'm={"a":1,"b":[1,2]}\n'
            "return m\n"
            "}\n"
        )
        expected = (
            "fn add(a, b = 1) {\n"
            "    # sum\n"
            "    x = a + b\n"
            "    if x > 2 {\n"
            '        print("sum", x)\n'
            "    } else {\n"
            "        print('{', -1, [1, 2, 3][0:2])\n"
            "    }\n"
            '    m = {"a": 1, "b": [1, 2]}\n'
            "    return m\n"
            "}\n"
        )
        self.assertEqual(format_source(messy), expected)
        self.assertEqual(format_source(expected), expected)

    def test_comments_and_multiline_strings_are_preserved(self):
        source = (
            'message = """\n'
            "  keep { this } exactly\n"
            '"""\n'
            "if true {\n"
            "    print(message) # inline comment\n"
            "}\n"
        )
        formatted = format_source(source)
        self.assertIn('message = """\n  keep { this } exactly\n"""\n', formatted)
        self.assertIn("    print(message)  # inline comment\n", formatted)
        self.assertEqual(format_source(formatted), formatted)

    def test_trailing_whitespace_and_blank_lines(self):
        source = "x = 1   \n\n\n\nif x == 1 {   \n    print(x)   \n}   \n"
        self.assertEqual(format_source(source), "x = 1\n\nif x == 1 {\n    print(x)\n}\n")

    def test_cli_check_and_write(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "demo.bibo"
            path.write_text("x=1+2\nif x>2{\nprint( 'ok' )\n}\n", encoding="utf-8")
            checked = cli("fmt", "--check", str(path))
            self.assertEqual(checked.returncode, 1, checked.stderr)
            self.assertIn("Would reformat", checked.stdout)
            formatted = cli("fmt", str(path))
            self.assertEqual(formatted.returncode, 0, formatted.stderr)
            self.assertEqual(path.read_text(encoding="utf-8"), "x = 1 + 2\nif x > 2 {\n    print('ok')\n}\n")
            again = cli("fmt", "--check", str(path))
            self.assertEqual(again.returncode, 0, again.stderr)

    def test_cli_stdin_and_syntax_error(self):
        result = cli("fmt", "--stdin", stdin="x=1+2\n")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, "x = 1 + 2\n")
        with tempfile.TemporaryDirectory() as folder:
            broken = Path(folder) / "broken.bibo"
            original = "if true {\n    print(1)\n"
            broken.write_text(original, encoding="utf-8")
            result = cli("fmt", str(broken))
            self.assertEqual(result.returncode, 1)
            self.assertIn("SyntaxError", result.stderr)
            self.assertEqual(broken.read_text(encoding="utf-8"), original)

    def test_cli_formats_a_folder_recursively(self):
        with tempfile.TemporaryDirectory() as folder:
            nested = Path(folder) / "nested"
            nested.mkdir()
            first = Path(folder) / "one.bibo"
            second = nested / "two.bibo"
            first.write_text("x=1\n", encoding="utf-8")
            second.write_text("y=2\n", encoding="utf-8")
            result = cli("fmt", folder)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(first.read_text(encoding="utf-8"), "x = 1\n")
            self.assertEqual(second.read_text(encoding="utf-8"), "y = 2\n")


class ReplContinuationTests(unittest.TestCase):
    def test_else_and_elif_after_finished_if(self):
        output = repl_text(
            [
                "x = 2\n",
                "if x == 1 {\n",
                '    print("one")\n',
                "}\n",
                "elif x == 2 {\n",
                '    print("two")\n',
                "}\n",
                "else {\n",
                '    print("other")\n',
                "}\n",
                "x + 10\n",
            ]
        )
        self.assertIn("two\n", output)
        self.assertNotIn("other\n", output)
        self.assertIn("12\n", output)
        self.assertNotIn("SyntaxError", output)

    def test_catch_and_finally_after_finished_try(self):
        output = repl_text(
            [
                "try {\n",
                '    raise "boom"\n',
                "}\n",
                "catch err {\n",
                "    print(err.kind, err.message)\n",
                "}\n",
                "finally {\n",
                '    print("cleanup")\n',
                "}\n",
                'print("after")\n',
            ]
        )
        self.assertIn("RuntimeError boom\n", output)
        self.assertIn("cleanup\n", output)
        self.assertIn("after\n", output)
        self.assertNotIn("SyntaxError", output)

    def test_pending_if_runs_before_next_statement(self):
        output = repl_text(
            [
                "if false {\n",
                "    print(1)\n",
                "}\n",
                'print("next")\n',
            ]
        )
        self.assertIn("next\n", output)
        self.assertNotIn("SyntaxError", output)

    def test_raise_and_error_fields_in_repl(self):
        output = repl_text(
            [
                "try {\n",
                '    raise "oops"\n',
                "} catch e {\n",
                "    print(e.kind, e.message, e.line)\n",
                "}\n",
            ]
        )
        self.assertIn("RuntimeError oops 2\n", output)


class LanguageServerTests(unittest.TestCase):
    def setUp(self):
        self.server = BiboLanguageServer()
        self.uri = "file:///tmp/bibo-lsp-test.bibo"

    def notify(self, method: str, params: dict) -> list[dict]:
        return self.server.handle({"jsonrpc": "2.0", "method": method, "params": params})

    def request(self, method: str, params: dict):
        responses = self.server.handle({"jsonrpc": "2.0", "id": 7, "method": method, "params": params})
        self.assertEqual(len(responses), 1)
        return responses[0].get("result")

    def open(self, text: str) -> list[dict]:
        return self.notify(
            "textDocument/didOpen",
            {"textDocument": {"uri": self.uri, "languageId": "bibo", "version": 1, "text": text}},
        )

    def test_initialize_capabilities_and_syntax_diagnostics(self):
        result = self.request("initialize", {})
        capabilities = result["capabilities"]
        self.assertTrue(capabilities["hoverProvider"])
        self.assertTrue(capabilities["documentSymbolProvider"])
        self.assertTrue(capabilities["definitionProvider"])
        self.assertTrue(capabilities["documentFormattingProvider"])
        self.assertEqual(result["serverInfo"]["name"], "bibo-lsp")
        diagnostics = self.open("if true {\n")[0]["params"]["diagnostics"]
        self.assertEqual(len(diagnostics), 1)
        self.assertEqual(diagnostics[0]["source"], "bibo")
        self.assertEqual(diagnostics[0]["severity"], 1)
        self.assertIn("never closed", diagnostics[0]["message"])
        self.assertEqual(self.open("print(1)\n")[0]["params"]["diagnostics"], [])

    def test_completion_keywords_builtins_and_module_members(self):
        self.open("import math as m\nm.\n")
        result = self.request(
            "textDocument/completion",
            {"textDocument": {"uri": self.uri}, "position": {"line": 1, "character": 2}},
        )
        labels = {item["label"] for item in result["items"]}
        self.assertIn("sqrt", labels)
        self.assertIn("floor", labels)
        self.assertIn("pi", labels)
        general = self.request(
            "textDocument/completion",
            {"textDocument": {"uri": self.uri}, "position": {"line": 1, "character": 0}},
        )
        labels = {item["label"] for item in general["items"]}
        for expected in ("if", "print", "raise", "math", "files"):
            self.assertIn(expected, labels)

    def test_hover_symbols_definition_and_formatting(self):
        source = (
            "import math\n"
            "fn add(a, b) {\n"
            "    # Add two values.\n"
            "    return a + b\n"
            "}\n"
            "x = add(1, 2)\n"
            "print(math.sqrt(x))\n"
        )
        self.open(source)
        hover = self.request(
            "textDocument/hover",
            {"textDocument": {"uri": self.uri}, "position": {"line": 5, "character": 5}},
        )
        self.assertIn("Add two values", hover["contents"]["value"])
        hover_builtin = self.request(
            "textDocument/hover",
            {"textDocument": {"uri": self.uri}, "position": {"line": 6, "character": 1}},
        )
        self.assertIn("print(value", hover_builtin["contents"]["value"])
        symbols = self.request("textDocument/documentSymbol", {"textDocument": {"uri": self.uri}})
        names = {symbol["name"] for symbol in symbols}
        self.assertIn("add", names)
        self.assertIn("x", names)
        definition = self.request(
            "textDocument/definition",
            {"textDocument": {"uri": self.uri}, "position": {"line": 5, "character": 5}},
        )
        self.assertEqual(definition[0]["uri"], self.uri)
        self.assertEqual(definition[0]["range"]["start"]["line"], 1)
        messy_uri = "file:///tmp/messy.bibo"
        self.notify(
            "textDocument/didOpen",
            {"textDocument": {"uri": messy_uri, "languageId": "bibo", "version": 1, "text": "x=1+2\n"}},
        )
        edits = self.request("textDocument/formatting", {"textDocument": {"uri": messy_uri}})
        self.assertEqual(edits[0]["newText"], "x = 1 + 2\n")
        already = self.request("textDocument/formatting", {"textDocument": {"uri": self.uri}})
        self.assertEqual(already, [])

    def test_incremental_change_and_close(self):
        self.open("x = 1\n")
        changed = self.notify(
            "textDocument/didChange",
            {
                "textDocument": {"uri": self.uri, "version": 2},
                "contentChanges": [
                    {
                        "range": {"start": {"line": 0, "character": 4}, "end": {"line": 0, "character": 5}},
                        "text": "(",
                    }
                ],
            },
        )
        self.assertEqual(changed[0]["method"], "textDocument/publishDiagnostics")
        self.assertTrue(changed[0]["params"]["diagnostics"])
        closed = self.notify("textDocument/didClose", {"textDocument": {"uri": self.uri}})
        self.assertEqual(closed[0]["params"]["diagnostics"], [])

    def test_stdio_server_protocol(self):
        messages = [
            {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}},
            {
                "jsonrpc": "2.0",
                "method": "textDocument/didOpen",
                "params": {
                    "textDocument": {
                        "uri": self.uri,
                        "languageId": "bibo",
                        "version": 1,
                        "text": "print(1)\n",
                    }
                },
            },
            {"jsonrpc": "2.0", "id": 2, "method": "shutdown", "params": {}},
            {"jsonrpc": "2.0", "method": "exit", "params": {}},
        ]
        result = subprocess.run(
            [sys.executable, "-m", "bibo", "lsp"],
            cwd=str(PROJECT_ROOT),
            input=b"".join(encode_lsp(message) for message in messages),
            capture_output=True,
            timeout=30,
        )
        self.assertEqual(result.returncode, 0, result.stderr.decode("utf-8", "replace"))
        responses = decode_lsp(result.stdout)
        ids = [message.get("id") for message in responses if "id" in message]
        self.assertIn(1, ids)
        self.assertIn(2, ids)
        init = next(message for message in responses if message.get("id") == 1)
        self.assertEqual(init["result"]["serverInfo"]["name"], "bibo-lsp")
        published = [message for message in responses if message.get("method") == "textDocument/publishDiagnostics"]
        self.assertEqual(published[0]["params"]["diagnostics"], [])

    def test_cli_help_lists_new_commands(self):
        result = cli("--help")
        self.assertEqual(result.returncode, 0)
        self.assertIn("bibo fmt", result.stdout)
        self.assertIn("bibo lsp", result.stdout)


class FuzzToolTests(unittest.TestCase):
    def test_corpus_and_small_fuzz_run_passes(self):
        tools_dir = PROJECT_ROOT / "tools"
        if str(tools_dir) not in sys.path:
            sys.path.insert(0, str(tools_dir))
        import fuzz

        corpus = fuzz.load_corpus(PROJECT_ROOT / "tests" / "fuzz_corpus.json")
        self.assertGreaterEqual(len(corpus), 10)
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = fuzz.main(["--iterations", "6", "--seed", "3"])
        self.assertEqual(code, 0, out.getvalue())
        self.assertIn("Fuzz passed", out.getvalue())

        # Catch handlers can observe columns even when only output is compared.
        for statement in ("if n == 1 { print(n) }", "value = n + 1"):
            source = f"try {{\n    {statement}\n}} catch err {{ print(err.line, err.col) }}\n"
            with self.subTest(statement=statement):
                self.assertIsNone(fuzz.compare(source))
                self.assertEqual(fuzz.execute(source, "vm"), ("ok", f"2 {5 + statement.index('n')}\n"))


if __name__ == "__main__":
    unittest.main()
