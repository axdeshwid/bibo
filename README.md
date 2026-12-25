# Bibo 🐣

**English** | [Türkçe](README.tr.md)

**Bibo** is a small, beginner-friendly programming language written from scratch in Python — lexer, parser, interpreter and all. It has a clean, familiar syntax, zero dependencies and error messages that actually explain what went wrong.

The goal is to grow Bibo in the open, step by step, into a real general-purpose language that anyone can learn from, use and build with.

> **Current version: v0.1.0** — the first working release.

## Features (v0.1.0)

- **Variables** and `//` comments
- **Values:** numbers, strings, booleans (`true`, `false`) and `null`
- **Operators:** `+ - * / %`, comparisons (`== != < <= > >=`) and logic (`and`, `or`, `not`)
- **Conditionals:** `if`, `else if`, `else` with `{ ... }` blocks
- **Loops:** `while`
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

```bibo
name = "Bibo"
year = 2026
pi = 3.14
is_fun = true
nothing = null

year = year + 1       // variables can be reassigned
```

Variable names may contain letters, digits and underscores, and cannot start with a digit or be a keyword. Unicode letters work too: `yaş = 16` is a valid variable name.

Built-in functions are ordinary variables under the hood: assigning to one replaces it. In other words, avoid using names like `print` or `len` for your own variables.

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
- `==` compares values; values of different types are never equal (`1 == "1"` is `false`, `1 == true` is `false`).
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

Bibo v0.1 has no `break`, `continue` or `for` yet — see the roadmap.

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
Bibo 0.1.0 - interactive shell
Press Ctrl+D (on Windows: Ctrl+Z, then Enter) to exit.
Try: print("Hello!")   or   2 + 3 * 4
Tip: keep 'else' on the same line as '}':  } else {
bibo> x = 10
bibo> x * 2 + 1
21
bibo> while x > 8 {
  ...     print(x)
  ...     x = x - 1
  ... }
10
9
bibo>
```

In the REPL, keep the opening `{` on the same line as `if` / `while` and write `} else {` on one line. In `.bibo` files you are free to format braces across lines.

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

### Current limitations (v0.1.0)

- No user-defined functions yet (`fn name(a, b) { ... return ... }` is coming in v0.2).
- No lists, no `for ... in` loops, no `break` / `continue`.
- No modules or standard library yet.
- A single global scope; blocks do not create new scopes.
- Strings cannot span multiple lines.
- Assignment is a statement: `x = y = 1` does not work, and `=` is not allowed inside expressions (`if (x = 5)` is an error; use `==`).
- Numbers always use a dot: write `3.14`, not `3,14`.
- Programs run in one file; there is no `import` yet.

## Examples

| File | What it shows |
|---|---|
| [`examples/hello.bibo`](examples/hello.bibo) | Variables, strings and `print` |
| [`examples/factorial.bibo`](examples/factorial.bibo) | A `while` loop that computes 5! = 120 |
| [`examples/even_or_odd.bibo`](examples/even_or_odd.bibo) | `input`, `num`, `%` and `if` / `else` |
| [`examples/star_triangle.bibo`](examples/star_triangle.bibo) | Nested loops and building a string |
| [`examples/sum_1_to_10.bibo`](examples/sum_1_to_10.bibo) | Accumulator pattern, sums 1..10 |
| [`examples/fizzbuzz.bibo`](examples/fizzbuzz.bibo) | `else if` chains with the classic FizzBuzz |

```bash
python -m bibo examples/fizzbuzz.bibo
```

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
│   ├── interpreter.py   # AST -> running program, built-in functions
│   ├── repl.py          # interactive shell
│   └── errors.py        # error classes and pretty formatting
├── examples/            # sample Bibo programs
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
2. **Parser** (`parser.py`) arranges those pieces into a tree (the AST) following the grammar of the language. The tree carries the meaning: "assign this value to that variable", "repeat this block while the condition is true".
3. **Interpreter** (`interpreter.py`) walks the tree and does what each node says: `print(...)` writes to the screen, `while` keeps running its body as long as the condition is `true`, `+` adds two numbers or joins two strings.
4. If anything goes wrong at any stage, `errors.py` reports it in plain English with the file, line, column and a `^` pointing at the exact character.

## Roadmap

| Version | Goal | Status |
|---|---|---|
| **v0.1.0** | Core language: variables, expressions, `if` / `else if` / `else`, `while`, built-ins, REPL, tests, docs | ✅ Done |
| **v0.2.0** | Functions and control flow: `fn name(a, b) { ... return ... }`, local scopes, recursion, `break`, `continue` | 🔜 Next |
| **v0.3.0** | Lists and iteration: `[1, 2, 3]`, indexing, `for x in list { ... }`, list built-ins, string indexing | Planned |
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
