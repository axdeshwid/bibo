# GitHub release: v2.9.0

Create it at: repository -> Releases -> "Draft a new release".
Choose the new tag `v2.9.0`, paste the title and the notes below, and upload
`dist/BiboSetup.exe`, `dist/bibo-0.8.0.vsix`,
`dist/bibo_lang-2.9.0-py3-none-any.whl` and `dist/bibo_lang-2.9.0.tar.gz` as
release assets. The installer and VSIX come from
`python tools/build_installer.py`; the wheel and sdist come from
`python tools/build_package.py`. Run
`python tools/release_check.py --tests --installer` first.

**Title:** Bibo v2.9.0 - Python bridge, native FFI, games, ML, packaging and a VM debugger

---

## Bibo 2.9.0

Bibo is a programming language with its own syntax, compiler, virtual machine and standard library. The runtime uses Python’s standard library. v2.9.0 is a backward-compatible minor release that
rolls up the platform milestones v2.3.0 to v2.9.0. It turns the areas Bibo was
previously not suitable for into documented, tested workflows: desktop GUI,
mobile packaging, 2D/3D games, audio/video, small machine learning, C libraries
and driver control tools, production web serving, and built-in debugging and
profiling. Existing programs need no changes; every new module and command is
additive or opt-in.

### Highlights

- **Python bridge `py`:** load Python modules and attributes, call functions
  and methods with positional or keyword arguments, convert values, use opaque
  handles and pass Bibo functions as callbacks. Tkinter, pygame, Pillow, NumPy,
  `ctypes` and other installed packages become usable from Bibo, and the
  `python -S` launcher finds site-packages lazily.
- **Processes and networking:** `process` runs external programs such as FFmpeg
  and Buildozer without a shell by default, with captured output, timeouts,
  working directory and environment; `net` adds TCP and UDP sockets, TLS clients
  and servers and address helpers.
- **Production web options:** `web.serve` accepts an options map for TLS
  certificates, parallel request threads, multi-process workers sharing one
  listening socket, HTTP/1.1 keep-alive, request timeouts, trusted proxy
  headers, structured access logs and graceful shutdown. `web.wsgi(app)` exposes
  a Bibo app as a WSGI callable and `tools/bench_web.py` measures throughput.
- **Native C libraries `native`:** declare C functions with return and argument
  types, call them, define structs, pointers and arrays, allocate buffers, read
  and write raw memory, wrap Bibo callbacks as C function pointers and inspect
  `errno`.
- **C shim and driver control tool:** `examples/native/shim/` is a copyable C
  shim template with build commands for Linux, macOS and Windows;
  `examples/native/driver/` contains a shared ioctl protocol, a Linux misc
  device kernel module skeleton, a Windows driver outline, a user-space mock
  library and `device_control.bibo` (ioctl on Linux, DeviceIoControl on
  Windows, `--mock` without a driver). Kernel drivers remain C code; Bibo
  controls them from user space.
- **Desktop, games, audio and video:** `gui` wraps Tkinter windows, widgets,
  packing, events and dialogs; `media` reads and writes WAV files with the
  standard library and probes, converts and extracts media through FFmpeg;
  `game` provides vec2, vec3, mat4, perspective projection and a fixed-timestep
  loop; `math` gains trigonometric functions.
- **Numeric arrays and small ML `numeric`:** `array`, `zeros`, `ones`, `shape`,
  `dtype`, `tolist`, `item`, `matmul`, `dot`, `add`, `subtract`, `multiply`,
  `scale`, `transpose`, `sum`, `mean`, `softmax` and `gradient_step` on `python`
  (1D/2D fallback), `numpy` (default when installed) and optional `torch`
  backends, with examples for matrix math, softmax and gradient-descent linear
  regression.
- **Project tools `bibo new`, `bibo doctor`, `bibo build`:** eight templates
  (`cli`, `web`, `api`, `gui`, `game2d`, `game3d`, `mobile`, `ml`), an
  environment report for optional packages and external tools (`--json`,
  `--strict`), and packaging wrappers for PyInstaller desktops and
  Buildozer/Briefcase mobile projects (`--dry-run`, `--release`).
- **Debugger, profiler and fuzzing:** `bibo debug` runs programs on the
  reference VM with line breakpoints, `run`, `continue`, `step`, `next`,
  `print`, `locals`, `globals`, `bt`, `list`, `clear`, `breakpoints`, `help`
  and `quit`, including imported module functions; `bibo profile` reports
  calls, total time, self time and average time per Bibo function with
  `--sort`, `--limit` and `--json`; the differential fuzz corpus grew from 20
  to 38 seeds.

### Tests and docs

- 797 tests in total (84 new since 2.2.0), 33 Python files and about 19,700
  lines of Python in `bibo/`, with both-engine tests for every new module,
  optional-backend skips when NumPy, pygame, Tkinter, FFmpeg or a C compiler is
  absent, and a real PyInstaller build verified on Windows.
- Bilingual guides: `docs/python-interop.md`, `docs/process-net.md`,
  `docs/native-ffi.md`, `docs/gui-media-game.md`, `docs/numeric-ml.md`,
  `docs/project-tools.md`, `docs/debug-profile.md`, `docs/web.md` and their
  Turkish editions, plus the updated platform roadmap and capability matrix.
- VS Code extension 0.8.0 is unchanged and keeps its 16 Node.js checks, 4
  fake-host activation checks and real Extension Host test.

### External prerequisites

The core language and all new modules need only Python 3.10+ and the standard
library. Optional workflows need the tools documented in the guides:
Tkinter for `gui`; FFmpeg for `media` video/audio; NumPy or PyTorch for faster
`numeric` arrays; pygame/ModernGL/Panda3D for game rendering; Buildozer with
Java, Android SDK and NDK for Android packages; Briefcase with Xcode for iOS
and macOS packaging; a C compiler and OS SDK for C shims and drivers; TLS
certificates for HTTPS in production. Real Android/iOS packages and signed
kernel drivers were not built in CI because those external toolchains and
signing keys are not present there; their commands, dry-run plans, mocked tool
invocation and user-space mock paths are tested.

### Upgrading from 2.2.0

No existing program needs to change. v2.2.0 remains the previous release;
replace the installer or wheel and run `bibo --version` to see `Bibo 2.9.0`.
The VS Code extension stays at 0.8.0.

### Checksums and assets

- `BiboSetup.exe` (1467 KB, Windows installer with the 2.9.0 runtime, examples,
  docs and VS Code extension 0.8.0), SHA-256 `755c37b80dbb352d1a5e59bbe1635cde4a622a639e1fbd3278d58b8889247af0`
- `bibo-0.8.0.vsix` (VS Code extension), SHA-256 `93b281f09b5416af53b9253e0da80b9f041aa628f667bc78b18adf6e8e57d395`
- `bibo_lang-2.9.0-py3-none-any.whl` (pure-Python wheel), SHA-256 `3132643d0579a96bd961152b5d5558fc7f73c09f49581b77d76d8a1d9539532f`
- `bibo_lang-2.9.0.tar.gz` (source distribution), SHA-256 `0a85dcc032a65e30706060588bedf3302e922d939be9d093b47864040324c3e0`

The installer is not code-signed yet unless Authenticode secrets are provided
at build time; Windows SmartScreen may show a warning. The build scripts print
every SHA-256 hash and `python tools/release_check.py --installer` repeats the
check.
