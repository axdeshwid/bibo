# Bibo 2.12.0

[Türkçe](release-v2.12.0-tr.md) · [Measurements](../core-212.md) · [Examples](../examples.md)

## Standard library

Draw once with `gui.circle` and animate with `gui.move`. Use `game.reflect` on impact. `web.resolve` inspects an endpoint without executing it. The router supports HEAD fallback and reports allowed methods. Lists can be grouped or chunked, and `media.wav_info` reads audio metadata without loading the recording.

```sh
bibo run examples/libraries/court.bibo
bibo run examples/libraries/routes.bibo
```

1285 automated tests. VS Code 0.8.1 highlights `**=`.

Windows x64, Python 3.11.6, 1 January 2027. Medians in seconds from five fresh processes after one warm-up per case, including startup. Both versions ran on the same machine. All eight launcher medians increased by 0.5–10.7%. Small differences can reflect load and startup noise. The separate module invocation improved. [Alternating versions](https://github.com/axdeshwid/bibo/blob/v2.12.0/tools/benchmarks/results/v2.12.0-paired.json) for 12 runs per case after two warm-ups gave a smaller 0.8–5.3% increase.

Bibo columns use the default engine. Bibo VM columns use the virtual machine. Both run `.bibo` files. The Python column measures equivalent `.py` files run with CPython.

| Program | Bibo v2.11.0 | Bibo VM v2.12.0 | Bibo v2.12.0 | Python 3.11 |
|---|---:|---:|---:|---:|
| fib(25) | 0.091 | 0.436 | 0.101 | 0.082 |
| loop 200000 | 0.081 | 1.029 | 0.088 | 0.106 |
| loop local 200000 | 0.080 | 0.973 | 0.088 | 0.080 |
| for range 200000 | 0.071 | 0.708 | 0.074 | 0.088 |
| closures 100000 | 0.089 | 0.461 | 0.089 | 0.082 |
| string build 4000 | 0.063 | 0.131 | 0.064 | 0.061 |
| map ops 50000 | 0.110 | 1.013 | 0.115 | 0.111 |
| startup | 0.062 | 0.114 | 0.067 | 0.062 |
| startup (python -m) | 0.116 | 0.138 | 0.101 | 0.060 |

Library calls on Bibo’s default engine, median milliseconds across seven runs after one warm-up. Outputs verified. Local dispatch excludes network time.

| Workload | 2.11.0 (ms) | 2.12.0 (ms) |
|---|---:|---:|
| `gui.listbox` · 2,000 items | 47.333 | 25.107 |
| `game.mat4_multiply` · 500 products | 27.029 | 9.777 |
| `web.handle` · 100 requests, 20 routes | 343.168 | 10.843 |
| `text.split` · 4,000 separators | 73.759 | 0.222 |

[Raw samples](https://github.com/axdeshwid/bibo/tree/v2.12.0/tools/benchmarks/results) · [HTTP latency and memory](https://axdeshwid.github.io/bibo/comparisons.html#libraries)

## Upgrading from 2.11.0

Python 3.10 or newer is required. Existing `range` and `sqlite.query` calls still return lists. For large queries consumed one row at a time, use `sqlite.each_row`. Returning `false` stops delivery. The default page size is 256 rows. The count includes the final callback.

`**=` accepts names and indexed targets. For simple variables in code shared with 2.11.0, write `n = n ** 2`. Sorting is stable and preserves its input. The compilers share declaration order. Shadowed reads no longer suppress unused outer import warnings. Review tests matching exact error columns. Older module caches refresh as needed.

## Verification

`bibo run examples/stream_rows.bibo` prints 4, 9 and 2 on separate lines. Use `bibo docs` to open the offline guide. The following program prints 9 on both engines.

```bibo
xs = [3]
xs[0] **= 2
print(xs[0])
```
