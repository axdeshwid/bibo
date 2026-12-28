# Native C libraries (`native`)

The `native` module calls C libraries directly through the Python standard
library `ctypes`. It is the first-class systems layer added for v2.5.0: load a
shared library or DLL, declare a function with its return type and argument
types, create C structures and arrays, pass buffers, register callbacks and
read or write raw memory. It works on both engines and adds no dependency.

Native calls run with the full permissions of the process. They are meant for
trusted programs. A wrong type, argument count or address can crash the
interpreter, so declarations must match the C library exactly. Bibo has no
sandbox.

## API

| Function | Meaning |
|---|---|
| `native.load(path = null)` | Open a library by name or path; `null` opens the current process where the platform supports it. |
| `native.function(library, symbol, restype = "int", argtypes = [])` | Declare a C function. `restype` is a type name, a type handle or `"void"`; `argtypes` is a list of types. |
| `native.call(function_handle, args = [])` | Call a declared function with a list of arguments and return the converted result. |
| `native.struct(fields)` | Define a C structure type from an ordered map of field names to types. |
| `native.pointer(type_spec)` | Pointer type to another type, or `"void"` for an untyped pointer. |
| `native.array(type_spec, count)` | Fixed-size C array type. |
| `native.new(type_handle)` | Allocate a zeroed struct or array instance. |
| `native.get(struct_handle, field)` | Read a field. |
| `native.set(struct_handle, field, value)` | Write a field. Array fields accept a list. |
| `native.item(array_handle, index)` | Read an array or buffer element. |
| `native.set_item(array_handle, index, value)` | Write an array or buffer element. |
| `native.address(handle)` | Memory address of a buffer, struct, array, callback, function or library handle. |
| `native.buffer(size_or_data)` | Allocate a byte buffer: a positive size for zeroed bytes, or text / a byte list for contents. |
| `native.bytes(buffer_handle, length = null)` | Read raw bytes as a list of values 0-255. |
| `native.write(buffer_handle, offset, data)` | Write text or bytes into a buffer, array or struct at a byte offset. |
| `native.read_value(type_spec, address)` | Read a numeric, boolean, char or pointer value from a raw address. |
| `native.write_value(type_spec, address, value)` | Write a numeric, boolean, char or pointer value to a raw address. |
| `native.callback(restype, argtypes, function_value)` | Wrap a Bibo function as a C function pointer. |
| `native.errno()` / `native.set_errno(value)` | Read or set the C `errno` value captured by libraries loaded with `native.load`. |
| `native.release(handle)` | Drop a handle. Never release a callback while C code still holds its pointer. |

## Type names

| C type | Bibo type name |
|---|---|
| `void` | `"void"` (return types only) |
| signed / unsigned int | `"int"`, `"uint"`, `"int32"`, `"uint32"` |
| short / long / long long | `"short"`, `"ushort"`, `"long"`, `"ulong"`, `"longlong"`, `"ulonglong"`, `"int16"`, `"uint16"`, `"int64"`, `"uint64"` |
| 8-bit values | `"int8"`, `"uint8"`, `"byte"`, `"uchar"`, `"char"`, `"schar"` |
| floating point | `"float"`, `"double"` |
| boolean | `"bool"` |
| sizes | `"size_t"`, `"ssize_t"` |
| C string and pointers | `"string"`, `"cstring"`, `"pointer"`, `"voidp"` |
| structures, pointers, arrays | handles from `native.struct`, `native.pointer`, `native.array` |

`"string"` arguments accept text (encoded as UTF-8) or `null`; string return
values become text or `null`. `"pointer"` arguments accept an address, a
buffer/struct/array/callback handle or `null`; pointer results are addresses
(0 for NULL). Integer arguments require whole numbers, floating point
arguments accept numbers, and `"bool"` requires `true` or `false`.

## Calling C functions

```bibo
import native

lib = native.load("msvcrt")                              # "libc.so.6" on Linux or macOS
strlen = native.function(lib, "strlen", "size_t", ["string"])
print(native.call(strlen, ["Bibo"]))                     # 4

memset = native.function(lib, "memset", "pointer", ["pointer", "int", "size_t"])
buffer = native.buffer(5)
native.call(memset, [buffer, 65, 5])
print(native.bytes(buffer))                              # [65, 65, 65, 65, 65]
```

Use `native.pointer("void")` or `"pointer"` for untyped pointers. A function
that returns a pointer returns its address as a number; pass that number back
to another `"pointer"` argument or use `native.read_value` /
`native.write_value` to inspect memory.

## Structures, arrays and buffers

```bibo
import native

Vector = native.struct({"x": "double", "y": "double", "label": "string"})
point = native.new(Vector)
native.set(point, "x", 3.5)
native.set(point, "y", -2.0)
native.set(point, "label", "origin")
print(native.get(point, "x"), native.get(point, "label"))
print(native.address(point) > 0)

Ints = native.array("int", 4)
items = native.new(Ints)
native.set_item(items, 0, 7)
print(native.item(items, 0), native.address(items) > 0)

raw = native.buffer(8)
native.write(raw, 2, [1, 2, 3])
print(native.bytes(raw))
native.write_value("int", native.address(raw), 16909060)
print(native.read_value("int", native.address(raw)))
```

`native.get` on a structure-valued field returns a handle to the struct copy,
and on an array-valued field returns an array handle that shares the field
memory. Use a `native.pointer(MyStruct)` argument type and pass the struct
handle directly; ctypes passes a pointer to the structure.

## Callbacks

```bibo
import native

fn compare(left, right) {
    a = native.read_value("int", left)
    b = native.read_value("int", right)
    if a < b { return 0 - 1 }
    if a > b { return 1 }
    return 0
}

lib = native.load("msvcrt")
array = native.buffer(16)
base = native.address(array)
values = [40, 10, 30, 20]
i = 0
for value in values {
    native.write_value("int", base + i * 4, value)
    i = i + 1
}
comparator = native.callback("int", ["pointer", "pointer"], compare)
qsort = native.function(lib, "qsort", "void", ["pointer", "size_t", "size_t", "pointer"])
native.call(qsort, [array, 4, 4, comparator])
```

Keep the callback handle alive (do not call `native.release`) while C code
stores its pointer. Callback arguments and return values use the same type
conversion as declared functions; callbacks accept positional arguments only.

## Systems and driver workflow

- **User-space tools and native libraries:** load the DLL, shared object or
  framework directly, declare structures for its headers and call its
  functions. This covers Win32 and POSIX APIs, hardware SDKs, serial/USB
  libraries and user-mode driver interfaces (for example `DeviceIoControl` on
  Windows or `ioctl` on Linux through the system C library).
- **Compiled shims:** when a library needs a wrapper compiled with its headers,
  write a small C shim that exposes plain C ABI functions and load that shim
  with `native`. `examples/native/shim/` contains a ready-to-copy template
  (`bibo_shim.h`, `bibo_shim.c`), build commands for Linux, macOS and Windows,
  and `shim_demo.bibo`, which declares and calls every function through
  `native`. `tests/test_v25.py` compiles the shim and runs the demo on both
  engines when a C compiler is available.
- **Kernel-mode drivers:** a kernel driver needs C or Rust, kernel headers,
  signing and privileged installation. Bibo does not run in kernel mode. The
  supported path is a C kernel driver plus a Bibo user-space control tool that
  talks to the driver through `native`. `examples/native/driver/` contains the
  complete workflow: `protocol.h` with the ioctl codes and request structure,
  a Linux misc device kernel module skeleton (`bibo_demo_driver.c` with
  `Makefile`), a Windows driver outline in `README.md`, a user-space mock
  library (`mock_device.c`) and the Bibo control tool `device_control.bibo`.
  The tool uses `ioctl` on Linux, `DeviceIoControl` on Windows and `--mock` for
  development without a driver; its `demo`, `read`, `write`, `reset` and
  `version` commands are covered on both engines. Pure Bibo cannot produce a
  signed kernel driver.

## Errors and limits

- `native.load` reports a missing library with the name or path in the message.
- `native.function` reports missing symbols; wrong argument counts, unknown
  type names and invalid handles raise runtime errors naming the operation.
- Raw memory access (`read_value`, `write_value`, `address`, `write`) trusts
  the addresses and offsets you provide. Wrong addresses can crash the process.
- Library lifetimes are managed by the process; handles stay alive until
  `native.release` or process exit.
- Calling conventions other than the platform default `cdecl` (for example
  `stdcall` on 32-bit Windows) are not selectable yet; on 64-bit platforms the
  calling convention is unified.
- This module wraps `ctypes`; struct unions, bitfields and variadic functions
  are not exposed yet. Use a small C shim when those are required.
- There is no sandbox. Only load libraries and call addresses you trust.
