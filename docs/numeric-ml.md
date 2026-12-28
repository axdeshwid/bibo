# Numeric arrays and machine learning (`numeric`)

`numeric` gives Bibo array handles, matrix operations, a numerically stable
softmax and a gradient-step helper for small machine-learning workloads. It
supports three backends:

| Backend | Requirement | Notes |
|---|---|---|
| `python` | none | Built-in pure-Python fallback for 1D and 2D arrays. |
| `numpy` | `python -m pip install numpy` | NumPy arrays, arbitrary dimensions; the default backend when NumPy is installed. |
| `torch` | `python -m pip install torch` | PyTorch tensors; operations use the tensor's device. |

`numeric.backend()` returns the default (`numpy` when installed, otherwise
`python`). `numeric.backends()` lists the available backends and
`numeric.available(name)` checks one. Pass `{"backend": "python"}` (or
`"numpy"` / `"torch"`) in an options map to choose explicitly; the option
`dtype` accepts `float64` (default), `float32`, `int64` and `int32`.

Arrays are opaque handles. Data stays in the backend; only `shape`, `dtype`,
`tolist` and `item` bring information back to Bibo. Use the same backend for
both operands of an operation. The module works on both engines; pure-Python
tests run everywhere and NumPy tests skip when NumPy is absent.

## API

| Function | Meaning |
|---|---|
| `numeric.backend()`, `numeric.backends()`, `numeric.available(name)` | Backend discovery. |
| `numeric.array(data, options = {})` | Create an array from a number or nested list of numbers. Python backend accepts 1D and 2D; NumPy and Torch accept up to 8D. |
| `numeric.zeros(shape, options = {})`, `numeric.ones(shape, options = {})` | Constant arrays; `shape` is a list such as `[2, 3]`. |
| `numeric.shape(a)`, `numeric.dtype(a)` | Shape as a list of whole numbers and normalized dtype text. |
| `numeric.tolist(a)` | Convert to nested Bibo lists of numbers. |
| `numeric.item(a)` | Return the single number of a one-element array; error otherwise. |
| `numeric.matmul(a, b)` | Matrix product of two 2D arrays with matching inner dimensions. |
| `numeric.dot(a, b)` | Dot product of two 1D vectors as a number. |
| `numeric.add(a, b)`, `numeric.subtract(a, b)`, `numeric.multiply(a, b)` | Element-wise operations on arrays with the same shape. |
| `numeric.scale(a, factor)` | Multiply every element by a number. |
| `numeric.transpose(a)` | Transpose a 2D array. |
| `numeric.sum(a, axis = null)`, `numeric.mean(a, axis = null)` | Reduction to a number (axis `null`) or along axis `0`/`1` to an array. |
| `numeric.softmax(a, axis = null)` | Numerically stable softmax along the last axis by default, or along `0`/`1`. |
| `numeric.gradient_step(parameters, gradients, learning_rate)` | Return new parameters `p - learning_rate * g` without changing inputs; pass one array pair or two equal-length lists of handles. |

Options maps are validated: unknown keys, unknown backends, invalid dtypes,
ragged nested lists, non-finite numbers, shape mismatches and missing optional
backends raise clear runtime errors.

## Example: matrix operations

```bibo
import numeric

a = numeric.array([[1, 2], [3, 4]])
b = numeric.array([[5, 6], [7, 8]])
print(numeric.backend(), numeric.shape(a), numeric.dtype(a))
print(numeric.tolist(numeric.matmul(a, b)))    # [[19, 22], [43, 50]]
print(numeric.tolist(numeric.transpose(a)))    # [[1, 3], [2, 4]]
print(numeric.sum(a), numeric.tolist(numeric.sum(a, 0)), numeric.tolist(numeric.mean(a, 1)))
print(numeric.dot(numeric.array([1, 2, 3]), numeric.array([4, 5, 6])))   # 32
```

## Example: softmax

`softmax` subtracts the maximum along the selected axis before exponentiating,
so large logits do not overflow.

```bibo
import numeric

logits = numeric.array([1.0, 2.0, 3.0])
print(numeric.tolist(numeric.softmax(logits)))     # about [0.09003, 0.24473, 0.66524]
rows = numeric.array([[1.0, 2.0], [0.0, 0.0]])
print(numeric.tolist(numeric.softmax(rows, 1)))    # each row sums to 1
```

The result is always `float64`; the Python fallback computes the same formula
with row or column passes for 2D input.

## Example: a gradient step and linear regression

`gradient_step` is a plain parameter update, not an autograd engine: compute
gradients with explicit numeric operations (or with PyTorch/NumPy inside the
backend) and pass them in. Inputs are not mutated.

A complete linear regression for `y = 2x + 1` using only numeric operations:

```bibo
import numeric

x = numeric.array([[0.0, 1.0], [1.0, 1.0], [2.0, 1.0], [3.0, 1.0]])
y = numeric.array([[1.0], [3.0], [5.0], [7.0]])
weights = numeric.zeros([2, 1])

i = 0
while i < 500 {
    prediction = numeric.matmul(x, weights)
    error = numeric.subtract(prediction, y)
    loss = numeric.mean(numeric.multiply(error, error))
    gradient = numeric.scale(numeric.matmul(numeric.transpose(x), error), 2.0 / 4.0)
    weights = numeric.gradient_step(weights, gradient, 0.1)
    i = i + 1
}
print(numeric.tolist(weights))   # close to [[2], [1]]
```

The same example runs on `python` and `numpy` with the same results; see
`examples/numeric/linear_regression.bibo`, `softmax.bibo` and `matmul.bibo`.

## Using PyTorch

When PyTorch is installed, create arrays with `{"backend": "torch"}`. Tensors
stay as handles and operations run with PyTorch kernels on the tensor's device.
`tolist` and `item` detach and move the value to CPU. `gradient_step` performs
a plain update; to use PyTorch's autograd, compute gradients with tensors
through the `py` module or convert values with `tolist` and pass them back.

## Limits

- The Python backend supports only 1D and 2D arrays and element-wise operations
  on equal shapes; there is no broadcasting in the fallback. Use NumPy or Torch
  for higher ranks or broadcasting-style code.
- Broadcasting is also rejected by `numeric` on NumPy and Torch for the binary
  operations; shapes must match (except matrix inner dimensions in `matmul`).
- Large arrays stay in the backend, but `tolist` copies the whole array into
  Bibo lists. Arrays are limited to 10,000,000 elements per call.
- There is no autograd, optimizer state, data loader or GPU memory management.
  For large training jobs use PyTorch directly through `py` and keep tensors as
  handles.
- NumPy and PyTorch are optional packages installed in the same Python that
  runs Bibo (`bibo.cmd` and the launcher enable site-packages lazily when
  `numeric` or `py` is imported).
