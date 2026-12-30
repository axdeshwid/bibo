# Debugging, profiling and fuzzing

Bibo ships an interactive debugger (`bibo debug`), a function profiler
(`bibo profile`) and a differential fuzzer (`tools/fuzz.py`). The debugger and
profiler run programs on the reference stack VM so line and call events are
exact; the fast Python backend is unaffected and stays the default for normal
runs. Both commands need only the Python standard library. The [Bibo IDE](ide.md)
(`bibo ide`) runs this debugger in a Debugger tab with gutter breakpoints and
quick command buttons.

## Debugger: `bibo debug`

```bash
bibo debug examples/hello.bibo
bibo debug --break 7 my_program.bibo arg1 arg2
bibo debug --help
```

The program starts paused and prints a `(bibo) ` prompt. `--break LINE` (or
`-b LINE`) sets a breakpoint before the first prompt; arguments after the file
name become the program's `args` list.

| Command | Action |
|---|---|
| `break <line>` / `b <line>` | Set a breakpoint on a line of the main file. |
| `clear <line>` | Remove a breakpoint. |
| `breakpoints` | List current breakpoints. |
| `run` / `r` | Start the program. Before `run`, other execution commands report that the program has not started. |
| `continue` / `c` | Resume until the next breakpoint. |
| `step` / `s` | Stop at the next executed line, entering function calls and imported modules. |
| `next` / `n` | Stop at the next executed line in the current frame or an outer frame (steps over calls). |
| `print <name>` / `p` | Print a local or global variable with `format_repr` (strings are quoted). |
| `locals`, `globals` | List defined local variables or user globals. |
| `bt` / `where` | Show the call stack: current function and line first, then callers. |
| `list` / `l` | Show two source lines around the current line with a `>` marker. |
| `help` / `h` / `?` | Show the command list. |
| `quit` / `q` | Leave the debugger. |

When execution stops, the prompt shows the file, line, reason and source line:

```text
Bibo debugger (VM). Type help for commands.
(bibo) break 7
Breakpoint at line 7.
(bibo) run

Stopped at demo.bibo:7 [breakpoint]
  7: y = add(x, 5)
(bibo) print x
x = 1
(bibo) next

Stopped at demo.bibo:8 [next]
  8: print("sum:", y)
(bibo) print y
y = 6
(bibo) continue

sum: 6
done 3
Program finished.
```

Details:

- Breakpoints apply to line numbers of the main file. Stepping enters imported
  module functions and reports their file names and source lines; a breakpoint
  on a loop body line stops on every iteration until cleared.
- `next` remembers the call depth where it was issued. Inside a called function
  lines do not stop execution; returning to the caller's next line does.
- The debugger pauses before executing the first instruction of a source line.
  A variable assigned on the stopped line has its value from before that line
  runs. A breakpoint at a call line stops once; returning from the call does
  not stop at the same line again.
- `quit` during execution stops the program immediately; `finally` blocks of
  the interrupted frames do not run. `exit(code)` from the program prints
  `Program exited with code <code>.` and returns that code. Uncaught runtime
  errors are printed with the normal formatted error and exit code 1.
- `bibo debug` uses `sys.stdin` and `sys.stdout`, so commands can be piped for
  scripted sessions:

  ```bash
  printf "break 7\nrun\nprint x\ncontinue\n" | bibo debug demo.bibo
  ```

Limits: the debugger is terminal-based and local; there is no DAP/remote
attach, conditional breakpoint or watch expression yet. Use `print`, `locals`
and `globals` at a stop to inspect state, or `raise`/`print` in the program.

## Profiler: `bibo profile`

```bash
bibo profile my_program.bibo
bibo profile --sort self --limit 10 my_program.bibo
bibo profile --json --sort name my_program.bibo > profile.json
```

`bibo profile` runs the program on the reference VM, lets it print its normal
output, then prints a table with calls and time per Bibo function:

```text
answer: 165
Bibo profile (VM): fib.bibo

Function                  Calls    Total ms    Self ms    Avg ms
----------------------------------------------------------------
fib                         531      18.548      3.051     0.035
workload                      1       3.073      0.021     3.073
```

| Option | Meaning |
|---|---|
| `--sort total` | Sort by total time, largest first (default). |
| `--sort self` | Sort by self time, largest first. |
| `--sort calls` | Sort by call count, largest first. |
| `--sort name` | Sort by function name. |
| `--limit N` | Show at most `N` rows (default 20, `0` shows all). |
| `--json` | Print JSON instead of the table. |

Meaning of the columns:

- **Calls:** number of times the function was entered through a Bibo call.
- **Total ms:** wall time spent in the function including time in functions it
  called; summed over every call. A recursive function therefore reports the
  sum of all call durations, which is larger than the time of its outermost
  call.
- **Self ms:** total time excluding time spent in called Bibo functions.
- **Avg ms:** total time divided by calls.

With `--json` the program output still comes first on stdout; the report is a
JSON object written after it:

```json
{
  "file": "fib.bibo",
  "functions": [
    {
      "name": "fib",
      "calls": 531,
      "total_ms": 18.548,
      "self_ms": 3.051,
      "average_ms": 0.035
    }
  ]
}
```

Built-in functions (`print`, `len`, module functions implemented in Python) are
not counted; Bibo functions called from other Bibo functions, imported modules
and recursive calls are. If the program raises an uncaught error or calls
`exit`, the profile is still printed and the command returns the program's exit
code (1 for a runtime error). Timing uses `time.perf_counter` and is meant for
finding hot Bibo functions, not for sub-microsecond benchmarks. The profiler
adds per-call timing overhead to the VM; compare relative numbers rather than
absolute times between runs.

## Differential fuzzing

`tools/fuzz.py` runs every seed in `tests/fuzz_corpus.json` plus generated and
mutated programs on both engines and compares output, error kind, message,
line, column and call trace:

```bash
python tools/fuzz.py --iterations 120 --seed 1
python tools/fuzz.py --update-corpus       # add a failing program to the corpus
```

The corpus has 38 seeds covering arithmetic, strings and escapes, indexing and
slices, maps and sets, closures, default parameters, unpacking, chained
comparisons, augmented assignment, bitwise operators, f-strings, loops with
`break`/`continue`/`finally`, error values and traces, higher order functions
and small `math` and `numeric` examples. CI runs 120 additional generated and
mutated cases on every push, seeded with the workflow run number. A mismatch,
crash or unhandled Python exception fails the job.

## Exit codes and errors

| Command | Situation | Exit code |
|---|---|---|
| `bibo debug` | program finished, debugger quit, or program called `exit(0)` | 0 |
| `bibo debug` | program called `exit(n)` | `n` |
| `bibo debug` | syntax or uncaught runtime error | 1 |
| `bibo debug` / `bibo profile` | missing or unreadable file, bad option, invalid breakpoint line | 2 |
| `bibo profile` | program finished or called `exit(0)` | 0 |
| `bibo profile` | program called `exit(n)` | `n` |
| `bibo profile` | syntax or uncaught runtime error | 1 |

`bibo --help` lists both commands. `bibo debug --help` and
`bibo profile --help` show their usage text.
