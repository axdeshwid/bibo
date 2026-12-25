# Bibo

**English** | [Türkçe](README.tr.md)

Bibo is a small programming language written from scratch in Python. I started it to learn how programming languages work, and I am growing it in public one version at a time.

The implementation is about 1,650 lines of Python 3.10+ with no dependencies: a lexer, a parser, a tree-walking interpreter, a REPL and 212 tests.

**Current version: v0.2.0** (functions, closures, recursion, `break` and `continue`). Changes for each release are listed in [CHANGELOG.md](CHANGELOG.md).

## About this project

I am building Bibo to learn how languages are made, so the code is kept small enough to read from start to finish. A few choices follow from that goal:

- The interpreter is nine small Python files with plain code and no parser generator.
- Conditions must be `true` or `false`. Writing `"age: " + 5` gives an error with a hint instead of a silent conversion.
- Errors show the file, line, column, the source line and the exact character.
- Every release includes tests, examples and a benchmark, and the numbers in the docs are the ones that were measured.

Bibo is not the fastest language, and it does not introduce a new programming paradigm. If you need speed or a large ecosystem today, Python, JavaScript or Rust are better tools. Bibo is meant for learning, small scripts and anyone curious about how an interpreter works.

## What is in v0.2.0

- Variables and `//` comments
- Numbers, strings, booleans (`true`, `false`) and `null`
- Operators: `+ - * / %`, comparisons (`== != < <= > >=`), `and`, `or`, `not`
- `if`, `else if`, `else` with `{ ... }` blocks
- `while` loops with `break` and `continue`
- Functions: `fn name(a, b) { ... return ... }`, first-class values, recursion, closures, local scopes
- Built-in functions: `print`, `input`, `len`, `type`, `str`, `num`
- An interactive shell (REPL)
- Error messages with file, line, column and a `^` pointer

## Quick start

Requires Python 3.10 or newer. There is nothing to install with pip.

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

On Windows, if `python` is not on your PATH, try `py -m bibo ...`.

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

### Functions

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

Built-in functions and functions defined with `fn` are ordinary variables. Defining `fn len(x) { ... }` or assigning to `len` replaces the built-in. Avoid names like `print` or `len` for your own variables unless you mean to replace them.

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

Notes:

- `not x == 5` means `not (x == 5)`, and `x + 1 == 6` means `(x + 1) == 6`.
- `and` and `or` are short-circuiting: `false and (1 / 0 == 0)` is simply `false`, and the right side is never evaluated.
- `and`, `or`, `not` and conditions need real booleans (`true` or `false`). Numbers are not automatically truthy.
- `==` compares values. Values of different types are never equal (`1 == "1"` is `false`, `1 == true` is `false`). Functions are equal only when they are the same function.
- `+` needs two numbers or two strings. `"age: " + 5` is an error; use `"age: " + str(5)` instead.
- `/` produces a decimal result when needed: `10 / 4` is `2.5`, and `6 / 2` is shown as `3`.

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
- Braces may be on their own line in files, but `} else {` on one line is the usual style.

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

print(apply_twice(double, 5))   // 20

alias = double
print(alias(7))                 // 14
```

- A function can call itself:

```bibo
fn factorial(n) {
    if n <= 1 {
        return 1
    }
    return n * factorial(n - 1)
}

print(factorial(5))   // 120
```

- Calling a function with the wrong number of arguments is a runtime error: `Function 'add' expects 2 arguments, but got 1.`
- Recursion depth is limited to roughly 150-200 calls because Bibo runs on Python. Deeper recursion gives `RuntimeError: Maximum recursion depth exceeded...` instead of crashing.

### Scopes and closures

1. There is one global scope and one local scope per function call. Blocks (`if`, `while`) do not create new scopes.
2. A function can read variables from the scope where it was defined and from every scope outside it, up to the global scope.
3. Assignment (`x = ...`) inside a function creates or updates a local variable of that call. It never changes an outer variable.

```bibo
x = 1

fn change() {
    x = 2        // a new local x
    print(x)     // 2
}

change()
print(x)         // 1
```

To change a value outside the function, return the new value and assign it outside:

```bibo
count = 1

fn increased(n) {
    return n + 1
}

count = increased(count)
print(count)   // 2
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

print(add_five(3))   // 8
print(add_ten(3))    // 13
```

Each call to `make_adder` creates its own `amount`, so `add_five` and `add_ten` stay independent. There is no `global` or `nonlocal` keyword yet.

### Built-in functions

| Function | What it does | Example |
|---|---|---|
| `print(...)` | Prints values separated by spaces, then a newline | `print("x =", 5)` |
| `input(prompt?)` | Reads one line from the user and returns it as a string | `name = input("Name: ")` |
| `len(text)` | Number of characters in a string | `len("Bibo")` -> `4` |
| `type(value)` | Type name: `"number"`, `"string"`, `"bool"`, `"null"`, `"function"` | `type(3)` -> `"number"` |
| `str(value)` | Converts a value to a string | `str(42)` -> `"42"` |
| `num(value)` | Converts a string (or number) to a number | `num("3.14")` -> `3.14` |

### The interactive shell (REPL)

Run `python -m bibo` with no arguments to open the REPL. It runs each line as you type it and prints expression results:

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

In the REPL, keep the opening `{` on the same line as `if`, `while` or `fn`, and write `} else {` on one line. In `.bibo` files you can format braces across lines.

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

### Limitations (v0.2.0)

- No lists, `for ... in` loops or `switch` statements yet.
- No default parameters, keyword arguments or anonymous functions.
- Calling the result of a call directly (`make_adder(5)(3)`) is not supported. Assign it to a variable first.
- No `global` or `nonlocal`: a function cannot assign to an outer variable. Return the new value instead.
- No modules, `import` or standard library yet.
- Strings cannot span multiple lines.
- Assignment is a statement, so `x = y = 1` does not work and `=` cannot appear inside an expression.
- Numbers use a dot as the decimal separator: `3.14`, not `3,14`.
- Recursion is limited to roughly 150-200 calls.
- A program is a single file.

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

```bash
python -m bibo examples/recursion.bibo
```

## Performance

The script [`benchmarks/run_benchmarks.py`](benchmarks/run_benchmarks.py) runs the same two programs in Bibo and in CPython. Results below are from a Windows machine with Python 3.11.6, best of 3 runs, process startup included:

| Benchmark | Bibo v0.2.0 | CPython 3.11 | Ratio |
|---|---|---|---|
| Recursive `fib(25)` (242,785 calls) | 3.125 s | 0.076 s | ~41x slower |
| `while` loop, 200,000 iterations | 1.660 s | 0.089 s | ~19x slower |

Bibo v0.2 is a tree-walking interpreter written in Python. Each operator, condition and function call walks Python objects, while CPython executes bytecode compiled to C. On pure computation like these benchmarks, Bibo is 19 to 41 times slower than CPython.

Bibo is fine for learning and small scripts that spend most of their time waiting for input. It is not suitable for heavy number crunching yet. Version 1.0.0 is planned to replace the tree-walking interpreter with a bytecode compiler and a small stack VM, with a target of being 5 to 10 times faster than v0.2. The numbers in [`benchmarks/README.md`](benchmarks/README.md) will be re-measured after each release.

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
│   └── errors.py        # error classes and error formatting
├── examples/            # sample Bibo programs
├── benchmarks/          # speed comparisons against CPython
├── tests/               # automated tests (unittest)
├── docs/github/         # drafts for repository settings, releases and posts
├── CHANGELOG.md         # what changed in each version
├── README.md            # this file (English)
├── README.tr.md         # Turkish translation
├── LICENSE              # MIT
└── .gitignore
```

## How Bibo works

Source code passes through four stages:

```text
file.bibo -> [Lexer] -> tokens -> [Parser] -> AST -> [Interpreter] -> output
```

1. The lexer (`lexer.py`) splits the text into tokens: numbers, strings, names, operators, keywords and newlines. `age = 18` becomes `IDENT("age")`, `OP("=")`, `NUMBER(18)`, `NEWLINE`.
2. The parser (`parser.py`) builds a tree called the AST from the tokens, using the grammar at the top of the file. Each node represents one action, such as assigning a value, defining a function or running a loop.
3. The interpreter (`interpreter.py`) walks the tree. Assignments write to the current scope, `fn` creates a function value that remembers the scope where it was defined, and each function call gets a fresh local scope. `return`, `break` and `continue` are implemented with small internal exceptions that are caught by the nearest function call or loop.
4. When something goes wrong, the lexer, parser or interpreter raises a `BiboSyntaxError` or `BiboRuntimeError`. `errors.py` formats it with the file, line, column, source line and a `^` under the offending character.

## Testing

From the project root:

```bash
python -m unittest                                    # all 212 tests, about 6 seconds
python -m unittest tests.test_bibo.TestFunctions -v   # only the function tests
python -m bibo examples/recursion.bibo                # run one example
python -m bibo                                        # start the REPL
python benchmarks/run_benchmarks.py                   # compare speed with CPython
```

The tests check arithmetic, strings, variables, logic, `if` / `else if`, `while`, functions, closures, scopes, `break` / `continue`, built-ins, syntax errors, runtime errors, the REPL, every example file, the benchmark outputs and the command line.

## Roadmap

| Version | Goal | Status |
|---|---|---|
| **v0.1.0** | Core language: variables, expressions, `if` / `else if` / `else`, `while`, built-ins, REPL, tests, docs | Done |
| **v0.2.0** | Functions and control flow: `fn`, `return`, local scopes, closures, recursion, `break`, `continue` | Done |
| **v0.3.0** | Lists and iteration: `[1, 2, 3]`, indexing, `for x in list { ... }`, list built-ins, string indexing | Next |
| **v0.4.0** | Data and modules: maps, more string functions, `import`, standard library | Planned |
| **v0.5.0** | Tooling: packaging (`pip install`), a `bibo` command, editor syntax highlighting, web playground | Planned |
| **v1.0.0** | Bytecode virtual machine for speed, complete documentation, stable language | Long-term goal |

## Contributing

Bug reports, questions and pull requests are welcome. If you want to send a change:

- Run `python -m unittest` first, and add a test for new behavior.
- Keep the code simple. The files in `bibo/` are meant to be readable from top to bottom.
- Describe what you changed and how you tested it in your own words.

### Publishing your own copy on GitHub

```bash
git remote add origin https://github.com/<your-username>/bibo.git
git push -u origin main
```

## License

MIT. See [LICENSE](LICENSE).
