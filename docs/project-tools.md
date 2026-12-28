# Project tools: `bibo new`, `bibo doctor`, `bibo build`

These commands turn a Bibo source folder into a runnable project and package it
for desktop or mobile. They are part of the core command line and need only the
Python standard library; packaging uses optional tools (PyInstaller, Buildozer
or Briefcase) when they are installed.

## Create a project: `bibo new`

```bash
bibo new --list
bibo new cli my-tool
bibo new web my-site
```

`bibo new <kind> <folder>` creates the folder (it must be missing or empty) and
writes the template files. Existing non-empty folders are rejected, a path that
is a file is rejected, and an unknown kind lists the available kinds.

| Kind | Files | What it shows |
|---|---|---|
| `cli` | `main.bibo`, `lib.bibo`, `tests/test_lib.bibo`, `README.md` | Command-line program with `args`, a reusable function and a Bibo test. |
| `web` | `main.bibo`, `app.bibo`, `tests/test_app.bibo`, `README.md` | Website with an HTML route and a JSON health route, started with `web.serve`. |
| `api` | `main.bibo`, `app.bibo`, `tests/test_app.bibo`, `README.md` | JSON API with health, query parameter and POST echo endpoints. |
| `gui` | `main.bibo`, `README.md` | Tkinter window with a label and a button through the `gui` module. |
| `game2d` | `main.bibo`, `lib.bibo`, `tests/test_lib.bibo`, `README.md` | pygame demo with `game.vec2`, the fixed-timestep loop and a tested bounce function. `--headless` runs 60 frames without a window. |
| `game3d` | `main.bibo`, `lib.bibo`, `tests/test_lib.bibo`, `README.md` | Wireframe cube projected with `game.mat4_*` helpers; draws with pygame, `--headless` runs 60 frames. |
| `mobile` | `main.bibo`, `main.py`, `buildozer.spec`, `README.md` | Kivy app launched by a Python entry point (`main.py`), ready for `bibo build mobile`. |
| `ml` | `main.bibo`, `lib.bibo`, `tests/test_ml.bibo`, `README.md` | Softmax probabilities and numeric arrays with the `numeric` module. |

Every template is runnable right away; when an optional package is missing
(pygame, Kivy) the program prints the install command and exits with code 0:

```bash
cd my-tool
bibo run main.bibo Ada
bibo test
```

`bibo new` prints the created files and the next command. Templates without
`main.bibo` (`mobile`) are started with `python main.py` or packaged with
`bibo build mobile`.

## Check the environment: `bibo doctor`

`bibo doctor` reports the Python version, optional Python packages and external
tools that Bibo projects commonly use, with an install hint for everything
missing:

```bash
bibo doctor
bibo doctor --json
bibo doctor --strict
```

- It checks `bibo` import-time site-packages even with the `python -S`
  launcher, so packages installed in the same Python are visible.
- Packages include `tkinter`, `numpy`, `torch`, `PIL`, `pygame`, `kivy`, `toga`,
  `waitress`, `gunicorn`, `uvicorn`, `moderngl`, `panda3d`, `sounddevice`,
  `cv2` and `PyInstaller`. Versions come from `importlib.metadata` when a
  distribution name is known.
- Tools include `git`, `ffmpeg`, `ffprobe`, `openssl`, `code`, `node`, `npm`,
  `java`, `adb`, `buildozer`, `briefcase` and `dotnet`, looked up on `PATH`.
- `--json` prints a stable report with `packages`, `tools`, `python` and a
  `summary` of available and missing counts. `--strict` exits with code 1 when
  anything optional is missing; without it the exit code is 0 even on a
  minimal machine.
- The command never installs anything; it only reports.

## Desktop packages: `bibo build desktop`

```bash
bibo build desktop . --name MyApp             # one-file executable in dist/
bibo build desktop . --name MyApp --windowed  # no console window on Windows/macOS
bibo build desktop my-project --dry-run       # print the plan and command only
```

`bibo build desktop` wraps a project with PyInstaller:

1. It requires `main.bibo` in the project folder (default `.`).
2. It writes `build/bibo_desktop_launcher.py`, a small Python launcher that
   reads `main.bibo` from the bundle, runs it with `bibo.run` and passes
   `sys.argv[1:]` as the program's `args`.
3. It bundles every `.bibo` file in the project (skipping `build`, `dist`,
   `tests`, `bin` and virtual environments) and the `bibo` package including
   `bibo/lib/*.bibo`.
4. It runs `python -m PyInstaller --onefile ...` and writes the executable to
   `dist/<Name>.exe` on Windows or `dist/<Name>` on Linux and macOS.

`--dry-run` writes the launcher and prints the exact command and whether
PyInstaller is available, without building. Without PyInstaller the command
prints `PyInstaller is not installed. Install it with: python -m pip install
pyinstaller` and exits with code 2. Install PyInstaller in the same Python that
runs Bibo. For a Tkinter project the executable needs the same Tcl/Tk
installation as the interpreter that built it.

Verified on Windows with PyInstaller 6.20: a `cli` template packaged as
`DesktopDemo.exe` prints `Hello, Ada!` when called with an argument and
`Hello, world!` without arguments.

## Mobile packages: `bibo build mobile`

```bash
bibo build mobile . --dry-run                  # show the Buildozer plan
bibo build mobile .                           # debug APK with Buildozer
bibo build mobile . --release                 # release APK with Buildozer
bibo build mobile . --tool briefcase          # Buildozer or Briefcase
bibo build mobile . --tool briefcase --release
```

**Buildozer (Android, default).** The project needs `buildozer.spec` (created
by the `mobile` template). The wrapper runs `buildozer -y android debug` or
`buildozer -y android release` in the project folder; the APK is written under
`bin/`. Buildozer itself needs Java, the Android SDK and NDK and usually Linux
or WSL; `bibo build mobile` checks that `buildozer` is on `PATH` and otherwise
exits with code 2 and the install hint.

**Briefcase (BeeWare, desktop and mobile).** The project needs
`pyproject.toml`. The wrapper runs `briefcase create`, `briefcase build` and,
with `--release`, `briefcase package` in that order. Briefcase also packages
the same app for desktop platforms.

The packaged app needs the Bibo runtime inside its Python environment. The
generated `main.py` imports `bibo` and runs `main.bibo`; build the wheel with
`python tools/build_package.py` in a Bibo checkout and add it to the app's
requirements, or install `bibo-lang` from PyPI once published. The `mobile`
template README describes both steps. Signing keys, store accounts and the
Android/iOS toolchains are external to Bibo; the wrapper prepares and runs the
build commands but never stores credentials.

## Limits

- `bibo build desktop` produces a one-file PyInstaller bundle, not an MSI or
  a signed installer. For the Bibo language itself the Windows installer is
  built separately with `python tools/build_installer.py`.
- iOS builds need macOS and Xcode; `bibo build mobile --tool briefcase` runs
  whatever Briefcase supports on the host platform.
- Buildozer and Briefcase are not installed in Bibo's CI runners, so the CI
  tests check template files, dry-run plans, error paths and a real PyInstaller
  desktop build only where PyInstaller is available. Local runs with the tools
  installed perform the full build.
- Templates are starting points: they show the recommended module use and
  keep the interesting logic in separate, tested functions where practical.
