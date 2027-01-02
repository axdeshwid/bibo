# Bibo 2.12.1 · Faster startup and integer loops

[Türkçe](release-v2.12.1-tr.md)

The default engine no longer loads the full scope analysis and an unused Python feature module at startup. The VM delays path handling until needed. Eligible integer loops use a lazy range. Existing scripts need no changes.

1300 tests. Python 3.10 or newer. The Windows installer is unsigned. VS Code 0.8.1 is unchanged.

```bibo
i = 1
total = 0
while i <= 200000 {
    total += i
    i += 1
}
print(total, i)  # 20000100000 200001
```

## Measurements

Windows x64, Python 3.11.6, 2 January 2027. Three checkouts ran identical scripts in fresh processes. The six possible orders ran three times each after two warm-ups. All outputs checked. Medians in milliseconds include startup.

| Program | 2.11.0 (ms) | 2.12.0 (ms) | 2.12.1 (ms) | Δ / 2.12.0 |
|---|---:|---:|---:|---:|
| fib(25) | 94.530 | 95.300 | 90.115 | -5.44% |
| loop 200000 | 83.662 | 86.374 | 73.163 | -15.30% |
| loop local 200000 | 90.112 | 93.213 | 79.008 | -15.24% |
| for range 200000 | 70.749 | 72.368 | 68.225 | -5.72% |
| closures 100000 | 88.921 | 89.374 | 81.558 | -8.75% |
| string build 4000 | 61.204 | 65.777 | 61.288 | -6.83% |
| map ops 50000 | 111.652 | 116.955 | 116.561 | -0.34% |
| startup | 57.697 | 60.492 | 56.475 | -6.64% |

All eight medians fell against 2.12.0. Compared with 2.11.0, map operations took 4.40% longer and string building took 0.14% longer. Small differences can reflect process variability. The independent five-run series below, in seconds with one warm-up, showed mixed results including slower global loops (+6.7%), closures (+18.0%) and VM loops (+15.7% and +4.3%).

A [12-run alternating VM check](https://github.com/axdeshwid/bibo/blob/v2.12.1/tools/benchmarks/results/v2.12.1-vm-paired.json) after two warm-ups showed shorter startup (112.07 to 60.94 ms) and shorter loops (928.87 to 865.44 ms and 933.61 to 895.37 ms).

Bibo columns use the default engine. Bibo VM columns use the virtual machine. Both run `.bibo` files. The Python column measures equivalent `.py` files run with CPython.

| Program | Bibo v2.12.0 | Bibo v2.12.1 | Bibo VM v2.12.0 | Bibo VM v2.12.1 | Python 3.11 |
|---|---:|---:|---:|---:|---:|
| fib(25) | 0.100 | 0.097 | 0.471 | 0.387 | 0.077 |
| loop 200000 | 0.079 | 0.085 | 0.975 | 1.127 | 0.102 |
| loop local 200000 | 0.078 | 0.069 | 1.083 | 1.130 | 0.077 |
| for range 200000 | 0.071 | 0.068 | 0.754 | 0.643 | 0.080 |
| closures 100000 | 0.085 | 0.100 | 0.477 | 0.411 | 0.103 |
| string build 4000 | 0.063 | 0.061 | 0.151 | 0.076 | 0.064 |
| map ops 50000 | 0.115 | 0.107 | 1.063 | 0.977 | 0.116 |
| startup | 0.063 | 0.061 | 0.141 | 0.067 | 0.064 |
| startup (python -m) | 0.102 | 0.097 | 0.202 | 0.098 | 0.068 |

Library operations on Bibo’s default engine, one warm-up and seven measured runs. No network for local dispatch. GUI and matrix times rose by 7.1% and 1.8% in this series.

| Operation | 2.12.0 (ms) | 2.12.1 (ms) |
|---|---:|---:|
| `gui.listbox` · 2,000 items | 32.878 | 35.215 |
| `game.mat4_multiply` · 500 products | 8.953 | 9.113 |
| `web.handle` · 100 calls, 20 routes | 14.790 | 8.857 |
| `text.split` · 4,000 separators | 0.344 | 0.186 |

[Raw measurements](https://github.com/axdeshwid/bibo/tree/v2.12.1/tools/benchmarks/results) · [Test report](https://axdeshwid.github.io/bibo/comparisons.html#launch)
