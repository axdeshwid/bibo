# Bibo

[![CI](https://github.com/axdeshwid/bibo/actions/workflows/ci.yml/badge.svg)](https://github.com/axdeshwid/bibo/actions/workflows/ci.yml)

**English** | [Türkçe](README.tr.md)

> New to Bibo and speak Turkish? [`docs/tr/getting-started.md`](docs/tr/getting-started.md) is a step-by-step beginner guide (in Turkish), with a ready-to-edit `first_program.bibo` and a double-clickable `bibo.cmd` launcher.

Bibo is a small programming language written from scratch in Python. I started it to learn how programming languages work, and I am growing it in public one version at a time.

The implementation is about 3,300 lines of Python 3.10+ with no dependencies: a lexer, a parser, a bytecode compiler, a stack virtual machine, a REPL and a module loader. The standard library is about 720 lines of Bibo in four modules (`math`, `text`, `lists`, `random`), and the test suite has 390 tests. The VS Code extension in `vscode/` has its own 11 Node.js checks.

**Current version: v0.5.2** (VS Code extension 0.2.0 with Code Runner support and a download hint when Bibo is missing, on top of the modules, standard library and installer from v0.5.0). Changes for each release are listed in [CHANGELOG.md](CHANGELOG.md).

## About this project

I am building Bibo to learn how languages are made, so the code is kept small enough to read from start to finish. A few choices follow from that goal:

- The implementation is eleven small Python files with plain code and no parser generator.
- The standard library is written in Bibo itself (`bibo/lib/`), so it uses the same compiler and VM as your programs and doubles as reading material.
- Blocks use `{ }` only, so indentation does not matter. A line can continue on the next line after an operator or inside `( )` / `[ ]`.
- Bibo is less strict than Python in small ways: any value can be a condition (`0`, `""`, `[]` and `null` count as false), `+` joins text with numbers, and `*` repeats text and lists.
- Errors show the file, line, column, the source line and the exact character. When the error is inside an imported module, the file shown is that module.
- Every release includes tests, examples and a benchmark, and the numbers in the docs are the ones that were measured.

Bibo is still slower than CPython (about 9 to 19 times on the benchmarks below) and it does not introduce a new programming paradigm. If you need speed or a large ecosystem today, Python, JavaScript or Rust are better tools. Bibo is meant for learning, small scripts and anyone curious about how a compiler and a virtual machine work.

## What is in v0.5.2

- Code Runner support in the VS Code extension: when Code Runner is installed and a `.bibo` file is opened, the extension adds `".bibo": "bibo"` to `code-runner.executorMapByFileExtension` in your user settings (only if you have not set a `.bibo` entry yourself), so Code Runner's **Run Code** button runs Bibo files too. Code Runner's other defaults stay as they are
- A warning with the download link when Bibo is not installed: the Bibo play button and **Bibo: Open Bibo REPL** show where to download `BiboSetup.exe` and offer an **Open download page** button
- VS Code extension `axdeshwid.bibo` 0.2.0 in `vscode/`: syntax highlighting for `.bibo` files and a play button in the editor title that saves and runs the current file in a terminal
- **Bibo: Open Bibo REPL** command in the VS Code Command Palette and a `bibo.executable` setting for choosing a launcher
- `BiboSetup.exe` installs the extension automatically when VS Code is found (stable or Insiders), with a tick box in the setup window and a `/NOVSCODE` option to skip it; the uninstaller removes the extension again
- `bibo-0.2.0.vsix` is attached to the release (built into `dist/` by `python tools/build_vscode_extension.py`) and can be installed by hand with `code --install-extension bibo-0.2.0.vsix` or **Extensions: Install from VSIX...** in VS Code
- Modules: `import math`, `import text as t`, `import lists, random`, `from math import sqrt, pi as circle`, and `module.member` access
- A standard library written in Bibo in `bibo/lib/`: `math`, `text`, `lists` and `random`
- Module rules: a module runs once per program, keeps its own global names, and exports every name that does not start with `_`. The standard library is searched before the program folder
- `error("message")` stops the program with a readable message; errors inside a module show that module's file and line
- Calling the result of a call: `make_adder(5)(3)`
- Windows installer `BiboSetup.exe` (Start Menu shortcut, a `bibo` command on PATH, uninstall from Windows Settings) and `pip install .` for a `bibo` command
- `bibo.cmd` in the project folder now works from any folder and finds Python through `py -3` or `python`
- Variables; comments with `#` or `//`; numbers, strings, booleans (`true`, `false`, `True`, `False`) and null (`null`, `None`)
- Lists: `[1, 2, 3]`, indexing (`items[0]`, `items[-1]`), index assignment (`items[0] = 5`) and `+` for joining lists
- Strings with indexing (`"hello"[0]`), escape sequences and repetition (`"ab" * 3`)
- Operators: `+ - * / %`, comparisons (`== != < <= > >=`), `and`, `or`, `not`
- Truthiness: `if`, `while`, `and`, `or` and `not` accept any value; `0`, `0.0`, `""`, `[]`, `false` and `null` are false
- `+` joins values as text when either side is a string; `*` repeats strings and lists with a whole number on either side
- `if`, `elif`, `else if`, `else` with `{ ... }` blocks; indentation is free and expressions can span lines after an operator or inside brackets
- `while` loops and `for x in list { ... }` loops (lists and strings), both with `break` and `continue`
- Functions: `fn name(a, b) { ... return ... }`, first-class values, recursion up to 1,000 nested calls, closures, local scopes
- A bytecode compiler and a stack virtual machine with fused instructions for common patterns
- Built-in functions: `print`, `input`, `len`, `type`, `str`, `num`, `append`, `pop`, `range`, `error`
- An interactive shell (REPL) that continues lines after a trailing operator or keyword and accepts imports
- Error messages with file, line, column and a `^` pointer

## Quick start

Requires Python 3.10 or newer.

### On Windows: the installer

Download `BiboSetup.exe` from the [latest release](https://github.com/axdeshwid/bibo/releases/latest) and double-click it. The installer:

- checks whether Python 3.10 or newer is available (`py -3` or `python`) and offers a button to open python.org if it is missing;
- extracts Bibo to `%LOCALAPPDATA%\Programs\Bibo`, including the standard library, examples, Turkish guides and this README;
- adds that folder to your user PATH, so `bibo` works in a new terminal window;
- creates a "Bibo" shortcut in the Start Menu and registers an uninstaller in Windows Settings -> Apps;
- installs the Bibo extension into VS Code when VS Code is found (stable or Insiders), so `.bibo` files get syntax highlighting and a play button.

Open a **new** terminal after installing, then run:

```powershell
bibo --version
bibo examples\hello.bibo
bibo
```

The installer also takes `/S` (silent), `/D=<folder>` (install somewhere else), `/NOPATH`, `/NOSTARTMENU`, `/NOREG` and `/NOVSCODE` (skip PATH, shortcut, registry or the VS Code extension). To remove it silently, run `"%LOCALAPPDATA%\Programs\Bibo\uninstall.exe" /UNINSTALL /S`. If a silent install fails, it writes `%TEMP%\BiboSetup-error.log` and exits with code 1.

### In VS Code

When the installer finds VS Code, it adds the Bibo extension. Open VS Code again (or run **Developer: Reload Window** if it was already open), then open any `.bibo` file. You get syntax highlighting and a play button in the editor title; it saves the file and runs it in a terminal, so programs using `input()` work. **Bibo: Open Bibo REPL** from the Command Palette opens the interactive shell.

If Code Runner is also installed, its **Run Code** button works with `.bibo` files too. When a `.bibo` file is opened, the Bibo extension adds `".bibo": "bibo"` to `code-runner.executorMapByFileExtension` in your user settings, unless you have already set a `.bibo` entry in user, workspace or folder settings. Code Runner's other defaults stay as they are. Code Runner runs the command in its Output panel by default, where `input()` does not work; for programs that read input, either set `code-runner.runInTerminal` to `true` or use the Bibo play button, which always opens a terminal.

If Bibo itself is not installed (for example when you installed only the extension), the Bibo play button and **Bibo: Open Bibo REPL** show a warning with the download link and an **Open download page** button.

If the installer did not find VS Code or you skipped the extension, download `bibo-0.2.0.vsix` from the [latest release](https://github.com/axdeshwid/bibo/releases/latest) and install it with:

```bash
code --install-extension bibo-0.2.0.vsix
```

In VS Code you can also use **Extensions: Install from VSIX...** and pick the downloaded file. To remove the extension later, run `code --uninstall-extension axdeshwid.bibo`.

To build the extension from the source folder instead:

```bash
python tools/build_vscode_extension.py
code --install-extension dist/bibo-0.2.0.vsix
```

### From the source folder

```bash
git clone https://github.com/axdeshwid/bibo.git
cd bibo

# Run a program
python -m bibo examples/hello.bibo

# Start the interactive shell
python -m bibo

# The same through the Windows launcher (works from any folder)
bibo.cmd examples\hello.bibo

# Run the test suite
python -m unittest

# Compare speed with CPython
python benchmarks/run_benchmarks.py
```

On Windows, if `python` is not on your PATH, try `py -m bibo ...`. In the source folder `bibo.cmd` runs Bibo for you, so `bibo.cmd examples\hello.bibo` works even before installing anything.

### With pip

```bash
pip install .
bibo --version
bibo examples/hello.bibo
```

This installs the `bibo-lang` package, the standard library files and a `bibo` command from a clone of this repository. Remove it with `pip uninstall bibo-lang`. The package is not published on PyPI.

### Building the installer yourself

```bash
python tools/build_installer.py
```

This needs the C# compiler that comes with .NET Framework 4.x (`csc.exe` on Windows). It writes `dist/BiboSetup.exe` and rebuilds `dist/bibo-0.2.0.vsix` with `tools/build_vscode_extension.py`, then embeds both in the installer. Nothing extra is downloaded.

### Hello, Bibo!

```bibo
# hello.bibo
print("Hello, Bibo!")

name = input("What is your name? ")
print("Hello, " + name + "!")

age = num(input("How old are you? "))

if age >= 18 {
    print("Welcome aboard!")
} else {
    print("Keep learning, you'll get there!")
}
```

Save it as `hello.bibo` and run `bibo hello.bibo` (or `python -m bibo hello.bibo` from the source folder).

### Functions

```bibo
fn factorial(n) {
    if n <= 1 {
        return 1
    }
    return n * factorial(n - 1)
}

print(factorial(5))   # 120
```

## Language guide

### Comments

Bibo has two comment styles. Both ignore everything from the comment marker to the end of the line:

```bibo
# This is a comment.
// This is also a comment.
print("Hello")  # comments can follow code
```

### Values and variables

| Type | Examples | `type(x)` returns |
|---|---|---|
| Number | `42`, `3.14`, `-7` | `"number"` |
| String | `"hello"`, `'hello'` | `"string"` |
| Boolean | `true`, `false` (also `True`, `False`) | `"bool"` |
| Null | `null` (also `None`) | `"null"` |
| List | `[1, 2, 3]`, `[]` | `"list"` |
| Function | `fn add(a, b) { ... }`, `print` | `"function"` |
| Module | `import math`, then `math` | `"module"` |

```bibo
name = "Bibo"
year = 2026
pi = 3.14
is_fun = true
nothing = null

year = year + 1       # variables can be reassigned
```

Variable names may contain letters, digits and underscores, and cannot start with a digit or be a keyword. Unicode letters work too: `café = 16` is a valid variable name.

Built-in functions and functions defined with `fn` are ordinary variables. Defining `fn len(x) { ... }` or assigning to `len` replaces the built-in. Avoid names like `print` or `len` for your own variables unless you mean to replace them.

### Operators

From highest precedence to lowest:

| Precedence | Operators | Meaning |
|---|---|---|
| 1 | `( ... )`, `name(...)`, `value[index]`, `module.member` | grouping, function calls, indexing, member access |
| 2 | `-x` | unary minus |
| 3 | `*`, `/`, `%` | multiplication, division, modulo |
| 4 | `+`, `-` | addition, subtraction (`+` also joins text and lists) |
| 5 | `<`, `<=`, `>`, `>=`, `==`, `!=` | comparison |
| 6 | `not` | logical not |
| 7 | `and` | logical and (short-circuits) |
| 8 | `or` | logical or (short-circuits) |
| 9 | `=` | assignment (a statement, not an expression) |

Notes:

- `not x == 5` means `not (x == 5)`, and `x + 1 == 6` means `(x + 1) == 6`.
- `and` and `or` are short-circuiting and return one of their operands, like in Python: `print(0 or 5)` prints `5`, and `print("a" and 2)` prints `2`. The right side is only evaluated when it is needed. `not` always returns `true` or `false`.
- Any value can be used as a condition. `false`, `null`, `0`, `0.0`, `""` and `[]` are false; every other value is true. So `if items { ... }` runs when the list is not empty.
- `==` compares values. Values of different types are never equal (`1 == "1"` is `false`, `1 == true` is `false`). Lists are equal when they have the same items in the same order. Functions are equal only when they are the same function.
- `+` adds two numbers or joins two lists into a new list: `[1, 2] + [3]` is `[1, 2, 3]`. If either side is a string, `+` joins both sides as text: `"age: " + 5` is `"age: 5"`, and `[1, 2] + " end"` is `"[1, 2] end"`. Other combinations are errors that list what works.
- `*` multiplies two numbers. It also repeats a string or a list with a whole number on either side: `"ab" * 3` and `3 * "ab"` are `"ababab"`, and `[0] * 3` is `[0, 0, 0]`. `1.5` or `0.5` repetitions are errors, but `2.0` works.
- `-`, `/` and `%` only work with numbers.
- Lists can be compared with `==` and `!=`, but not with `<`, `>`, `<=` or `>=`.
- `/` produces a decimal result when needed: `10 / 4` is `2.5`, and `6 / 2` is shown as `3`.

### Printing and input

```bibo
print("Hello", "Bibo", 3)      # Hello Bibo 3
print()                        # prints an empty line

name = input("Your name: ")    # asks, returns the answer as a string
age = num(input("Your age: ")) # converts the answer to a number
```

### Conditionals and layout

```bibo
score = 75

if score >= 90 {
    print("A")
} elif score >= 70 {
    print("B")
} elif score >= 50 {
    print("C")
} else {
    print("Keep going")
}
```

- `{ }` marks a block and indentation is only for readability. Spaces, tabs or no indentation at all all work.
- `elif` and `else if` mean the same thing. `elif` and `else` may start on the next line after `}`.
- A block can be written on one line: `if score > 50 { print("Passed") }`.
- A line that ends with an operator (`+ - * / % == != < <= > >= =`) or with `and`, `or`, `not`, `else`, `elif` or `if` continues on the next line.
- Inside `( )` and `[ ]`, newlines are ignored, so calls and lists can be split freely.
- An operator at the start of a new line (with no trailing operator on the line before) is a syntax error. Put the operator at the end of the previous line.

```bibo
total = 1 +
    2 * 3

if
score >= 70
{
    print("Passed")
}

print(
    "Total:",
    total
)
```

### Loops

```bibo
count = 1
while count <= 3 {
    print(count)
    count = count + 1
}
```

`break` leaves the innermost loop immediately. `continue` jumps to the next iteration:

```bibo
number = 0
while number < 10 {
    number = number + 1
    if number % 2 == 0 {
        continue        # skip even numbers
    }
    if number > 7 {
        break           # leave the loop before 9
    }
    print(number)       # 1, 3, 5, 7
}
```

`break` and `continue` also work in `for` loops (see below). Using either outside a loop is a syntax error. Both only affect the innermost loop that contains them.

`while` uses the same truthiness rules as `if`, so a list works as a condition until it is empty:

```bibo
items = [1, 2, 3]
while items {
    print(len(items))
    pop(items)
}
```

### Lists

A list is an ordered group of values. Write a list with square brackets:

```bibo
fruits = ["apple", "banana", "cherry"]
numbers = [1, 2, 3]
mixed = [1, "two", true, null, [3, 4]]
empty = []
```

Lists may span several lines and may end with a trailing comma.

Indexing starts at 0. Negative indices count from the end, so `items[-1]` is the last item:

```bibo
print(fruits[0])           # apple
print(fruits[-1])          # cherry
print(fruits[1])           # banana

fruits[1] = "blueberry"    # change an item
print(fruits)              # ["apple", "blueberry", "cherry"]
```

Trying to read or write past the end gives a `RuntimeError` with the index and the list length. The index must be a whole number; `items[1.0]` works, `items[0.5]` does not.

Lists have reference semantics: assigning a list to a variable, or passing it to a function, does not copy it.

```bibo
a = [1, 2]
b = a
b[0] = 99
print(a)      # [99, 2]
```

Use `+` to create a new list from two lists, `len` for the number of items, `append(list, value)` to add an item at the end and `pop(list)` to remove and return the last item:

```bibo
numbers = [1, 2]
numbers = numbers + [3]     # [1, 2, 3], a new list
append(numbers, 4)          # numbers is now [1, 2, 3, 4]
last = pop(numbers)         # last is 4, numbers is [1, 2, 3]
print(len(numbers))         # 3
```

`*` repeats a list: `[0] * 4` is `[0, 0, 0, 0]`, `2 * [1, 2]` is `[1, 2, 1, 2]`, and zero or a negative count gives `[]`.

`print` shows strings inside a list in quotes: `print(["a", 1])` prints `["a", 1]`. Nested lists are printed the same way: `[[1, 2], [3]]`.

### for loops

`for` runs a block once for every item of a list, or every character of a string:

```bibo
for fruit in ["apple", "banana", "cherry"] {
    print(fruit)
}

for letter in "abc" {
    print(letter)
}

for n in range(1, 6) {      # 1, 2, 3, 4, 5
    print(n * n)
}
```

- `range(stop)` gives `0` up to but not including `stop`. `range(start, stop)` and `range(start, stop, step)` work like in Python, and return a normal list.
- `break` and `continue` work the same way as in `while` loops.
- The loop variable is an ordinary variable in the current scope. After the loop it keeps the last value it had.
- `for` only accepts a list or a string. Other values give a `RuntimeError`.

### Strings

Strings can be written with double or single quotes. `+` joins strings or any value after a string, `*` repeats a string, `==` compares them, and `[...]` reads a single character:

```bibo
greeting = "Hello" + ", " + "Bibo!"
print(greeting)          # Hello, Bibo!
print(greeting[0])       # H
print(greeting[-1])      # !
print(len(greeting))     # 12
print("ab" * 3)          # ababab
print("Total: " + 12)    # Total: 12
```

Escape sequences inside strings: `\n` (newline), `\t` (tab), `\r`, `\\`, `\"` and `\'`. Strings cannot be changed with index assignment, and they cannot span multiple lines.

### Functions

```bibo
fn greet(name) {
    return "Hello, " + name + "!"
}

fn add(a, b) {
    return a + b
}

print(greet("Bibo"))   # Hello, Bibo!
print(add(2, 3))       # 5
```

- `fn name(params) { ... }` defines a function. Parameters are separated by commas.
- `return value` returns a value and stops the function. A bare `return`, or reaching the end of the function, returns `null`.
- Functions are values. You can store them in variables, pass them to other functions and return them from functions:

```bibo
fn apply_twice(f, value) {
    return f(f(value))
}

fn double(n) {
    return n * 2
}

print(apply_twice(double, 5))   # 20

alias = double
print(alias(7))                 # 14
```

- A function can call itself:

```bibo
fn factorial(n) {
    if n <= 1 {
        return 1
    }
    return n * factorial(n - 1)
}

print(factorial(5))   # 120
```

- Calling a function with the wrong number of arguments is a runtime error: `Function 'add' expects 2 arguments, but got 1.`
- Recursion is limited to 1,000 nested Bibo calls. Deeper recursion gives `RuntimeError: Maximum recursion depth exceeded. Check that your function has a base case that stops the recursion.` instead of crashing.

### Scopes and closures

1. There is one global scope and one local scope per function call. Blocks (`if`, `while`) do not create new scopes.
2. A function can read variables from the scope where it was defined and from every scope outside it, up to the global scope.
3. Assignment (`x = ...`) inside a function creates or updates a local variable of that call. It never changes an outer variable. A name assigned anywhere in a function body is local to the whole call, even if the assignment is inside an `if` or comes after the line that reads it.

```bibo
x = 1

fn change() {
    x = 2        # a new local x
    print(x)     # 2
}

change()
print(x)         # 1
```

Because `x` is assigned inside `show`, it is local to `show` for the whole call. Reading it before the assignment has run is an error:

```bibo
x = 10

fn show() {
    print(x)     # RuntimeError: Variable 'x' is not defined yet...
    x = 1
}
```

To change a value outside the function, return the new value and assign it outside:

```bibo
count = 1

fn increased(n) {
    return n + 1
}

count = increased(count)
print(count)   # 2
```

A function defined inside another function keeps access to the outer function's variables after the outer call has finished. This is a closure:

```bibo
fn make_adder(amount) {
    fn add(number) {
        return number + amount
    }
    return add
}

add_five = make_adder(5)
add_ten = make_adder(10)

print(add_five(3))   # 8
print(add_ten(3))    # 13
```

Each call to `make_adder` creates its own `amount`, so `add_five` and `add_ten` stay independent. A closure can read an outer local after that local has been assigned; reading it before the assignment gives the same "not defined yet" error. There is no `global` or `nonlocal` keyword yet.

### Modules and the standard library

A module is a `.bibo` file with its own global names. Load one with `import`:

```bibo
import math
import text as t
from lists import sort
import random

print(math.sqrt(144))        # 12
print(math.power(2, 10))     # 1024
print(t.upper("bibo"))       # BIBO
print(sort([3, 1, 2]))       # [1, 2, 3]
print(math.pi)               # 3.141592653589793
```

- `import name` loads a module and binds it to `name`.
- `import name as alias` uses another name. `import a, b` loads several modules in one line.
- `from name import member` copies one public member into a variable. `from name import member as alias` renames it. `from name import *` is not supported.
- `module.member` reads a member, which can be a function or a value such as `math.pi`. Only modules have members: `x.y` on a number is a runtime error. Assigning to a member (`math.pi = 3`) is a syntax error.
- A module is a value with type `"module"`. `print(math)` shows `<module math>`. Importing the same module again returns the same module and does not run the file a second time, so names and lists inside the module keep their values.
- Names that start with `_` are private. `text._lowercase` and `from text import _lowercase` give an error. This applies to the standard library too.
- Bibo looks in the standard library (`bibo/lib/`) first, then for `name.bibo` in the same folder as the program you are running. Standard library names (`lists`, `math`, `random`, `text`) are reserved, so a local `math.bibo` cannot replace the real `math`. If a module is missing, the error lists the standard library names.
- Modules can import other modules. Circular imports are not allowed: if `a` imports `b` and `b` imports `a`, the program stops with `Circular import: a -> b -> a.`
- An `import` inside a function is local to that function call, like any other assignment. The name is not visible outside, and reading it before the `import` line gives `Variable '...' is not defined yet.`
- When code inside a module fails, the error shows the module's own file, line and source line.
- Module names are plain names: there are no packages or dotted names like `import a.b` yet.

The standard library has four modules:

| Module | What it has |
|---|---|
| `math` | `pi`, `e`, `abs`, `min`, `max`, `floor`, `ceil`, `round`, `sqrt`, `power`, `gcd`, `factorial`, `clamp` |
| `text` | `upper`, `lower`, `capitalize`, `trim_left`, `trim_right`, `trim`, `starts_with`, `ends_with`, `contains`, `index_of`, `replace`, `split`, `words`, `join`, `reverse` |
| `lists` | `sum`, `min`, `max`, `contains`, `index_of`, `reverse`, `slice`, `sort`, `unique` |
| `random` | `seed`, `random`, `randint`, `choice`, `shuffle` |

#### math

| Member | What it does |
|---|---|
| `pi`, `e` | Constants: 3.141592653589793 and 2.718281828459045 |
| `abs(x)` | Absolute value |
| `min(a, b)`, `max(a, b)` | Smaller or larger of two numbers, or of two strings |
| `floor(x)`, `ceil(x)` | Round down or up to a whole number |
| `round(x)` | Nearest whole number; halves go away from zero (`2.5` -> `3`, `-2.5` -> `-3`) |
| `sqrt(x)` | Square root of a number that is 0 or more |
| `power(base, exp)` | `base` to a whole-number power; a negative exponent gives `1 / ...` |
| `gcd(a, b)` | Greatest common divisor of two whole numbers |
| `factorial(n)` | `n!` for a whole number `n` that is 0 or more (`factorial(0)` is 1) |
| `clamp(x, low, high)` | `x` limited to the range `low` to `high` |

```bibo
import math
print(math.sqrt(2))          # 1.414213562373095
print(math.round(2.5))       # 3
print(math.factorial(5))     # 120
print(math.clamp(15, 0, 10)) # 10
```

#### text

All functions take strings unless noted, and return a new string (or a list) without changing the input.

| Function | What it does |
|---|---|
| `upper(s)`, `lower(s)` | Change ASCII letters (`a-z`, `A-Z`); other characters stay as they are |
| `capitalize(s)` | First letter to upper case, the rest stays as it is |
| `trim_left(s)`, `trim_right(s)`, `trim(s)` | Remove spaces, tabs and newlines from the left, the right or both ends |
| `starts_with(s, prefix)`, `ends_with(s, suffix)`, `contains(s, part)` | `true` or `false` |
| `index_of(s, part)` | Position of the first `part` inside `s`, or `-1` when it is not there |
| `replace(s, old, new)` | Replace every `old` with `new`; `old` cannot be empty |
| `split(s, sep)` | List of pieces between separators: `split("a,b,c", ",")` -> `["a", "b", "c"]`; `sep` cannot be empty |
| `words(s)` | List of words, split at spaces, tabs and newlines; empty pieces are skipped |
| `join(items, sep)` | Join list items with `sep` between them: `join(["a", "b"], "-")` -> `"a-b"` |
| `reverse(s)` | The string backwards |

```bibo
import text
print(text.upper("Bibo"))                # BIBO
print(text.trim("  hi  "))               # hi
print(text.split("a,b,c", ","))          # ["a", "b", "c"]
print(text.join(["a", "b", "c"], " | ")) # a | b | c
```

#### lists

| Function | What it does |
|---|---|
| `sum(items)` | Add all items; an empty list gives `0` |
| `min(items)`, `max(items)` | Smallest or largest item; an empty list gives an error |
| `contains(items, value)` | `true` when `value` is in the list |
| `index_of(items, value)` | Position of the first `value`, or `-1` when it is not in the list |
| `reverse(items)` | A new list with the items in the opposite order |
| `slice(items, start, end)` | A new list from `start` up to (not including) `end`; negative positions count from the end |
| `sort(items)` | A new list in ascending order; the original list is not changed. Works on all numbers or all strings |
| `unique(items)` | A new list with each value once, in the order of first appearance |

```bibo
import lists
numbers = [7, 2, 9, 2, 4]
print(lists.sum(numbers))          # 24
print(lists.sort(numbers))         # [2, 2, 4, 7, 9]
print(lists.unique(numbers))       # [7, 2, 9, 4]
print(lists.slice(numbers, 1, 3))  # [2, 9]
print(lists.slice(numbers, -2, len(numbers)))  # [2, 4]
print(numbers)                     # [7, 2, 9, 2, 4]
```

#### random

`random` is a small pseudo-random number generator for games and tests. It starts from the same fixed state every time a program runs, and `seed(n)` sets that state again, so calling `seed` with the same whole number gives the same sequence. The numbers are not safe for passwords or anything that needs real randomness.

| Function | What it does |
|---|---|
| `seed(n)` | Reset the generator with a whole number `n` |
| `random()` | A number from 0 up to (but not including) 1 |
| `randint(low, high)` | A whole number from `low` to `high`, including both ends |
| `choice(items)` | One item from a list, picked by chance; an empty list gives an error |
| `shuffle(items)` | Mix a list in place and return it |

```bibo
import random
random.seed(99)
print(random.randint(1, 6))                     # 4
print(random.choice(["math", "text", "lists"])) # lists
```

The standard library checks its arguments and uses the `error()` built-in to explain mistakes in plain words: `math.sqrt("x")` gives `math.sqrt needs a number, but got string.`

### Built-in functions

| Function | What it does | Example |
|---|---|---|
| `print(...)` | Prints values separated by spaces, then a newline | `print("x =", 5)` |
| `input(prompt?)` | Reads one line from the user and returns it as a string | `name = input("Name: ")` |
| `len(text_or_list)` | Number of characters in a string, or items in a list | `len("Bibo")` -> `4`, `len([1, 2])` -> `2` |
| `type(value)` | Type name: `"number"`, `"string"`, `"bool"`, `"null"`, `"list"`, `"function"`, `"module"` | `type(3)` -> `"number"` |
| `str(value)` | Converts a value to a string | `str(42)` -> `"42"` |
| `num(value)` | Converts a string (or number) to a number | `num("3.14")` -> `3.14` |
| `append(list, value)` | Adds a value to the end of a list (changes the list) | `append(items, 4)` |
| `pop(list)` | Removes and returns the last item of a list | `last = pop(items)` |
| `range(stop)` / `range(start, stop)` / `range(start, stop, step)` | Returns a list of numbers for loops | `range(1, 4)` -> `[1, 2, 3]` |
| `error(message)` | Stops the program and shows `message` as a runtime error | `error("Not allowed")` |

`error(message)` is how the standard library reports bad arguments. You can call it in your own functions too; for example `if age < 0 { error("Age cannot be negative.") }` stops the program with that sentence, the file, the line and a `^` pointer.

### The interactive shell (REPL)

Run `bibo` (or `python -m bibo` in the source folder) with no arguments to open the REPL. It runs each line as you type it and prints expression results:

```text
Bibo 0.5.2 - interactive shell
Press Ctrl+D (on Windows: Ctrl+Z, then Enter) to exit.
Try: print("Hello!")   or   2 + 3 * 4   or   import math
Tip: blocks use { }, indentation is free, and a line ending in an
     operator such as + or = continues on the next line.
bibo> numbers = [3, 1, 2]
bibo> append(numbers, 5)
bibo> numbers[0]
3
bibo> 1 +
  ... 2 * 3
7
bibo> x =
  ... 0
bibo> if x { print("full") } elif [] { print("empty") } else { print("other") }
other
bibo> for n in [1, 2] {
  ...     print(n * 10)
  ... }
10
20
bibo> fn add(a, b) {
  ...     return a + b
  ... }
bibo> add(3, "!")   # + joins text when either side is a string
"3!"
bibo> import math
bibo> math.floor(2.9)
2
bibo>
```

The REPL keeps reading with the `... ` prompt while `(`, `[` or `{` is unclosed, and when a line ends with an operator, `=`, `and`, `or`, `not`, `else` or `elif`. A line ending in `elif` can be followed by its condition on the next line. The one thing the REPL cannot do is add `elif` or `else` on a new line after an `if` block has already finished running. Put `} else {` on the closing-brace line or keep the braces open while typing.

### Error messages

```text
SyntaxError: Single '=' is for assignment. Use '==' to compare values. (example.bibo, line 3, column 8)
  3 | if age = 18 {
    |        ^
```

```text
RuntimeError: Division by zero is not allowed. (example.bibo, line 2, column 10)
  2 | print(10 / 0)
    |          ^
```

```text
RuntimeError: Function 'add' expects 2 arguments, but got 1. (example.bibo, line 9, column 1)
  9 | add(1)
    | ^
```

```text
RuntimeError: List index 5 is out of range for a list of length 2. (example.bibo, line 4, column 14)
  4 | print(numbers[5])
    |              ^
```

```text
RuntimeError: '+' cannot combine a list and a number. Use two numbers, two lists, or a string to join values as text. (example.bibo, line 1, column 11)
  1 | print([1] + 1)
    |           ^
```

```text
RuntimeError: Module 'nope' was not found. Use a standard library module (lists, math, random, text) or put nope.bibo in the program folder. (example.bibo, line 1, column 1)
  1 | import nope
    | ^
```

When the error happens inside an imported module, the file, line and source line are the module's own:

```text
RuntimeError: math.sqrt needs a number that is 0 or more, but got -1. (...\bibo\lib\math.bibo, line 90, column 9)
  90 |         error("math.sqrt needs a number that is 0 or more, but got " + x + ".")
     |         ^
```

### Limitations (v0.5.2)

- Editor support is a VS Code extension only. Other editors show `.bibo` files as plain text.
- No maps/dictionaries, sets or tuples yet.
- No list slicing syntax (`items[1:3]`) and no methods. Use `lists.slice` from the standard library, or the built-in functions `append`, `pop`, `len` and `range`.
- `range` returns a real list, so very large ranges use memory.
- No default parameters, keyword arguments or anonymous functions.
- No `global` or `nonlocal`: a function cannot assign to an outer variable. Return the new value instead. A name assigned inside a function is local for the whole call, so read a local only after assigning it.
- No packages, dotted module names (`import a.b`) or `from x import *`. Circular imports are not allowed.
- Standard library names (`lists`, `math`, `random`, `text`) are reserved and cannot be replaced by a local file with the same name.
- Imported module files are searched only in the standard library and in the folder of the program being run.
- Strings cannot span multiple lines.
- Assignment is a statement, so `x = y = 1` does not work and `=` cannot appear inside an expression.
- Numbers use a dot as the decimal separator: `3.14`, not `3,14`.
- Recursion is limited to 1,000 nested calls.

## Examples

| File | What it shows |
|---|---|
| [`examples/hello.bibo`](examples/hello.bibo) | Variables, strings and `print` |
| [`examples/factorial.bibo`](examples/factorial.bibo) | A `while` loop that computes 5! = 120 |
| [`examples/even_or_odd.bibo`](examples/even_or_odd.bibo) | `input`, `num`, `%` and `if` / `else` |
| [`examples/star_triangle.bibo`](examples/star_triangle.bibo) | Nested loops and building a string |
| [`examples/sum_1_to_10.bibo`](examples/sum_1_to_10.bibo) | Accumulator pattern, sums 1..10 |
| [`examples/fizzbuzz.bibo`](examples/fizzbuzz.bibo) | `else if` chains with FizzBuzz |
| [`examples/functions.bibo`](examples/functions.bibo) | Defining functions, `return`, passing functions as arguments |
| [`examples/recursion.bibo`](examples/recursion.bibo) | Recursive factorial and Fibonacci |
| [`examples/closures.bibo`](examples/closures.bibo) | A function that returns a closure |
| [`examples/break_continue.bibo`](examples/break_continue.bibo) | `break` and `continue` in a loop |
| [`examples/lists.bibo`](examples/lists.bibo) | Creating lists, indexing, `append` and `pop` |
| [`examples/for_loop.bibo`](examples/for_loop.bibo) | A `for` loop with `break` and `continue` |
| [`examples/times_table.bibo`](examples/times_table.bibo) | `for` and `range`: prints the 7 times table |
| [`examples/todo_list.bibo`](examples/todo_list.bibo) | An interactive to-do list with `input`, lists and `for` |
| [`examples/string_loop.bibo`](examples/string_loop.bibo) | Looping over a string and string indexing |
| [`examples/flexible_syntax.bibo`](examples/flexible_syntax.bibo) | `#` comments, free indentation, `elif`, line continuation and truthiness |
| [`examples/repeat_and_join.bibo`](examples/repeat_and_join.bibo) | Repeating text and lists with `*`, joining values with `+` |
| [`examples/modules.bibo`](examples/modules.bibo) | Using the standard library modules `math`, `text`, `lists` and `random` |
| [`examples/word_stats.bibo`](examples/word_stats.bibo) | Counting words, the longest word and reversed text with `text` |
| [`examples/guess_number.bibo`](examples/guess_number.bibo) | A number guessing game with `random`, `input` and `while` |

```bash
bibo examples/lists.bibo
```

## Performance

The script [`benchmarks/run_benchmarks.py`](benchmarks/run_benchmarks.py) runs the same two programs in Bibo and in CPython. Results below are from a Windows machine with Python 3.11.6, best of 3 runs, process startup included:

| Benchmark | Bibo v0.4.0 | Bibo v0.5.0 | CPython 3.11 | Ratio (v0.5.0) |
|---|---|---|---|---|
| Recursive `fib(25)` (242,785 calls) | 1.405 s | 1.431 s | 0.075 s | ~19x slower |
| `while` loop, 200,000 iterations | 0.768 s | 0.758 s | 0.086 s | ~9x slower |

v0.5.0 uses the same bytecode compiler and stack VM as v0.4.0, and the measured times are about the same. v0.5.1 and v0.5.2 do not change the compiler, the VM or the standard library, so the v0.5.0 timings still apply. The compiler fuses common instruction patterns (such as `total = total + i` and `i = i + 1`) into single superinstructions, and function calls use an explicit call stack instead of Python recursion.

Each Bibo instruction is still executed by Python code, while CPython runs bytecode compiled to C, so Bibo stays slower on pure computation. The numbers in [`benchmarks/README.md`](benchmarks/README.md) are re-measured when the compiler, VM or standard library changes.

Bibo is fine for learning and small scripts that spend most of their time waiting for input. It is not suitable for heavy number crunching yet.

## Project structure

```text
Bibo/
├── bibo/
│   ├── __init__.py      # package entry point, run() helper and version
│   ├── __main__.py      # command line: bibo / python -m bibo
│   ├── tokens.py        # token types
│   ├── lexer.py         # source code -> tokens
│   ├── ast_nodes.py     # AST node classes
│   ├── parser.py        # tokens -> AST
│   ├── bytecode.py      # opcodes and Code objects
│   ├── compiler.py      # AST -> bytecode, local slots, peephole optimizer
│   ├── vm.py            # stack VM, runtime values, modules, built-in functions
│   ├── repl.py          # interactive shell
│   ├── errors.py        # error classes and error formatting
│   └── lib/             # standard library written in Bibo
│       ├── math.bibo
│       ├── text.bibo
│       ├── lists.bibo
│       └── random.bibo
├── installer/
│   └── BiboSetup.cs     # Windows installer source (C#, .NET Framework 4)
├── vscode/              # VS Code extension (language, highlighting, Run button, Code Runner setup)
│   ├── package.json
│   ├── extension.js
│   ├── language-configuration.json
│   ├── syntaxes/bibo.tmLanguage.json
│   └── media/           # play button icons
├── examples/            # sample Bibo programs
├── benchmarks/          # speed comparisons against CPython
├── tests/               # automated tests (unittest)
├── tools/
│   ├── self_check.py    # one-command check
│   ├── build_vscode_extension.py # builds dist/bibo-0.2.0.vsix
│   ├── build_installer.py # builds dist/BiboSetup.exe (and the vsix)
│   └── test_vscode_extension.js # checks for the extension helpers (Node.js)
├── docs/
│   ├── github/          # drafts for repository settings, releases and posts
│   └── tr/              # Turkish guides (getting started, testing, posting)
├── first_program.bibo   # starter file for new learners
├── bibo.cmd             # Windows launcher (works from any folder)
├── pyproject.toml       # pip packaging and the bibo command
├── CHANGELOG.md         # what changed in each version
├── README.md            # this file (English)
├── README.tr.md         # Turkish translation
├── .github/
│   └── workflows/ci.yml # GitHub Actions: tests and extension checks
├── LICENSE              # MIT
└── .gitignore           # ignores build output, including dist/
```

## How Bibo works

Source code passes through these stages:

```text
file.bibo -> [Lexer] -> tokens -> [Parser] -> AST -> [Compiler] -> bytecode -> [VM] -> output
```

1. The lexer (`lexer.py`) splits the text into tokens: numbers, strings, names, operators, keywords and newlines. `age = 18` becomes `IDENT("age")`, `OP("=")`, `NUMBER(18)`, `NEWLINE`. It treats `#` and `//` as comments and skips newlines inside `( )` and `[ ]`.
2. The parser (`parser.py`) builds a tree called the AST from the tokens, using the grammar at the top of the file. Each node represents one action, such as assigning a value, defining a function, running a loop, importing a module or reading a member with `.`.
3. The compiler (`compiler.py`) turns the AST into `Code` objects (`bytecode.py`): a flat list of `(opcode, argument)` instructions with a source line and column for each one. It decides at compile time which names are local to a function, gives locals slot numbers, and stores captured outer locals in cells for closures. A peephole pass replaces common instruction patterns, such as `total = total + i` inside a loop, with fused superinstructions. Imports compile to import instructions, and `name.member` compiles to a member lookup.
4. The VM (`vm.py`) runs the bytecode with an operand stack. It has a Python function for each opcode, keeps Bibo's call stack in a Python list (so Bibo recursion does not use Python recursion), and uses plain Python lists for Bibo lists. Lists are shared by reference, so `append` and index assignment change the same list object. Built-in functions such as `print`, `len`, `range` and `error` live in the same file.
5. Modules are loaded by the VM on the first `import`. It looks in `bibo/lib/` first and then next to the program file, compiles the module, runs it once in its own globals, and keeps a `Module` object in a cache on the VM, so a second import returns the same object. Module functions keep a link to the module's globals, which is how `random` remembers its state between calls. The standard library files in `bibo/lib/` are written in Bibo and run on the same VM as your own code.

When something goes wrong, the lexer, parser or VM raises a `BiboSyntaxError` or `BiboRuntimeError`. `errors.py` formats it with the file, line, column, source line and a `^` under the offending character. Errors raised while running an imported module carry that module's file name and source text, so the message points at the module line that failed.

## Testing

From the project root:

```bash
python tools/self_check.py                                 # one-command check
python -m unittest                                         # all 390 tests, about 5 seconds
python -m unittest tests.test_bibo.TestModules -v          # modules and import tests
python -m unittest tests.test_bibo.TestStandardLibrary -v  # standard library tests
python -m unittest tests.test_bibo.TestBytecodeFusion -v   # fused bytecode instructions
python -m bibo examples/modules.bibo                       # run one example
python -m bibo                                             # start the REPL
python benchmarks/run_benchmarks.py                        # compare speed with CPython
node tools/test_vscode_extension.js                        # 11 checks for the VS Code extension
python tools/build_vscode_extension.py                     # build dist/bibo-0.2.0.vsix
python tools/build_installer.py                            # build dist/BiboSetup.exe (and the vsix)
```

The tests check arithmetic, strings, variables, logic, `if` / `else if`, `while`, functions, closures, scopes, `break` / `continue`, lists, indexing, `for` loops, list built-ins, syntax errors, runtime errors, the REPL, every example file, the benchmark outputs and the command line. The v0.5 tests cover imports and aliases, `from ... import`, module caching and private names, missing modules and members, circular imports, error locations inside modules, each standard library module, the `error()` built-in, calling the result of a call and the new examples. The VS Code extension has its own 11 checks in `tools/test_vscode_extension.js` (run with Node.js); they cover launcher detection, PATH lookup, argument quoting and the Code Runner setup. The Code Runner setup itself is also tested in VS Code with a temporary profile (a `.bibo` file gets the `.bibo` executor without replacing Code Runner's own mappings).

The same tests and self check run on GitHub Actions for every push to `main`: Python 3.10 to 3.14 on Ubuntu, and Python 3.13 on Windows together with the extension checks and the extension build (`.github/workflows/ci.yml`).

Turkish guides: [`docs/tr/getting-started.md`](docs/tr/getting-started.md) (step by step from zero) and [`docs/tr/testing-guide.md`](docs/tr/testing-guide.md) (testing and small exercises).

## Roadmap

| Version | Goal | Status |
|---|---|---|
| **v0.1.0** | Core language: variables, expressions, `if` / `else if` / `else`, `while`, built-ins, REPL, tests, docs | Done |
| **v0.2.0** | Functions and control flow: `fn`, `return`, local scopes, closures, recursion, `break`, `continue` | Done |
| **v0.3.0** | Lists and iteration: `[1, 2, 3]`, indexing, `for x in list { ... }`, `append`, `pop`, `range`, string indexing | Done |
| **v0.4.0** | Flexible syntax, friendlier operators, bytecode compiler and stack VM | Done |
| **v0.5.0** | Modules (`import`), standard library written in Bibo (`math`, `text`, `lists`, `random`), `bibo` command and Windows installer | Done |
| **v0.5.1** | VS Code extension (syntax highlighting, Run button, REPL command); the Windows installer sets it up automatically | Done |
| **v0.5.2** | VS Code extension 0.2.0: Code Runner support and a download hint when Bibo is missing | Done |
| **v0.6.0** | Maps and sets, more list and string helpers, web playground | Next |
| **v1.0.0** | Stable language and complete documentation | Long-term goal |

## Contributing

Bug reports, questions and pull requests are welcome. If you want to send a change:

- Run `python -m unittest` first, and add a test for new behavior.
- Keep the code simple. The files in `bibo/` are meant to be readable from top to bottom.
- Describe what you changed and how you tested it in your own words.

### Publishing your own copy on GitHub

```bash
git remote add origin https://github.com/axdeshwid/bibo.git
git push -u origin main
```

## License

MIT. See [LICENSE](LICENSE).
