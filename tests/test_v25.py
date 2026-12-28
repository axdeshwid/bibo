"""Tests for the v2.5.0 native FFI module."""

from __future__ import annotations

import ctypes.util
import io
import json
import os
import unittest

from bibo import BiboError, run


def library_name() -> str:
    if os.name == "nt":
        return "msvcrt"
    return ctypes.util.find_library("c") or "libc.so.6"


LIBRARY = json.dumps(library_name())


def result_of(source: str, backend: str):
    out = io.StringIO()
    try:
        run(source, stdout=out, stdin=io.StringIO(""), backend=backend)
        return ("ok", out.getvalue())
    except BiboError as error:
        return ("error", out.getvalue(), error.kind, error.message, error.line, tuple(error.trace))


def both(test: unittest.TestCase, source: str):
    fast = result_of(source, "python")
    vm = result_of(source, "vm")
    test.assertEqual(fast, vm, msg=source)
    return fast


def both_output(test: unittest.TestCase, source: str) -> str:
    result = both(test, source)
    test.assertEqual(result[0], "ok", msg=f"{source}\n{result!r}")
    return result[1]


def both_error(test: unittest.TestCase, source: str):
    result = both(test, source)
    test.assertEqual(result[0], "error", msg=f"{source}\n{result!r}")
    return result


class NativeStructAndBufferTests(unittest.TestCase):
    def test_struct_fields_arrays_and_nested_structs(self):
        source = """
import native

Pair = native.struct({"left": "int", "right": "double"})
Record = native.struct({
    "id": "int",
    "ratio": "double",
    "active": "bool",
    "name": "string",
    "pair": Pair,
    "items": native.array("int", 3)
})
record = native.new(Record)
native.set(record, "id", 42)
native.set(record, "ratio", 1.25)
native.set(record, "active", true)
native.set(record, "name", "Bibo")
native.set(record, "items", [7, 8, 9])
items = native.get(record, "items")
print(native.get(record, "id"), native.get(record, "ratio"), native.get(record, "active"), native.get(record, "name"))
print(native.item(items, 0), native.item(items, 2))
native.set_item(items, 1, 80)
print(native.item(native.get(record, "items"), 1))
print(native.address(record) > 0, native.address(items) > 0)

pair = native.new(Pair)
native.set(pair, "left", -5)
native.set(pair, "right", 2.5)
native.set(record, "pair", pair)
copy = native.get(record, "pair")
print(native.get(copy, "left"), native.get(copy, "right"))

Array = native.array("double", 2)
values = native.new(Array)
native.set_item(values, 0, 3.5)
native.set_item(values, 1, 4.5)
print(native.item(values, 0), native.item(values, 1))
print("done")
"""
        output = both_output(self, source)
        self.assertEqual(
            output,
            "42 1.25 true Bibo\n"
            "7 9\n"
            "80\n"
            "true true\n"
            "-5 2.5\n"
            "3.5 4.5\n"
            "done\n",
        )

    def test_buffers_and_raw_values(self):
        source = """
import native

buf = native.buffer(6)
print(native.bytes(buf))
print(native.write(buf, 1, [65, 66, 67]))
print(native.bytes(buf))
print(native.bytes(buf, 4))
native.set_item(buf, 0, 90)
print(native.item(buf, 0), native.bytes(buf, 2))

text_buf = native.buffer("hi")
print(native.bytes(text_buf))
address = native.address(buf)
native.write_value("int", address, 16909060)
print(native.read_value("int", address))
native.write_value("byte", address + 4, 255)
print(native.read_value("byte", address + 4))
native.write_value("pointer", address, null)
print(native.read_value("pointer", address))
"""
        output = both_output(self, source)
        self.assertEqual(
            output,
            "[0, 0, 0, 0, 0, 0]\n"
            "3\n"
            "[0, 65, 66, 67, 0, 0]\n"
            "[0, 65, 66, 67]\n"
            "90 [90, 65]\n"
            "[104, 105]\n"
            "16909060\n"
            "255\n"
            "0\n",
        )


class NativeLibraryTests(unittest.TestCase):
    def test_strlen_memset_and_errno(self):
        source = f"""
import native

lib = native.load({LIBRARY})
strlen = native.function(lib, "strlen", "size_t", ["string"])
print(native.call(strlen, ["Bibo"]))
print(native.call(strlen, [""]))
memset = native.function(lib, "memset", "pointer", ["pointer", "int", "size_t"])
buf = native.buffer(5)
pointer = native.call(memset, [buf, 65, 5])
print(pointer > 0, native.bytes(buf))
native.set_errno(7)
print(native.errno())
native.set_errno(0)
print(native.errno())
"""
        self.assertEqual(both_output(self, source), "4\n0\ntrue [65, 65, 65, 65, 65]\n7\n0\n")

    def test_qsort_callback(self):
        source = f"""
import native

lib = native.load({LIBRARY})
array = native.buffer(16)
base = native.address(array)
values = [40, 10, 30, 20]
i = 0
for value in values {{
    native.write_value("int", base + i * 4, value)
    i = i + 1
}}

fn compare(left, right) {{
    a = native.read_value("int", left)
    b = native.read_value("int", right)
    if a < b {{
        return 0 - 1
    }}
    if a > b {{
        return 1
    }}
    return 0
}}

comparator = native.callback("int", ["pointer", "pointer"], compare)
qsort = native.function(lib, "qsort", "void", ["pointer", "size_t", "size_t", "pointer"])
native.call(qsort, [array, 4, 4, comparator])
sorted_values = []
i = 0
while i < 4 {{
    append(sorted_values, native.read_value("int", base + i * 4))
    i = i + 1
}}
print(sorted_values)
"""
        self.assertEqual(both_output(self, source), "[10, 20, 30, 40]\n")

    def test_errors(self):
        cases = [
            ('import native\nnative.load("bibo_no_such_library_xyz")\n', "native.load could not open"),
            ('import native\nnative.load("")\n', "needs a library name, a path or null"),
            (f'import native\nlib = native.load({LIBRARY})\nnative.function(lib, "bibo_no_such_symbol_xyz")\n', "has no symbol 'bibo_no_such_symbol_xyz'"),
            (f'import native\nlib = native.load({LIBRARY})\nnative.function(lib, "strlen", "nonsense")\n', "unknown type 'nonsense'"),
            ('import native\nnative.struct({"a": "void"})\n', "needs a concrete type"),
            ('import native\nnative.struct({})\n', "needs a non-empty map"),
            ('import native\nnative.struct({"1bad": "int"})\n', "field names must be identifiers"),
            ('import native\nnative.pointer("nope")\n', "unknown type 'nope'"),
            ('import native\nnative.array("int", 0)\n', "element count from 1 to"),
            ('import native\nnative.new(5)\n', "needs a native handle"),
            ('import native\nnative.buffer(0)\n', "positive byte count"),
            ('import native\nnative.bytes(5)\n', "needs a native handle"),
            ('import native\nnative.release({"__native_handle__": 999999})\n', "already released or is not valid"),
            ('import native\nnative.write_value("string", 1234, "x")\n', "supports numeric, bool, char and pointer types"),
            ('import native\nnative.callback("int", ["int"], 5)\n', "needs a Bibo function"),
        ]
        for source, needle in cases:
            with self.subTest(source=source):
                result = both_error(self, source)
                self.assertIn(needle, result[3])

        struct_errors = [
            ('import native\nP = native.struct({"x": "int"})\np = native.new(P)\nnative.get(p, "y")\n', "struct has no field 'y'"),
            ('import native\nP = native.struct({"x": "int"})\np = native.new(P)\nnative.set(p, "x", "bad")\n', "needs a whole number"),
            ('import native\nP = native.struct({"x": "int"})\np = native.new(P)\nnative.set(p, "x")\n', "Function 'set' expects 3 arguments, but got 2."),
            (f'import native\nlib = native.load({LIBRARY})\nstrlen = native.function(lib, "strlen", "size_t", ["string"])\nnative.call(strlen, [])\n', "expects 1 argument"),
            (f'import native\nlib = native.load({LIBRARY})\nstrlen = native.function(lib, "strlen", "size_t", ["string"])\nnative.call(strlen, [5])\n', "needs text or null for a string argument"),
            ('import native\nA = native.array("int", 2)\na = native.new(A)\nnative.set_item(a, 5, 1)\n', "outside the array"),
            ('import native\nb = native.buffer(2)\nnative.write(b, 1, [1, 2])\n', "outside the 2 byte object"),
            ('import native\nnative.read_value("int", 0)\n', "needs a positive memory address"),
            ('import native\nnative.set_errno("x")\n', "needs an error number as a whole number"),
        ]
        for source, needle in struct_errors:
            with self.subTest(source=source):
                result = both_error(self, source)
                self.assertIn(needle, result[3])


if __name__ == "__main__":
    unittest.main()
