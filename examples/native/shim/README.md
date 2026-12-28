# C shim template

A C shim is a small shared library compiled with the headers of the library or
SDK you need. It exposes plain C ABI functions (integers, doubles, C strings,
pointers and simple structs) that Bibo loads through the `native` module. Use a
shim when the real API uses macros, unions, bitfields, C++ classes, callbacks
with complex context or a build system that is easier to satisfy in C than in
`ctypes`.

## Files

| File | Purpose |
|---|---|
| `bibo_shim.h` | Public header with the exported functions and the `bibo_shim_point` struct. |
| `bibo_shim.c` | Implementation: `bibo_shim_add`, `bibo_shim_point_value`, `bibo_shim_version`, `bibo_shim_sum`, `bibo_shim_clamp`. |
| `shim_demo.bibo` | Bibo program that loads the compiled library, declares the functions, creates the struct and calls everything. |

## Build

Run these commands in this folder:

```bash
# Linux
cc -shared -fPIC -O2 -o libbibo_shim.so bibo_shim.c

# macOS
cc -shared -fPIC -O2 -o libbibo_shim.dylib bibo_shim.c

# Windows with the MSVC x64 Native Tools command prompt
cl /LD /O2 /Fe:bibo_shim.dll bibo_shim.c

# Windows with MinGW
gcc -shared -O2 -o bibo_shim.dll bibo_shim.c
```

## Run

```bash
bibo run shim_demo.bibo ./libbibo_shim.so         # Linux
bibo run shim_demo.bibo ./libbibo_shim.dylib      # macOS
bibo run shim_demo.bibo .\bibo_shim.dll           # Windows
```

Expected output:

```text
version: bibo-shim 1.0
add(2, 3): 5
clamp(15, 0, 10): 10
point value: 5.5
sum([10, 20, 30, 40]): 100
```

## Rules for a good shim

- Keep one C ABI boundary: `extern "C"` in C++, plain integers and doubles,
  C strings and pointers to memory allocated by the caller.
- Export symbols explicitly on Windows (`__declspec(dllexport)` or a `.def`
  file); Linux and macOS export non-static functions by default.
- Match every `native.function` declaration exactly: return type, argument
  count and argument types. A mismatch can crash the process.
- Let the caller own buffers. The Bibo side allocates `native.buffer(...)`
  and passes its handle to a `"pointer"` argument; `native.bytes(buffer)` reads
  the result back.
- For structs, declare the same field order and types in C and with
  `native.struct`; pass the struct handle to a `native.pointer(Struct)`
  argument.

The `tests/test_v25.py` suite compiles this shim and the driver mock library
with the first available C compiler (`cc`, `gcc` or `clang`, or MSVC `cl`
located through `vswhere`) and runs both demos on both engines; it skips those
checks when no compiler is installed.
