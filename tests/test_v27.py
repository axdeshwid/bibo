"""Tests for the v2.7.0 numeric and small ML module."""

from __future__ import annotations

import importlib.util
import io
import unittest

from bibo import BiboError, run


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


def has_numpy() -> bool:
    return importlib.util.find_spec("numpy") is not None


CORE_SOURCE = r'''
import numeric
import math

opts = {"backend": "python"}

print(numeric.available("python"), "python" in numeric.backends())
print(numeric.backend() == "numpy" or numeric.backend() == "python")
print(("numpy" in numeric.backends()) == numeric.available("numpy"))
print(type(numeric.available("torch")) == "bool")

a = numeric.array([[1, 2], [3, 4]], opts)
b = numeric.array([[5, 6], [7, 8]], opts)
print("shape:", numeric.shape(a), "dtype:", numeric.dtype(a))
print("tolist:", numeric.tolist(a))
print("matmul:", numeric.tolist(numeric.matmul(a, b)))
print("add:", numeric.tolist(numeric.add(a, b)))
print("subtract:", numeric.tolist(numeric.subtract(a, b)))
print("multiply:", numeric.tolist(numeric.multiply(a, b)))
print("scale:", numeric.tolist(numeric.scale(a, 2)))
print("transpose:", numeric.tolist(numeric.transpose(a)))
print("sum:", numeric.sum(a), numeric.tolist(numeric.sum(a, 0)), numeric.tolist(numeric.sum(a, 1)))
print("mean:", numeric.mean(a), numeric.tolist(numeric.mean(a, 0)), numeric.tolist(numeric.mean(a, 1)))
print("dot:", numeric.dot(numeric.array([1, 2, 3], opts), numeric.array([4, 5, 6], opts)))

z = numeric.zeros([2, 2], {"backend": "python", "dtype": "int64"})
o = numeric.ones([2, 3], {"backend": "python"})
print("zeros:", numeric.tolist(z), numeric.dtype(z))
print("ones:", numeric.tolist(o), numeric.dtype(o))
print("item:", numeric.item(numeric.array([[7]], opts)))

sm = numeric.tolist(numeric.softmax(numeric.array([1.0, 2.0, 3.0], opts)))
print("softmax:", math.abs(sm[0] - 0.09003057317038046) < 0.000001, math.abs(sm[1] - 0.24472847105479764) < 0.000001, math.abs(sm[2] - 0.6652409557748219) < 0.000001, math.abs(sm[0] + sm[1] + sm[2] - 1) < 0.000001)
sm2 = numeric.tolist(numeric.softmax(numeric.array([[1.0, 2.0], [0.0, 0.0]], opts), 1))
print("softmax2:", math.abs(sm2[0][0] - 0.2689414213699951) < 0.000001, math.abs(sm2[0][1] - 0.7310585786300049) < 0.000001, math.abs(sm2[1][0] - 0.5) < 0.000001)
sm3 = numeric.tolist(numeric.softmax(numeric.array([[1.0, 0.0], [1.0, 0.0]], opts), 0))
print("softmax3:", math.abs(sm3[0][0] - 0.5) < 0.000001, math.abs(sm3[1][0] - 0.5) < 0.000001, math.abs(sm3[0][1] - 0.5) < 0.000001)

p = numeric.array([1.0, 2.0, 3.0], opts)
g = numeric.array([0.5, -0.5, 1.0], opts)
u = numeric.tolist(numeric.gradient_step(p, g, 0.1))
print("step:", math.abs(u[0] - 0.95) < 0.000001, math.abs(u[1] - 2.05) < 0.000001, math.abs(u[2] - 2.9) < 0.000001)
print("unchanged:", numeric.tolist(p))
p2 = numeric.array([[1.0, 2.0]], opts)
g2 = numeric.array([[0.0, 1.0]], opts)
updated = numeric.gradient_step([p, p2], [g, g2], 0.2)
print("lists:", len(updated), math.abs(numeric.tolist(updated[0])[0] - 0.9) < 0.000001, math.abs(numeric.tolist(updated[1])[0][1] - 1.8) < 0.000001)
'''

CORE_EXPECTED = (
    "true true\n"
    "true\n"
    "true\n"
    "true\n"
    "shape: [2, 2] dtype: float64\n"
    "tolist: [[1, 2], [3, 4]]\n"
    "matmul: [[19, 22], [43, 50]]\n"
    "add: [[6, 8], [10, 12]]\n"
    "subtract: [[-4, -4], [-4, -4]]\n"
    "multiply: [[5, 12], [21, 32]]\n"
    "scale: [[2, 4], [6, 8]]\n"
    "transpose: [[1, 3], [2, 4]]\n"
    "sum: 10 [4, 6] [3, 7]\n"
    "mean: 2.5 [2, 3] [1.5, 3.5]\n"
    "dot: 32\n"
    "zeros: [[0, 0], [0, 0]] int64\n"
    "ones: [[1, 1, 1], [1, 1, 1]] float64\n"
    "item: 7\n"
    "softmax: true true true true\n"
    "softmax2: true true true\n"
    "softmax3: true true true\n"
    "step: true true true\n"
    "unchanged: [1, 2, 3]\n"
    "lists: 2 true true\n"
)


class NumericPythonBackendTests(unittest.TestCase):
    def test_core_operations_both_engines(self):
        self.assertEqual(both_output(self, CORE_SOURCE), CORE_EXPECTED)

    def test_linear_regression_with_python_backend(self):
        source = """
import numeric
import math

opts = {"backend": "python"}
x = numeric.array([[0.0, 1.0], [1.0, 1.0], [2.0, 1.0], [3.0, 1.0]], opts)
y = numeric.array([[1.0], [3.0], [5.0], [7.0]], opts)
w = numeric.array([[0.0], [0.0]], opts)
i = 0
while i < 400 {
    prediction = numeric.matmul(x, w)
    error = numeric.subtract(prediction, y)
    loss = numeric.mean(numeric.multiply(error, error))
    gradient = numeric.scale(numeric.matmul(numeric.transpose(x), error), 2.0 / 4.0)
    w = numeric.gradient_step([w], [gradient], 0.1)[0]
    i = i + 1
}
values = numeric.tolist(w)
print(math.abs(values[0][0] - 2.0) < 0.001, math.abs(values[1][0] - 1.0) < 0.001)
print(loss < 0.0001)
"""
        self.assertEqual(both_output(self, source), "true true\ntrue\n")

    def test_errors(self):
        cases = [
            ('import numeric\nnumeric.array([1, 2], {"backend": "bogus"})\n', "backend must be 'python', 'numpy' or 'torch'"),
            ('import numeric\nnumeric.array([1, 2], {"dtype": "complex"})\n', "dtype must be float64, float32, int64 or int32"),
            ('import numeric\nnumeric.array([], {"backend": "python"})\n', "needs data as a non-empty list"),
            ('import numeric\nnumeric.array(["a"], {"backend": "python"})\n', "data must contain numbers"),
            ('import numeric\nnumeric.array([[1, 2], [3]], {"backend": "python"})\n', "rows of different lengths"),
            ('import numeric\nnumeric.array([1, [2]], {"backend": "python"})\n', "regular nested lists with the same depth"),
            ('import numeric\nnumeric.array([[[1]]], {"backend": "python"})\n', "python backend supports 1D and 2D arrays"),
            ('import numeric\nnumeric.array([[1.5]], {"backend": "python", "dtype": "int64"})\n', "needs whole numbers for dtype 'int64'"),
            ('import numeric\nnumeric.zeros([2, 0], {"backend": "python"})\n', "shape items must be positive whole numbers"),
            ('import numeric\nnumeric.ones([], {"backend": "python"})\n', "needs shape as a non-empty list"),
            ('import numeric\nnumeric.zeros([2, 2], {"backend": "python", "bogus": 1})\n', "does not recognize option 'bogus'"),
            ('import numeric\nnumeric.item(numeric.array([1, 2], {"backend": "python"}))\n', "needs a single-element array"),
            ('import numeric\na = numeric.array([1, 2], {"backend": "python"})\nnumeric.matmul(a, a)\n', "needs two 2D matrices"),
            ('import numeric\na = numeric.array([[1, 2]], {"backend": "python"})\nb = numeric.array([[1, 2]], {"backend": "python"})\nnumeric.matmul(a, b)\n', "inner dimensions do not match"),
            ('import numeric\nnumeric.dot(numeric.array([[1]], {"backend": "python"}), numeric.array([1], {"backend": "python"}))\n', "needs two 1D vectors"),
            ('import numeric\nnumeric.dot(numeric.array([1], {"backend": "python"}), numeric.array([1, 2], {"backend": "python"}))\n', "vectors of the same length"),
            ('import numeric\na = numeric.array([1, 2], {"backend": "python"})\nb = numeric.array([[1, 2]], {"backend": "python"})\nnumeric.add(a, b)\n', "arrays with the same shape"),
            ('import numeric\nnumeric.transpose(numeric.array([1, 2], {"backend": "python"}))\n', "needs a 2D matrix"),
            ('import numeric\nnumeric.scale(numeric.array([1, 2], {"backend": "python"}), "x")\n', "needs a number factor"),
            ('import numeric\nnumeric.sum(numeric.array([[1, 2]], {"backend": "python"}), 5)\n', "axis 5 is outside the 2D array"),
            ('import numeric\nnumeric.softmax(numeric.array([1, 2], {"backend": "python"}), 0 - 2)\n', "axis -2 is outside the 1D array"),
            ('import numeric\nnumeric.gradient_step(5, 5, 0.1)\n', "needs parameters and gradients as array handles or lists of handles"),
            ('import numeric\na = numeric.array([1, 2], {"backend": "python"})\nnumeric.gradient_step([a], [a, a], 0.1)\n', "needs lists of the same length"),
            ('import numeric\na = numeric.array([1, 2], {"backend": "python"})\nb = numeric.array([1, 2, 3], {"backend": "python"})\nnumeric.gradient_step(a, b, 0.1)\n', "arrays with the same shape"),
            ('import numeric\na = numeric.array([1, 2], {"backend": "python"})\nnumeric.gradient_step(a, a, 0 - 1)\n', "learning_rate as a non-negative number"),
            ('import numeric\nnumeric.available("bogus")\n', "needs 'python', 'numpy' or 'torch'"),
            ('import numeric\nnumeric.shape(5)\n', "needs a numeric array handle"),
            ('import numeric\nnumeric.shape({"__numeric_handle__": 999999})\n', "already released or is not valid"),
        ]
        for source, needle in cases:
            with self.subTest(source=source):
                result = both_error(self, source)
                self.assertIn(needle, result[3])


class NumericNumpyBackendTests(unittest.TestCase):
    def test_numpy_backend_when_installed(self):
        if not has_numpy():
            self.skipTest("NumPy is not installed")
        source = """
import numeric
import math

opts = {"backend": "numpy"}
print(numeric.backend() == "numpy", numeric.available("numpy"))
a = numeric.array([[1, 2], [3, 4]], opts)
b = numeric.array([[5, 6], [7, 8]], opts)
print(numeric.shape(a), numeric.dtype(a))
print(numeric.tolist(numeric.matmul(a, b)))
print(numeric.tolist(numeric.transpose(a)))
print(numeric.sum(a), numeric.tolist(numeric.sum(a, 0)), numeric.tolist(numeric.mean(a, 1)))
sm = numeric.tolist(numeric.softmax(numeric.array([1.0, 2.0, 3.0], opts)))
print(math.abs(sm[0] - 0.09003057317038046) < 0.000001, math.abs(sm[2] - 0.6652409557748219) < 0.000001)
sm2 = numeric.tolist(numeric.softmax(numeric.array([[1.0, 2.0], [0.0, 0.0]], opts), 1))
print(math.abs(sm2[0][0] - 0.2689414213699951) < 0.000001, math.abs(sm2[1][1] - 0.5) < 0.000001)
p = numeric.array([1.0, 2.0, 3.0], opts)
g = numeric.array([0.5, -0.5, 1.0], opts)
u = numeric.tolist(numeric.gradient_step(p, g, 0.1))
print(math.abs(u[0] - 0.95) < 0.000001, math.abs(u[2] - 2.9) < 0.000001)
d = numeric.array([0.0, 0.0], opts)
print(numeric.tolist(numeric.gradient_step([p], [g], 0.1)[0]) == numeric.tolist(numeric.gradient_step(p, g, 0.1)))
print(numeric.item(numeric.matmul(numeric.array([[2.0]], opts), numeric.array([[3.0]], opts))))
z = numeric.zeros([2, 3], {"backend": "numpy", "dtype": "int64"})
print(numeric.tolist(numeric.sum(z, 1)), numeric.dtype(z))
"""
        output = both_output(self, source)
        self.assertEqual(
            output,
            "true true\n"
            "[2, 2] float64\n"
            "[[19, 22], [43, 50]]\n"
            "[[1, 3], [2, 4]]\n"
            "10 [4, 6] [1.5, 3.5]\n"
            "true true\n"
            "true true\n"
            "true true\n"
            "true\n"
            "6\n"
            "[0, 0] int64\n",
        )

    def test_backend_mismatch_when_numpy_installed(self):
        if not has_numpy():
            self.skipTest("NumPy is not installed")
        source = """
import numeric
a = numeric.array([1, 2], {"backend": "python"})
b = numeric.array([1, 2], {"backend": "numpy"})
try {
    numeric.add(a, b)
} catch err {
    print(err.message)
}
try {
    numeric.gradient_step(a, b, 0.1)
} catch err {
    print(err.message)
}
"""
        output = both_output(self, source)
        self.assertIn("needs both arrays from the same backend, but got python and numpy.", output)
        self.assertIn("needs parameter and gradient arrays from the same backend.", output)


if __name__ == "__main__":
    unittest.main()
