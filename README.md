# Bibo 🐣

**English** | [Türkçe](README.tr.md)

**Bibo** is a small, beginner-friendly programming language written from scratch in Python — lexer, parser, interpreter and all. It has a clean, familiar syntax, zero dependencies and error messages that actually explain what went wrong.

The goal is to grow Bibo in the open, step by step, into a real general-purpose language that anyone can learn from, use and build with.

> **Current version: v0.2.0** — functions, closures, recursion and `break` / `continue`.

## Why Bibo?

Bibo is not trying to replace Python or JavaScript. Its edge is what it is designed for:

- **A language you can read in one sitting.** The whole implementation is about 1,650 lines of plain Python in nine small files — no dependencies, no parser generators, no magic. You can follow a program from text to result and actually understand how programming languages work.
- **Built for learners, not for machines.** Conditions must be real booleans, `"1" + 1` is an error with a hint instead of a surprise, and `=` vs `==` mistakes are caught with a clear message. Errors point to the file, line, column and the exact character.
- **Real concepts, small core.** Bibo already has first-class functions, closures, recursion, lexical scopes and `break` / `continue` — in a language small enough to learn in a day.
- **Developed in the open, step by step.** Every release is a complete milestone with code, tests, examples, docs and benchmarks. The roadmap is public.
- **Bilingual documentation.** English for the world, Turkish for the community at home.

What Bibo is **not** (yet): the fastest language, a new paradigm, or production-ready. If you need speed or huge libraries today, use Python, JavaScript or Rust. Bibo is where you go to learn how a language works — and to help build one.

## Features (v0.2.0)

- **Variables** and `//` comments
- **Values:** numbers, strings, booleans (`true`, `false`) and `null`
- **Operators:** `+ - * / %`, comparisons (`== != < <= > >=`) and logic (`and`, `or`, `not`)
- **Conditionals:** `if`, `else if`, `else` with `{ ... }` blocks
- **Loops:** `while`, plus `break` and `continue`
- **Functions:** `fn name(a, b) { ... return ... }` — first-class values, recursion, closures, local scopes
- **Built-in functions:** `print`, `input`, `len`, `type`, `str`, `num`
- **Interactive shell (REPL)**
- **Helpful errors** with file, line, column, the offending source line and a `^` pointer
- **Zero dependencies** — only Python 3.10 or newer is required

## Quick start

You only need **Python 3.10+** (nothing to install with pip).

```bash
git clone https://github.com/<your-username>/bibo.git
cd bibo

# Run a program
python -m bibo examples/hello.bibo

# Start the interactive shell
python -m bibo

# Run the test suite
python -m unittest

# Compare speed with CPython
python benchmarks/run_benchmarks.py
```

On Windows, if `python` is not on your PATH, try `py -m bibo ...` instead.

### Hello, Bibo!

```bibo
// hello.bibo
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

Save it as `hello.bibo` and run `python -m bibo hello.bibo`.

### A taste of functions

```bibo
fn factorial(n) {
    if n <= 1 {
        return 1
    }
    return n * factorial(n - 1)
}

print(factorial(5))   // 120
```

## Language guide

### Comments

```bibo
// This is a comment. Bibo ignores everything after // until the end of the line.
print("Hello") // comments can also follow code
```

### Values and variables

| Type | Examples | `type(x)` returns |
|---|---|---|
| Number | `42`, `3.14`, `-7` | `"number"` |
| String | `"hello"`, `'hello'` | `"string"` |
| Boolean | `true`, `false` | `"bool"` |
| Null | `null` | `"null"` |
| Function | `fn add(a, b) { ... }`, `print` | `"function"` |

```bibo
name = "Bibo"
year = 2026
pi = 3.14
is_fun = true
nothing = null

year = year + 1       // variables can be reassigned
```

Variable names may contain letters, digits and underscores, and cannot start with a digit or be a keyword. Unicode letters work too: `yaş = 16` is a valid variable name.

Built-in functions and `fn` definitions are ordinary variables under the hood: defining `fn len(x) { ... }` or assigning to `len` replaces the built-in. Avoid using names like `print` or `len` for your own variables unless you mean to replace them.

### Operators

From highest precedence to lowest:

| Precedence | Operators | Meaning |
|---|---|---|
| 1 | `( ... )`, `name(...)` | grouping, function calls |
| 2 | `-x` | unary minus |
| 3 | `*`, `/`, `%` | multiplication, division, modulo |
| 4 | `+`, `-` | addition, subtraction (`+` also joins two strings) |
| 5 | `<`, `<=`, `>`, `>=`, `==`, `!=` | comparison |
| 6 | `not` | logical not |
| 7 | `and` | logical and (short-circuits) |
| 8 | `or` | logical or (short-circuits) |
| 9 | `=` | assignment (a statement, not an expression) |

Useful things to know:

- `not x == 5` means `not (x == 5)`, and `x + 1 == 6` means `(x + 1) == 6`.
- `and` and `or` are short-circuiting: `false and (1 / 0 == 0)` is simply `false`, and the right side is never evaluated.
- `and`, `or`, `not` and conditions need real booleans (`true` / `false`). Numbers are not automatically truthy.
- `==` compares values; values of different types are never equal (`1 == "1"` is `false`, `1 == true` is `false`). Functions are equal only when they are the same function.
- `+` needs two numbers or two strings. `"age: " + 5` is an error — use `"age: " + str(5)` instead.
- `/` always produces a decimal result when needed: `10 / 4` is `2.5`, `6 / 2` is shown as `3`.

### Printing and input

```bibo
print("Hello", "Bibo", 3)      // Hello Bibo 3
print()                        // prints an empty line

name = input("Your name: ")    // asks, returns the answer as a string
age = num(input("Your age: ")) // converts the answer to a number
```

### Conditionals

```bibo
score = 75

if score >= 90 {
    print("A")
} else if score >= 70 {
    print("B")
} else {
    print("Keep going")
}
```

- `{ }` marks a block. Statements are separated by newlines or `;`.
- A block can be written on one line: `if score > 50 { print("Passed") }`.
- Braces may be on their own line in files, but `} else {` on one line is the conventional style.

### Loops

```bibo
count = 1
while count <= 3 {
    print(count)
    count = count + 1
}
```

`break` leaves the innermost loop immediately; `continue` jumps to the next iteration:

```bibo
number = 0
while number < 10 {
    number = number + 1
    if number % 2 == 0 {
        continue        // skip even numbers
    }
    if number > 7 {
        break           // leave the loop before 9
    }
    print(number)       // 1, 3, 5, 7
}
```

Using `break` or `continue` outside a loop is a syntax error. Both only affect the innermost `while` loop that contains them.

### Functions

```bibo
fn greet(name) {
    return "Hello, " + name + "!"
}

fn add(a, b) {
    return a + b
}

print(greet("Bibo"))   // Hello, Bibo!
print(add(2, 3))       // 5
```

- `fn name(params) { ... }` defines a function. Parameters are separated by commas; there is no limit on how many you use.
- `return value` hands a value back and stops the function immediately. `return` without a value, or reaching the end of the function, gives `null`.
- Functions are **values**: you can store them in variables, pass them to other functions and return them from functions:

```bibo
fn apply_twice(f, value) {
    return f(f(value))
}

fn double(n) {
    return n * 2
}

print(apply_twice(double, 5))   // 20

alias = double
print(alias(7))                 // 14
```

- Functions can call themselves — this is **recursion**:

```bibo
fn factorial(n) {
    if n <= 1 {
        return 1
    }
    return n * factorial(n - 1)
}

print(factorial(5))   // 120
```

- Calling a function with the wrong number of arguments is an error: `Function 'add' expects 2 arguments, but got 1.`
- Recursion depth is limited (about 150–200 calls deep, because Bibo runs on Python). Going deeper gives a clean `RuntimeError: Maximum recursion depth exceeded...` instead of crashing.

### Scopes and closures

The rules are short:

1. There is one **global scope** and one **local scope per function call**. Blocks (`if`, `while`) do not create new scopes.
2. A function can **read** variables from the scope where it was defined, and from that scope's parents, all the way out to the global scope.
3. Assignment (`x = ...`) inside a function creates or updates a **local** variable of that call. It never changes an outer variable.

```bibo
x = 1

fn change() {
    x = 2        // this is a new local x
    print(x)     // 2
}

change()
print(x)         // 1  (the outer x is unchanged)
```

To "change" something outside a function, return the new value and assign it outside — this is the idiomatic Bibo way:

```bibo
count = 1

fn increased(n) {
    return n + 1
}

count = increased(count)
print(count)   // 2
```

A function defined inside another function remembers the outer function's variables even after the outer call has finished. That is a **closure**:

```bibo
fn make_adder(amount) {
    fn add(number) {
        return number + amount
    }
    return add
}

add_five = make_adder(5)
add_ten = make_adder(10)

print(add_five(3))   // 8
print(add_ten(3))    // 13
```

Each call to `make_adder` creates its own `amount`, so `add_five` and `add_ten` stay independent. There is no `global` / `nonlocal` keyword yet: inner functions can read outer locals, and return values are the way to pass changes out.

### Built-in functions

| Function | What it does | Example |
|---|---|---|
| `print(...)` | Prints values separated by spaces, then a newline | `print("x =", 5)` |
| `input(prompt?)` | Reads one line from the user and returns it as a string | `name = input("Name: ")` |
| `len(text)` | Number of characters in a string | `len("Bibo")` → `4` |
| `type(value)` | Type name: `"number"`, `"string"`, `"bool"`, `"null"`, `"function"` | `type(3)` → `"number"` |
| `str(value)` | Converts a value to a string | `str(42)` → `"42"` |
| `num(value)` | Converts a string (or number) to a number | `num("3.14")` → `3.14` |

### The interactive shell (REPL)

Run `python -m bibo` with no arguments to open the REPL. It evaluates each line as you type and prints expression results:

```text
Bibo 0.2.0 - interactive shell
Press Ctrl+D (on Windows: Ctrl+Z, then Enter) to exit.
Try: print("Hello!")   or   2 + 3 * 4
Tip: keep 'else' on the same line as '}':  } else {
bibo> x = 10
bibo> x * 2 + 1
21
bibo> fn add(a, b) {
  ...     return a + b
  ... }
bibo> add(2, 3)
5
bibo>
```

In the REPL, keep the opening `{` on the same line as `if` / `while` / `fn`, and write `} else {` on one line. In `.bibo` files you are free to format braces across lines.

### Error messages

Bibo tells you where and why something went wrong:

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

### Current limitations (v0.2.0)

- No lists/arrays, no `for ... in` loop, no `switch`/`match`.
- No default or optional parameters, no keyword arguments, no anonymous functions.
- Calling the result of a call directly (`make_adder(5)(3)`) is not supported yet — assign it to a variable first (`add5 = make_adder(5)`, then `add5(3)`).
- No `global` / `nonlocal`: a function cannot assign to an outer variable. Return the new value instead.
- No modules, `import` or standard library yet.
- Strings cannot span multiple lines.
- Assignment is a statement: `x = y = 1` does not work, and `=` is not allowed inside expressions.
- Numbers always use a dot: write `3.14`, not `3,14`.
- Recursion is limited to roughly 150–200 levels deep.
- Programs run in one file.

## Examples

| File | What it shows |
|---|---|
| [`examples/hello.bibo`](examples/hello.bibo) | Variables, strings and `print` |
| [`examples/factorial.bibo`](examples/factorial.bibo) | A `while` loop that computes 5! = 120 |
| [`examples/even_or_odd.bibo`](examples/even_or_odd.bibo) | `input`, `num`, `%` and `if` / `else` |
| [`examples/star_triangle.bibo`](examples/star_triangle.bibo) | Nested loops and building a string |
| [`examples/sum_1_to_10.bibo`](examples/sum_1_to_10.bibo) | Accumulator pattern, sums 1..10 |
| [`examples/fizzbuzz.bibo`](examples/fizzbuzz.bibo) | `else if` chains with the classic FizzBuzz |
| [`examples/functions.bibo`](examples/functions.bibo) | Defining functions, `return`, passing functions as arguments |
| [`examples/recursion.bibo`](examples/recursion.bibo) | Recursive factorial and Fibonacci |
| [`examples/closures.bibo`](examples/closures.bibo) | A function factory that returns a closure |
| [`examples/break_continue.bibo`](examples/break_continue.bibo) | `break` and `continue` in a loop |

```bash
python -m bibo examples/recursion.bibo
```

## Performance

Bibo is built for learning, not for raw speed — but we measure it honestly. From [`benchmarks/run_benchmarks.py`](benchmarks/run_benchmarks.py) on Windows with Python 3.11.6 (best of 3 runs, process startup included):

| Benchmark | Bibo v0.2.0 | CPython 3.11 | Ratio |
|---|---|---|---|
| Recursive `fib(25)` (242,785 calls) | 3.125 s | 0.076 s | ~41x slower |
| `while` loop, 200,000 iterations | 1.660 s | 0.089 s | ~19x slower |

**Why:** Bibo v0.2 is a tree-walking interpreter written in Python. Every operator, condition and call walks Python objects and dispatches through Python methods, while CPython executes pre-compiled bytecode in C. Being 20–40x slower than CPython on pure computation is normal for a first interpreter.

**What it means:** Bibo v0.2 is great for learning, small scripts and programs that wait on input. It is not suitable for heavy number crunching yet.

**How it gets faster:** v1.0.0 replaces the tree-walker with our own bytecode compiler and a small stack virtual machine. The target is 5–10x faster than today. The numbers in [`benchmarks/README.md`](benchmarks/README.md) are re-measured and updated with every release.

## Project structure

```text
Bibo/
├── bibo/
│   ├── __init__.py      # package entry point and run() helper
│   ├── __main__.py      # command line: python -m bibo
│   ├── tokens.py        # token types
│   ├── lexer.py         # source code -> tokens
│   ├── ast_nodes.py     # AST node classes
│   ├── parser.py        # tokens -> AST
│   ├── interpreter.py   # AST -> running program, scopes, built-in functions
│   ├── repl.py          # interactive shell
│   └── errors.py        # error classes and pretty formatting
├── examples/            # sample Bibo programs
├── benchmarks/          # speed comparisons against CPython
├── tests/               # automated tests (unittest)
├── README.md            # this file (English)
├── README.tr.md         # Turkish translation
├── LICENSE              # MIT
└── .gitignore
```

## How Bibo works

A programming language is two things: **syntax** (how you write it) and **meaning** (what happens when it runs). Bibo source code goes through four simple stages:

```text
file.bibo --> [Lexer] --> tokens --> [Parser] --> AST --> [Interpreter] --> output
```

1. **Lexer** (`lexer.py`) cuts the text into small pieces: numbers, strings, names, operators, keywords. `age = 18` becomes `IDENT("age")`, `OP("=")`, `NUMBER(18)`, `NEWLINE`.
2. **Parser** (`parser.py`) arranges those pieces into a tree (the AST) following the grammar of the language. The tree carries the meaning: "assign this value to that variable", "define a function with these parameters", "repeat this block while the condition is true".
3. **Interpreter** (`interpreter.py`) walks the tree and does what each node says: `print(...)` writes to the screen, `fn` creates a function value that remembers the scope where it was defined, calling a function creates a fresh local scope, and `return` / `break` / `continue` are implemented as tiny internal signals that unwind to the right place.
4. If anything goes wrong at any stage, `errors.py` reports it in plain English with the file, line, column and a `^` pointing at the exact character.

## Testing

Bibo tests itself. From the project root:

```bash
python -m unittest                                    # everything (212 tests, ~6 s)
python -m unittest tests.test_bibo.TestFunctions -v   # only the function tests
python -m bibo examples/recursion.bibo                # run one example
python -m bibo                                        # try things in the REPL
python benchmarks/run_benchmarks.py                   # measure speed against CPython
```

The tests cover arithmetic, strings, variables, logic, `if` / `else if`, `while`, functions, closures, scopes, `break` / `continue`, built-ins, syntax errors, runtime errors, the REPL, every example file, the benchmark results and the command line.

## Roadmap

| Version | Goal | Status |
|---|---|---|
| **v0.1.0** | Core language: variables, expressions, `if` / `else if` / `else`, `while`, built-ins, REPL, tests, docs | ✅ Done |
| **v0.2.0** | Functions and control flow: `fn`, `return`, local scopes, closures, recursion, `break`, `continue` | ✅ Done |
| **v0.3.0** | Lists and iteration: `[1, 2, 3]`, indexing, `for x in list { ... }`, list built-ins, string indexing | 🔜 Next |
| **v0.4.0** | Data and modules: maps/dictionaries, more string functions, `import`, standard library | Planned |
| **v0.5.0** | Tooling: packaging (`pip install`), a `bibo` command, editor syntax highlighting, web playground | Planned |
| **v1.0.0** | Bytecode virtual machine for speed, complete documentation, stable language | Dream |

## Contributing

Bibo is an open learning project. Ideas, bug reports and pull requests are welcome:

- Open an issue if something is confusing, missing or broken.
- Keep the code simple and readable — someone who wants to learn how languages work should be able to read `bibo/` from top to bottom.
- Run `python -m unittest` before sending a change, and add a test for new features.

### Publishing your own copy on GitHub

```bash
git remote add origin https://github.com/<your-username>/bibo.git
git push -u origin main
```

## License

MIT — see [LICENSE](LICENSE).
