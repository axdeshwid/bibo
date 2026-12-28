# Driver control tool example

A kernel-mode driver is written in C or Rust, built against kernel headers,
signed and loaded with privileged rights. Bibo does not run in kernel mode and
does not compile kernel drivers. The supported workflow is a real driver plus a
Bibo user-space control tool that talks to it through ioctl (Linux) or
DeviceIoControl (Windows) with the `native` module.

This folder contains both sides of that workflow and a user-space mock so the
tool can run and be tested without loading a kernel module.

| File | Role |
|---|---|
| `protocol.h` | Shared ioctl codes, register count and the `bibo_reg_request` structure. |
| `bibo_demo_driver.c` | Linux misc device kernel module skeleton implementing the protocol. |
| `Makefile` | Kernel module build helper (`obj-m += bibo_demo_driver.o`). |
| `mock_device.c` | User-space shared library implementing the same protocol for tests and development. |
| `device_control.bibo` | Bibo control tool: `version`, `read <reg>`, `write <reg> <value>`, `reset`, `demo`. |

## Protocol

The device exposes 8 unsigned 32-bit registers (0 to 7). Register 7 is a
read-only serial number (`0xB1B0` = 45488). Writing any other register stores
the value; reading it returns the stored value. `reset` zeroes registers 0 to 6
and restores the serial register.

| Request | Code | Input | Output |
|---|---|---|---|
| `GET_VERSION` | `0x800` | none | 32-byte NUL-terminated text buffer |
| `READ_REG` | `0x801` | `bibo_reg_request` with `reg` | same struct with `value`, `status`, `count` |
| `WRITE_REG` | `0x802` | `bibo_reg_request` with `reg`, `value` | status written back when an output buffer is supplied |
| `RESET` | `0x803` | none | none |

Status values: `0` ok, `1` invalid register, `2` read-only register.

## Try it with the mock library

Build the mock with any C compiler (no kernel headers needed):

```bash
cc -shared -fPIC -O2 -o libbibo_mock_device.so mock_device.c       # Linux
cc -shared -fPIC -O2 -o libbibo_mock_device.dylib mock_device.c    # macOS
cl /LD /O2 /Fe:bibo_mock_device.dll mock_device.c                  # Windows MSVC prompt
```

Then run the control tool from the repository root:

```bash
bibo run examples/native/driver/device_control.bibo --mock ./libbibo_mock_device.so demo
bibo run examples/native/driver/device_control.bibo --mock ./libbibo_mock_device.so read 7
bibo run examples/native/driver/device_control.bibo --mock ./libbibo_mock_device.so write 5 77
```

`demo` prints:

```text
version: bibo-demo 1.0
reset: ok
write reg 0 = 255
read reg 0: 255
read reg 3: 1234
serial reg 7: 45488
read-only: driver reported that register 7 is read-only.
read reg 0 after reset: 0
```

## Linux kernel module

The module `bibo_demo_driver.c` creates `/dev/bibo_demo0` as a misc device and
copies the request structure with `copy_from_user` / `copy_to_user`. Build it
against the running kernel with matching headers:

```bash
make -C /lib/modules/$(uname -r)/build M=$(pwd) modules
sudo insmod bibo_demo_driver.ko
sudo chown "$USER" /dev/bibo_demo0
bibo run examples/native/driver/device_control.bibo --device /dev/bibo_demo0 demo
sudo rmmod bibo_demo_driver
```

The register functions contain comments where real hardware access goes. On
systems with Secure Boot, the module must be signed or enrolled through MOK
before it can be loaded. Loading an unsigned test module is a development step
on a machine you control.

## Windows driver outline

On Windows the same protocol is served by a kernel driver (KMDF or WDM) that
creates a device such as `\Device\BiboDemo0` and a symbolic link
`\DosDevices\BiboDemo0`. The user-mode path is `\\.\BiboDemo0`. The control
tool opens it with `CreateFileA` and sends the same codes with
`DeviceIoControl`:

- `GET_VERSION`: input none, output 32-byte buffer.
- `READ_REG` / `WRITE_REG`: input and output `bibo_reg_request` (16 bytes,
  `METHOD_BUFFERED`).
- `RESET`: no buffers.

A real driver should define its ioctl codes with `CTL_CODE(FILE_DEVICE_UNKNOWN,
...)` and use the exact same numbers in the Bibo tool and `protocol.h`. The
tool's `open_windows` function already declares `CreateFileA`,
`DeviceIoControl` and `CloseHandle` with `native`; it reports a clear error
when the device is missing. Driver installation, signing and test signing mode
are Windows administration steps outside Bibo.

## Errors and safety

- The tool prints clear errors for an unknown command, a register outside 0 to
  7, a non-integer argument, a read-only register and a missing device or mock
  library.
- Arguments are parsed before the device is opened, so usage errors do not need
  driver access.
- `native` calls run with the permissions of the process. Only load drivers
  and libraries you trust; a wrong structure layout across the C and Bibo sides
  is undefined behaviour.
- On platforms other than Linux and Windows, real device access is not
  implemented in this example; use `--mock` there.

`tests/test_v25.py` compiles the shim and mock libraries with the first
available C compiler (`cc`, `gcc` or `clang`, or MSVC `cl` located through
`vswhere`), runs the demos on both engines and checks the argument validation
errors; it skips the compiled parts when no compiler is installed.
