# GitHub release: v0.11.0

Create it at: repository -> Releases -> "Draft a new release".
Choose the new tag `v0.11.0`, paste the title and the notes below, and upload
`dist/BiboSetup.exe` and `dist/bibo-0.4.0.vsix` as release assets (both are
built with `python tools/build_installer.py`). Run
`python tools/release_check.py --tests --installer` first.

**Title:** Bibo v0.11.0 - sets, bitwise operators, slice steps, finally, and json and time modules

---

## What's new

v0.11.0 is the language pack release. Bibo gains the types and control-flow
features that were on the roadmap: sets, bitwise operators, slice steps and
`finally`, plus two new standard library modules for JSON and time. Every
feature works the same on the default Bibo engine and the reference VM, with
the same errors, line numbers and call traces.

### Added

- **Sets:** `{1, 2, 3}` is a set (`{}` stays a map, `{1}` is a set with one
  item, `set()` makes an empty set). Sets are ordered: printing and `for`
  loops follow the first-addition order. They hold numbers, text, booleans and
  null; `1` and `1.0` are the same item while `true` and `1` are different.
  Use `|` union, `&` intersection, `-` difference and `^` symmetric
  difference, `add(set, value)`, `remove(set, value)` and
  `discard(set, value)`, plus `len`, `in` / `not in`, `for`, equality and
  `type(s) == "set"`. Empty sets print as `set()` and other sets as
  `{1, 2}`. Lists, maps and sets cannot be items and give a clear error; JSON
  rejects sets with a hint to convert them to a list first.
- **Bitwise operators:** `&`, `|`, `^`, `~`, `<<`, `>>` and the augmented
  forms `&=`, `|=`, `^=`, `<<=`, `>>=` on whole numbers only. Precedence
  follows Python (`<<`/`>>`, then `&`, `^`, `|`, below `+`/`-` and above
  comparisons). Negatives use two's-complement rules (`-7 >> 1` is `-4`,
  `~x` is `-(x + 1)`); booleans, decimals and negative shifts give friendly
  errors. On two sets, `&`, `|`, `^` and `-` are set operations.
- **Slice steps:** `items[start:end:step]` for lists and strings, including
  omitted parts (`items[::-1]`, `items[::2]`, `text[1::3]`), whole-number
  float steps, Python-style clipping and a clear error for a zero step.
- **`finally`:** `try { ... } catch err { ... } finally { ... }` and
  `try { ... } finally { ... }` without a catch block. The finally block runs
  on normal completion, errors, `return`, `break`, `continue` and `exit()`;
  an error or return inside finally replaces the earlier outcome. Nested
  finally blocks and errors inside called functions keep the same line,
  column and call trace as the VM.
- **`json` module:** `json.parse(text)` reads JSON into maps, lists, numbers,
  strings, booleans and null with friendly line/column errors;
  `json.stringify(value)` returns JSON text; `json.stringify(value, true)`
  and `json.pretty(value)` indent with two spaces. Sets and functions cannot
  be stored in JSON. `web.json_parse` and `web.json` keep working, and the
  Bibo-built website now reads benchmark results with `json.parse`.
- **`time` module:** `time.timestamp()` (seconds since 1970 as a decimal),
  `time.today()` (`YYYY-MM-DD`), `time.now()` (a map with `date`, `time`,
  `year`, `month`, `day`, `hour`, `minute`, `second`), `time.clock()` (a
  monotonic timer for measuring code) and `time.sleep(seconds)`.
- **VS Code extension 0.4.0:** highlights `finally`, the bitwise operators
  and `set`, `add`, `remove` and `discard`.
- **Tests and docs:** `tests/test_v11.py` adds 20 tests that run on both
  engines; `bibo test v11 -v` runs the new group. The suite now has 629
  tests. README, README.tr, the web guides, comparison pages and the
  examples docs document every new feature.

### Changed

- `try` accepts `finally` and `try ... finally` without `catch`. The REPL
  waits for `catch` or `finally` after a `try` block and continues lines
  after bitwise operators.
- The standard library now has ten modules: `files`, `json`, `lists`, `maps`,
  `math`, `random`, `sqlite`, `text`, `time` and `web`.
- Version bumped to 0.11.0; the VS Code extension is 0.4.0
  (`bibo-0.4.0.vsix`).
- Existing error messages for `len`, `in` and `for` keep their wording, and
  the website keeps working with the new `json` module.

### Install

- **Windows:** download `BiboSetup.exe` (needs Python 3.10 or newer) or
  `bibo-0.4.0.vsix` from the release page. The installer includes the website
  sources, examples, docs and benchmarks.
- **From source:** `bibo run`, `bibo serve` and `bibo test` work from the
  project root; `python -m bibo` remains the fallback without installing.
- Try the new features: `bibo run examples/hello.bibo`, or run
  `bibo test v11 -v` from the project folder.
