# Bibo platform roadmap: from learning language to full-spectrum language

Status: planning document, 28 December 2026. Target releases: v2.3.0 to v2.9.0. v3.0.0 is not part of this plan.

## 1. Purpose

Bibo v2.2.0 is a small, dependency-free language for learning, small scripts, helper tools and small web applications. Its documentation currently lists desktop GUI, mobile applications, 2D/3D games, audio/video processing, heavy machine learning, drivers/system programming and high-traffic production web servers as things Bibo "is not for". That wording describes today's missing capabilities, not a permanent limit of the language.

This roadmap turns those limits into engineering work with a concrete architecture, release sequence, acceptance criteria and tests. After v2.9.0, a Bibo programmer must be able to build and run:

- desktop GUI programs on Windows, Linux and macOS;
- mobile applications through a supported build path;
- 2D and 3D games and visual demos;
- audio and video processing tools;
- numeric and machine-learning workloads using native acceleration;
- user-space systems tools, native library bindings and native extensions, plus a documented C path for kernel-mode or driver-adjacent code;
- high-traffic web services with TLS, real concurrency, graceful shutdown and an external worker option.

## 2. Principles

1. **Zero mandatory dependencies.** The core interpreter and the built-in modules still run on Python 3.10+ with only the standard library. Optional packages (PySide6, Kivy, pygame, NumPy, PyTorch, FFmpeg, Gunicorn, Waitress, and so on) are never required to run Bibo itself.
2. **Both engines stay in parity.** Every new builtin or module works on the fast Python backend and on the reference VM, with identical results and error messages. Tests run the same source on both engines.
3. **Explicit opt-in for native power.** Importing `py`, `process`, `native` or `net` is visible in the source. Code that can read files, start processes, open sockets or call native libraries says so at the top of the file.
4. **Honest claims.** "Possible" means there is an API, documentation, a runnable example and a test. "Production" means measured concurrency, timeouts, limits, TLS and graceful shutdown. External toolchains and accounts (Android SDK, app stores, kernel build tools, PyPI) are named as prerequisites, not hidden.
5. **Semantic versioning.** Each minor release v2.3 to v2.9 is backward compatible. Breaking cleanups wait for v3.0.0, which is not touched in this plan.
6. **Small core, broad reach.** Bibo does not reimplement Qt, OpenGL, FFmpeg, BLAS or the Linux kernel. It provides clean bridges and thin, well-tested convenience modules on top of the platform and the Python ecosystem.
7. **Security is documented, not implied.** The bridge and FFI modules grant the full permissions of the running process. Bibo has no sandbox. Untrusted code needs an operating-system sandbox, exactly like the existing `files` module.

## 3. Current state (v2.2.0)

- Runtime: lexer, parser, bytecode compiler, reference stack VM and fast Python backend in about 13,600 lines of Python with no third-party imports.
- Standard library: ten modules written in Bibo (`math`, `text`, `lists`, `random`, `maps`, `files`, `json`, `time`, `web`, `sqlite`) plus lazy Python helpers for the low-level parts.
- Web: route maps, templates, sessions, cookies, CSRF helpers, password hashing, uploads, static files, SQLite and an HTTP client. The server is plain HTTP and serializes handler calls even in threaded mode.
- Tooling: `bibo run`, `bibo serve`, `bibo test`, `bibo fmt`, `bibo lint`, `bibo lsp`, VS Code extension 0.8.0, browser playground, Windows installer, wheel and sdist.
- Not available today: FFI, subprocesses, sockets, TLS server, native GUI, game loop and input, audio/video devices and codecs, numeric arrays and GPU tensors, mobile packaging, debugger and profiling, production worker management.

## 4. Domain gap analysis

| Domain | Blocker in v2.2.0 | Enabler | Target release | Acceptance criterion |
|---|---|---|---|---|
| Desktop GUI | No window, widget or event API | `py` bridge to Tkinter/PySide6/PyQt plus optional `gui` helpers | v2.3 bridge, v2.6 helpers | A window app with a button callback runs on Windows, Linux and macOS |
| Mobile apps | No touch events, no mobile packaging | `py` bridge to Kivy/BeeWare, project template and build wrapper | v2.3 bridge, v2.8 packaging | Template builds an Android APK when Buildozer and the Android SDK are installed |
| 2D/3D games | No display, input, audio or GPU access | `py` bridge to pygame/ModernGL/Panda3D, Tkinter Canvas fallback, game loop timing and vector helpers | v2.3 bridge, v2.6 toolkit | Pong and a rotating 3D cube example run from the examples gallery |
| Audio/video | Only raw byte lists and files | `py` bridge to `wave`, `sounddevice`, PyAV/OpenCV; `process` for FFmpeg; `media` helpers | v2.3 bridge, v2.4 process, v2.6 helpers | Generate and read a WAV tone; transcode or extract frames with FFmpeg/OpenCV when installed |
| Heavy ML | No arrays, tensors or GPU | `py` handles for NumPy/PyTorch arrays without element-by-element copies; `numeric` helpers | v2.3 bridge, v2.7 numeric | Matrix multiply with NumPy; a small PyTorch training step when PyTorch is installed |
| Drivers and systems | No FFI, processes or sockets | `py` bridge (ctypes), first-class `native` FFI, `process`, `net`, C stub generator and docs | v2.3 bridge, v2.4 process/net, v2.5 native | Call libc/kernel32, define ctypes structures, load a shared library, spawn a process, open a TCP socket; kernel-mode drivers use an external C toolchain |
| High-traffic production web | Single process, serialized handlers, no TLS, no keep-alive, no worker model | `web` production runtime: worker processes, TLS, keep-alive, timeouts, proxy headers, graceful shutdown, WSGI adapter | v2.4 | Concurrent slow requests overlap across workers; TLS handshake passes; load test with 1,000 requests passes; WSGI adapter runs under Waitress or Gunicorn |
| Tooling and onboarding | No project templates, no dependency doctor, no debugger | `bibo new`, `bibo doctor`, debugger/profiler design, examples gallery | v2.8 and v2.9 | New project from template runs and passes tests; doctor reports optional capabilities |

### 4.1 Desktop GUI

The fastest path is the Python bridge. Tkinter ships with the official Python installers on Windows and macOS and with `python3-tk` on Linux; PySide6, PyQt6 and Kivy are optional packages that provide native widgets or mobile UI. The bridge exposes modules, classes, methods, keyword arguments, constants and callbacks. Tkinter's `mainloop` blocks the interpreter in the same way Python's does; callbacks re-enter Bibo through `engine.call_function`.

A thin `gui` module in v2.6 wraps the Tkinter subset that 90 percent of small tools need (window, label, button, entry, text, listbox, grid, dialog, after timer) and raises a clear error with install hints when Tk is missing. Larger toolkits stay available through `py.load` without a wrapper for every widget.

### 4.2 Mobile applications

Bibo runs on CPython, so the supported mobile path is the Python mobile toolchain: Kivy with Buildozer for Android and iOS, or BeeWare/Toga with Briefcase for native widgets. The bridge gives full access to Kivy properties, widgets, Clock timers and storage APIs. The v2.8 `bibo new mobile` template plus `bibo doctor` checks for Java, Android SDK, NDK and Buildozer, and `tools/mobile_build.py` shells out to the external toolchain. Code signing, app store accounts and provisioning profiles remain external prerequisites, as they are for every language.

### 4.3 2D and 3D games

- 2D: pygame (SDL2) through the bridge, or Tkinter Canvas for small games without an extra package. Input, surfaces, sprites, sound and fonts are pygame objects held as handles.
- 3D: ModernGL (OpenGL 3.3+), Panda3D or Ursina through the bridge. Bibo passes buffers and matrices as handles, avoiding per-vertex Python loops.
- Core additions in v2.6: `time.clock` already exists for frame timing; a `math` vector helper or standalone `game` module adds `vec2`, `vec3`, `mat4`, lerp and clamp; templates include a game loop with fixed timestep and a headless test mode.
- Performance rule: gameplay logic runs in Bibo; vertex buffers, physics and shader work stay in native libraries kept as handles.

### 4.4 Audio and video

- Audio generation and WAV I/O work with the standard library (`wave`, `struct`, `array`) through the bridge; tests generate a sine tone and verify the file header and sample count.
- Microphone, speakers and low-latency playback use optional `sounddevice` or `pygame.mixer`; these are reported by `bibo doctor`.
- Video and codec work delegates to FFmpeg through the `process` module (v2.4) with an argv list, no shell; `media` helpers in v2.6 wrap probe, transcode, thumbnail and frame extraction. OpenCV and PyAV via the bridge cover camera and frame processing.
- No pure-Bibo codec implementations are planned; writing codecs from scratch is not a sensible use of the language.

### 4.5 Heavy machine learning

- NumPy arrays and PyTorch tensors are kept as Python handles; `py.call` passes slices, matrices and batches by reference. Bibo converts only scalars and small summary values back to its own values.
- The v2.3 bridge adds a zero-copy path for byte buffers: a Bibo byte list converts to `bytes`; handles expose `memoryview` and buffer protocol objects.
- v2.7 `numeric` adds helper calls for arrays (shape, dtype, reshape, matmul, sum, mean, softmax, gradient step) that dispatch to the installed backend and raise install hints when none exists. Pure-Python fallbacks cover small teaching examples without NumPy.
- GPU training and large models require the user's CUDA/ROCm or Metal runtime; Bibo does not bundle it.

### 4.6 Drivers and systems programming

- The v2.3 bridge loads `ctypes` and calls any C ABI function: `CDLL`, `argtypes`, `restype`, structures, unions, pointers, callbacks, `errno`. This covers OS APIs (Win32, POSIX), hardware SDK DLLs/shared libraries, serial and USB libraries and user-mode driver interfaces.
- v2.5 `native` makes this first-class: typed handles, `load`, `func`, `struct`, `buffer`, `pointer`, `callback`, `errno` and safer lifetime rules. `bibo cstub` or a documented template generates C glue when a library needs a compiled shim.
- Kernel-mode drivers cannot be produced from pure Bibo: they need C or Rust, kernel headers, signing and privileged installation. The documented path is a small C driver plus a Bibo user-space control tool that calls the driver through `DeviceIoControl` or `ioctl` using the native module. The plan makes user-space systems programming fully doable and gives drivers a real, documented bridge; it does not pretend a Python-hosted interpreter runs in ring 0.

### 4.7 High-traffic production web

The current `web.serve` is a learning server. v2.4 adds a production mode without breaking the simple API:

- **Workers:** `web.serve(app, port, host, {options})` or `bibo serve app.bibo --workers N --tls-cert cert.pem --tls-key key.pem --behind-proxy --access-log --graceful-timeout 15`. Each worker is a separate process with its own Bibo engine; shared state goes through SQLite and signed session files, exactly like a shared-nothing WSGI deployment. The master binds the socket, forks or spawns workers, restarts crashed ones and forwards SIGTERM/SIGINT into graceful shutdown.
- **HTTP:** keep-alive connections, request line and header limits, body limits, slow-client timeouts, chunked transfer rejection, correct 405/413/431/503 responses, `X-Forwarded-For` and `X-Forwarded-Proto` handling only when `behind_proxy` is enabled, and `Structured access logs`.
- **TLS:** Python's `ssl` module with configurable certificate, key, minimum version and optional client certificate verification. No certificate provisioning is bundled.
- **WSGI adapter:** `web.wsgi(app)` returns a WSGI callable so Gunicorn, uWSGI or Waitress can host the same app when an external worker model or async stack is wanted.
- **Limits and observability:** request counters, health-check route helper, per-route timeouts and a benchmark script (`tools/bench_web.py`) that measures latency and throughput for 1, 2 and 4 workers.
- Acceptance: two 0.5 s requests with two workers finish in under 0.8 s; TLS handshake works with a self-signed test certificate; 1,000 sequential requests return 200 with zero errors; SIGTERM drains in-flight requests before exit.

## 5. Target architecture

```
Bibo source
  -> lexer/parser/compiler (unchanged core)
  -> fast backend or VM (both engines)
       -> stdlib in Bibo (bibo/lib/*.bibo)
            -> lazy Python helpers in bibo/*module.py
                 -> optional native/ecosystem layer
                      py      : any installed Python module (Tk, Kivy, pygame, NumPy, PyTorch, ...)
                      process : external programs such as FFmpeg, Buildozer, git
                      net     : sockets and TLS for services and clients
                      native  : ctypes FFI, structures, buffers, callbacks
                      web     : production server, TLS, workers, WSGI adapter
                      media   : audio/video/image helpers (optional backends)
                      numeric : array and tensor helpers (optional backends)
```

### 5.1 Interop core (`py`, v2.3.0)

- API: `load`, `available`, `attr`, `set_attr`, `call` (positional list and keyword map), `invoke`, `item`, `set_item`, `callback`, `release`, `describe`.
- Values: Python `None`, bool, int, float and str map directly; lists and tuples become Bibo lists; bytes, bytearray and memoryview become byte lists; sets become Bibo sets; dicts with string keys become Bibo maps; everything else (modules, classes, instances, callables, dicts with non-string keys, iterators) becomes an opaque handle.
- Handles are maps `{"__py_handle__": id}` backed by a process-wide, thread-safe registry. `py.release` removes a handle. Errors on stale handles are Bibo runtime errors.
- Bibo functions passed to Python APIs are wrapped as Python callables; keyword arguments are rejected. Exceptions from Python become `BiboRuntimeError` with operation, exception type and message.
- `py.available(name)` is the supported way to write optional-backend code without crashing when a package is missing.

### 5.2 Process and network (`process`, `net`, v2.4.0)

- `process.run(argv, options)`, `process.start` returning a handle, `process.wait`, `process.kill`, `process.stdout`, `process.stderr`, environment and working-directory maps. No shell by default; a `shell: true` option is explicit and documented.
- `net.tcp_listen`, `tcp_accept`, `tcp_connect`, `send`, `recv`, `close`, `udp_socket`, `tls_context`, `tls_wrap` with timeouts and byte-list data. These power custom protocols, local services and the production web tests.
- Both modules use only the standard library (`subprocess`, `socket`, `ssl`, `selectors`) and are tested on both engines.

### 5.3 Native FFI (`native`, v2.5.0)

- `native.load(path or null)`, `native.function(lib, name, restype, argtypes, calling_convention)`, `native.struct(fields)`, `native.new(struct_handle)`, `native.read`, `native.write`, `native.buffer`, `native.pointer`, `native.callback`, `native.errno`, `native.free`.
- Thin typed wrappers over `ctypes` with the same handle registry; raw pointers are opaque handles. A `memory` view lets Bibo read and write byte lists from buffers.
- C stub template in `examples/native/` for teams that need a compiled shim, and a documented driver workflow (C kernel driver plus Bibo control tool).

### 5.4 Production web (v2.4.0)

- Keep the existing simple `web.serve(app, port, host, threaded)` behavior for learning.
- Add options map, a production runner module (`bibo/webserver.py`), TLS, keep-alive, access logs, worker supervision and `web.wsgi`.
- Document the shared-nothing rule: handlers may rely on SQLite and signed session files, not on in-memory globals across workers.
- Add benchmarks and load tests to CI with conservative thresholds.

### 5.5 Media, graphics and GUI (v2.6.0)

- `gui`: Tkinter wrapper for windows, widgets, dialogs and timers; graceful error when Tk is unavailable.
- `media`: WAV read/write helpers and FFmpeg process wrappers (probe, transcode, thumbnail, extract audio) with availability checks.
- `game`: fixed-timestep loop, `vec2`, `vec3`, `mat4` helpers and pygame/ModernGL templates.
- Examples: `hello_gui.bibo`, `pong.bibo`, `cube3d.bibo`, `wav_tone.bibo`, `video_thumbnail.bibo`.

### 5.6 Numeric and ML (v2.7.0)

- `numeric`: `backend()`, `array(data, dtype)`, `shape`, `reshape`, `matmul`, `sum`, `mean`, `softmax`, `gradient_step`, `to_list`.
- Backends: NumPy, optional PyTorch for tensors and autograd, pure-Python fallback for tiny teaching examples. Every backend check uses `py.available` and a clear error listing the install command.
- Examples: `linear_regression.bibo`, `mnist_mlp.bibo` (NumPy), `torch_train_step.bibo` (optional PyTorch).

### 5.7 Packaging, templates and tooling (v2.8.0 and v2.9.0)

- `bibo new <kind> <folder>` with templates: `cli`, `web`, `api`, `gui`, `game2d`, `game3d`, `mobile`, `ml`.
- `bibo doctor` checks Python version, optional packages, Tk, FFmpeg, compilers, Android tools and reports what each capability needs. No secrets, no installs without consent.
- `bibo serve` production flags; `bibo build` wrappers for PyInstaller, Kivy/Buildozer and Briefcase when installed.
- v2.9.0: debugger/profiler design and first implementation (`bibo debug` breakpoints via the VM, `bibo profile` call counts and timings), expanded fuzzing, benchmark suite, final capability matrix and documentation audit.

## 6. Release plan

### v2.3.0: Python interoperability and optional ecosystem (in progress)

Status (28 December 2026): implemented on `main` and pushed (`c413f92`, test fix `489c8c2`); the release tag, CHANGELOG entry, blog post and release assets are not cut yet.

Deliverables: `py` module, both-engine tests, bilingual docs, runnable examples for Tkinter GUI, ctypes, WAV audio, NumPy math and pygame headless smoke, LSP module docs, README counts updated.
Exit criteria: all existing tests pass; new tests pass on both engines; examples run on this machine; optional tests skip cleanly when a package is missing; no new mandatory dependency.

### v2.4.0: Process, network and production web

Status (28 December 2026): implemented on `main` (`bibo/processmodule.py`, `bibo/netmodule.py`, `bibo/webserver.py`, `tools/bench_web.py`, tests in `tests/test_v24.py`, docs in `docs/process-net.md` and `docs/web.md`): TLS, parallel request threads, multi-process workers with crash restart and graceful signal forwarding, HTTP/1.1 keep-alive, request timeouts, proxy headers, structured access logs, graceful shutdown on SIGINT/SIGTERM/SIGBREAK, the `web.wsgi` callable handle and the HTTP load benchmark. Release tag and assets are not cut yet.

Deliverables: `process`, `net`, `web` production options, TLS, keep-alive, worker supervision, WSGI adapter, load test and benchmarks, docs.
Exit criteria: concurrency, TLS, graceful shutdown, 1,000-request load test and WSGI server test pass; learning server behavior unchanged.

### v2.5.0: Native systems and FFI

Status (28 December 2026): `native` is implemented on `main` (`bibo/nativemodule.py`, `bibo/lib/native.bibo`, tests in `tests/test_v25.py`, docs in `docs/native-ffi.md`): library loading, function declarations with return and argument types, structs, pointers, arrays, buffers, callbacks, raw value read/write and errno on both engines. C stub template and a driver control-tool example remain.

Deliverables: `native` module, C stub template, driver control-tool example, docs.
Exit criteria: call libc and kernel32 functions, use structures and callbacks, load a shared library, run a user-space device query example; tests pass on Windows and Linux.

### v2.6.0: GUI, graphics, audio and video

Status (28 December 2026): `gui` (Tkinter widgets, layouts, dialogs, timers), `media` (WAV read/write/tone, FFmpeg wrappers, probe parser) and `game` (`vec2`, `vec3`, matrices, fixed-timestep accumulator and loop) are implemented on `main` with trigonometric additions to `math`, tests in `tests/test_v26.py`, examples under `examples/gui`, `examples/media`, `examples/game`, and docs in `docs/gui-media-game.md`. Rendering remains through pygame/ModernGL/Panda3D loaded with `py`; dedicated game templates arrive with v2.8.0.

Deliverables: `gui`, `media`, `game` modules, examples and templates, headless test modes, docs.
Exit criteria: Tkinter sample runs under xvfb in CI; pygame Pong headless smoke passes; WAV tone verified; FFmpeg wrapper tested when FFmpeg exists and skips with a hint otherwise.

### v2.7.0: Numeric and machine learning

Status (28 December 2026): `numeric` is implemented on `main` (`bibo/numericmodule.py`, `bibo/lib/numeric.bibo`, tests in `tests/test_v27.py`, docs in `docs/numeric-ml.md`): pure-Python 1D/2D fallback, NumPy backend and PyTorch backend paths; array, zeros, ones, shape, dtype, tolist, item, matmul, dot, add, subtract, multiply, scale, transpose, sum, mean, softmax and gradient_step; examples under `examples/numeric`. PyTorch is optional and tested only when installed; NumPy tests skip when NumPy is absent.

Deliverables: `numeric` module, NumPy and optional PyTorch backends, examples, benchmark notes.
Exit criteria: matrix multiply, linear regression and softmax verified against NumPy; PyTorch test skips when absent; pure-Python fallback passes.

### v2.8.0: Mobile and packaging

Status (28 December 2026): `bibo new`, `bibo doctor` and `bibo build desktop|mobile` are implemented on `main` (`bibo/devtools.py`, CLI wiring in `bibo/__main__.py`, tests in `tests/test_v28.py`, docs in `docs/project-tools.md`): eight templates (`cli`, `web`, `api`, `gui`, `game2d`, `game3d`, `mobile`, `ml`), environment report with `--json` and `--strict`, PyInstaller one-file desktop wrapper bundling project `.bibo` modules and `bibo/lib`, Buildozer and Briefcase mobile wrappers with `--dry-run` and `--release`. Fake PyInstaller/Buildozer/Briefcase tools verify the invoked commands and exit code handling; a real PyInstaller 6.20 build of the `cli` template produced a working `DesktopDemo.exe` on Windows with arguments. Buildozer/Briefcase and Kivy are not installed in this environment, so real APK/IPA builds remain external.

Deliverables: `bibo new` templates, `bibo doctor`, mobile and desktop packaging wrappers, documentation.
Exit criteria: every template is created, runs and passes its smoke test; doctor reports missing tools accurately; Kivy/Buildozer wrapper tests mock external commands and skip when tools are absent.

### v2.9.0: Debugger, profiler and hardening

Status (28 December 2026): `bibo debug` and `bibo profile` are implemented on `main` (`bibo/debugger.py`, VM hooks in `bibo/vm.py`, CLI wiring in `bibo/__main__.py`, tests in `tests/test_v29.py`, docs in `docs/debug-profile.md`). The debugger runs on the reference VM with line breakpoints in the main file, `step`, `next`, `continue`, `print`, `locals`, `globals`, `bt`, `list`, `clear`, `breakpoints`, `help` and `quit`; breakpoints and stepping also work in imported modules. The profiler reports calls, total time, self time and average time per Bibo function, with `--sort`, `--limit`, `--json` and table output. The fuzz corpus grew from 20 to 38 seeds covering bitwise operators, slices, sets, closures, unpacking, chained comparisons, augmented assignment, f-strings, `finally` flows, error traces, higher-order functions, `math` and `numeric`; `tools/fuzz.py --iterations 40 --seed 7` passed 78 cases and CI runs 120 generated/mutated cases per push. Audit notes: VM hooks are `None` by default and add one `None` check per instruction without timing work on normal runs; debugger/profiler use only the standard library, never print or store credentials, and `quit`/exit codes are covered by tests; `process` keeps `shell=false` by default, `native` documents its unsandboxed trust model, and the web server keeps safe defaults from v2.0/v2.4. The C shim template and driver control tool (both with a user-space mock and tests that compile them when a compiler exists) complete the v2.5.0 systems workflow.

Deliverables: `bibo debug`, `bibo profile`, extended fuzz corpus, performance and security audits, final capability matrix.
Exit criteria: breakpoints and stepping work on the VM; profiler reports per-function time and calls; all tests green on Windows, Linux and macOS; docs contain no "cannot" claim that lacks an example or a documented external prerequisite.

## 7. Testing and CI strategy

- Run every new language-visible test on both engines and compare results.
- Mark optional-backend tests with runtime availability checks (`py.available`) and skip with a clear reason; CI installs one optional set on Linux (Tk, pygame, NumPy) and keeps Windows/macOS matrix stdlib-only.
- Use virtual displays (xvfb) for Tk and SDL dummy drivers for pygame.
- Run FFmpeg wrapper tests only when `ffmpeg` is on PATH; wrapper logic is unit-tested with a fake executable.
- Keep performance gates for the web server and no regressions for existing benchmarks.
- `tools/release_check.py`, `tools/quality_check.py` and website tests must pass with every release; documented test counts, line counts and file counts are updated in the same commit as code.

## 8. Security and risk register

| Risk | Mitigation |
|---|---|
| Python bridge and FFI grant full process permissions | Explicit imports, documentation, no sandbox promise, code review, handle validation, release method |
| Native library crashes the interpreter | Keep ctypes wrappers thin, document crashes as process-level failures, encourage tests in subprocesses |
| Production web misconfiguration (no TLS, exposed proxy headers) | Safe defaults (`127.0.0.1`, plain HTTP, forwarded headers only with `behind_proxy`), TLS tests with self-signed certs, clear startup log |
| Worker model shares state incorrectly | Shared-nothing docs, SQLite and signed session files, startup warning for in-memory globals, tests with multiple workers |
| Optional dependency drift | `available` checks, version pins in docs, install hints, tests with and without packages |
| Mobile/desktop packaging needs large external SDKs | Templates and doctor checks, mocked command tests, documented prerequisites, no automatic downloads |
| Kernel drivers are unsafe and OS-specific | C driver skeleton and Bibo control tool example in `examples/native/driver`, no pure-Bibo kernel mode claim, signing and installation stay outside the repository |
| Bridge callbacks run on foreign threads | Documented; tests pass callbacks on the same thread; a thread-safe engine pool remains future work and is not part of the v2.9.0 slice |

## 9. Capability matrix after v2.9.0

| Capability | Result | External prerequisites |
|---|---|---|
| Desktop GUI | Possible through `py` and `gui` helpers | Tk (bundled with most Python installs) or PySide6/PyQt6 |
| Mobile apps | Possible through Kivy/BeeWare templates | Buildozer + Android SDK/NDK or Briefcase + Xcode; store accounts |
| 2D/3D games | Possible through pygame/ModernGL/Panda3D and Tk Canvas fallback | pygame or ModernGL/Panda3D for 3D; OpenGL driver |
| Audio/video | Possible through `wave`, `process` + FFmpeg, PyAV/OpenCV | FFmpeg binary, optional sounddevice/OpenCV |
| Heavy ML | Possible through handles to NumPy/PyTorch/JAX | NumPy, PyTorch or another backend; GPU runtime if wanted |
| Systems programming | User-space native code fully possible through `native`; kernel drivers via C driver + Bibo control tool | C compiler and OS SDK for compiled shims or drivers |
| High-traffic web | Built-in production server with TLS, workers, keep-alive, graceful shutdown; external WSGI servers supported | Certificates; Gunicorn/Waitress for external process management |
| Debugging, profiling, testing | Built-in VM debugger (`bibo debug`), function profiler (`bibo profile`), differential fuzzer with 38-seed corpus, project templates, `bibo doctor`, `bibo build` | Developer-only; debugger and profiler run on the reference VM |
| Zero mandatory dependencies | Preserved | None for the core |

## 10. Immediate v2.3.0 implementation plan

1. Add `bibo/pymodule.py` with the handle registry, conversions, callbacks and error mapping.
2. Register the private builtins in `bibo/runtime.py` and add `bibo/lib/py.bibo` as the public module.
3. Add `py` to the LSP module documentation.
4. Add `tests/test_v23.py` covering both engines: imports, attributes, calls with positional and keyword arguments, items, callbacks, conversions, stale handles, missing modules, optional stdlib demos (tkinter when available, wave tone, ctypes), and optional NumPy validation when installed.
5. Add `docs/python-interop.md` and `docs/tr/python-koprusu.md` with GUI, game, audio, ML, native and production web recipes.
6. Add runnable examples under `examples/interop/` and verify them on this machine.
7. Update README counts and `tools/release_check.py` expectations so existing release checks stay green; run the full test suite, quality check and release check.
