# Bibo language guide

This is the complete Bibo language guide: values, operators, loops, lists, maps, sets, strings, functions, closures, modules, the standard library, web apps, the REPL, errors and current limits. For a short tour start with [getting-started.md](getting-started.md); for the Turkish edition see [tr/dil-rehberi.md](tr/dil-rehberi.md).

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
| Map | `{"name": "Sam", "age": 18}`, `{}` | `"map"` |
| Set | `{1, 2, 3}`, `set()` | `"set"` |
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
| 1 | `( ... )`, `name(...)`, `value[index]`, `value[start:end:step]`, `module.member` | grouping, function calls, indexing, slicing, member access |
| 2 | `**` | power (right-associative: `2 ** 3 ** 2` is `2 ** 9`) |
| 3 | `-x`, `~x` | unary minus, bitwise not |
| 4 | `*`, `/`, `%` | multiplication, division, modulo |
| 5 | `+`, `-` | addition, subtraction (`+` also joins text and lists) |
| 6 | `<<`, `>>` | bit shifts |
| 7 | `&` | bitwise and, or set intersection |
| 8 | `^` | bitwise xor, or set symmetric difference |
| 9 | `|` | bitwise or, or set union |
| 10 | `<`, `<=`, `>`, `>=`, `==`, `!=`, `in`, `not in` | comparisons, which can be chained |
| 11 | `not` | logical not |
| 12 | `and` | logical and (short-circuits) |
| 13 | `or` | logical or (short-circuits) |
| 14 | `=`, `+=`, `-=`, `*=`, `/=`, `%=`, `**=`, `&=`, `|=`, `^=`, `<<=`, `>>=` | assignment (a statement, not an expression) |

Notes:

- `not x == 5` means `not (x == 5)`, and `x + 1 == 6` means `(x + 1) == 6`.
- **Power:** `2 ** 10` is `1024`. `**` binds tighter than unary minus, so `-2 ** 2` is `-4` while `(-2) ** 2` is `4`. A negative exponent gives a decimal result (`2 ** -1` is `0.5`). `(-1) ** 0.5` is an error because the result is not a real number.
- `//` starts a comment in Bibo (`7 // 2` is just a comment line). For whole-number division rounded down, use `math.idiv(7, 2)`.
- **Chained comparisons:** `0 <= x < 10` means `0 <= x and x < 10`, but `x` is evaluated only once. Later operands are only evaluated while the comparisons so far are true. Any comparison can be chained, including `in` and `not in`: `0 < count in [1, 2, 3]`.
- **`in` and `not in`:** `2 in [1, 2, 3]` checks list items with the same equality rules as `==`; `"bi" in "bibo"` checks a piece of text (the left side must be a string); `"name" in user` checks map keys; `2 in {1, 2}` checks set items. The right side can be a list, string, map, set or lazy range.
- **Augmented assignment:** `total += 1` is short for `total = total + 1`. `-=`, `*=`, `/=`, `%=`, `**=` and the bitwise forms `&=`, `|=`, `^=`, `<<=`, `>>=` work the same way, on variables and on list or map elements (`items[0] += 5`, `user["age"] += 1`). For an element, the list or map and the index are evaluated only once. `items += [4]` creates a new list (like `items = items + [4]`), so other variables that point to the old list do not change.
- In the development tree after v2.11.0, `x **= 3` computes `x = x ** 3`. For `items[i] **= 2`, the target and index are evaluated once. A failed power operation skips the store.
- `and` and `or` are short-circuiting and return one of their operands, like in Python: `print(0 or 5)` prints `5`, and `print("a" and 2)` prints `2`. The right side is only evaluated when it is needed. `not` always returns `true` or `false`.
- Any value can be used as a condition. `false`, `null`, `0`, `0.0`, `""`, `[]`, `{}` and `set()` are false; every other value is true. So `if items { ... }` runs when the list is not empty, and `if user { ... }` runs when the map has keys.
- `==` compares values. Values of different types are never equal (`1 == "1"` is `false`, `1 == true` is `false`). Lists are equal when they have the same items in the same order. Maps are equal when they have the same keys and equal values, in any order. Sets are equal when they hold the same items, in any order. Functions are equal only when they are the same function.
- `+` adds two numbers or joins two lists into a new list: `[1, 2] + [3]` is `[1, 2, 3]`. If either side is a string, `+` joins both sides as text: `"age: " + 5` is `"age: 5"`, and `[1, 2] + " end"` is `"[1, 2] end"`. Other combinations are errors that list what works. Maps do not have a `+` operator.
- `*` multiplies two numbers. It also repeats a string or a list with a whole number on either side: `"ab" * 3` and `3 * "ab"` are `"ababab"`, and `[0] * 3` is `[0, 0, 0]`. `1.5` or `0.5` repetitions are errors, but `2.0` works.
- `-`, `/` and `%` only work with numbers, except that `-` on two sets is set difference.
- **Bitwise operators:** `&`, `|`, `^`, `~`, `<<` and `>>` work on whole numbers only; booleans and decimals give an error. Negative numbers use two's-complement rules, so `-7 >> 1` is `-4` and `~x` is `-(x + 1)`. A shift by a negative number is an error. On two sets, `&`, `|` and `^` are intersection, union and symmetric difference.
- Lists and maps can be compared with `==` and `!=`, but not with `<`, `>`, `<=` or `>=`.
- `/` produces a decimal result when needed: `10 / 4` is `2.5`, and `6 / 2` is shown as `3`.

### Printing and input

```bibo
print("Hello", "Bibo", 3)      # Hello Bibo 3
print()                        # prints an empty line

name = "Sam"
print(f"Hello, {name}!")       # Hello, Sam!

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
- A line that ends with an operator (`+ - * / % ** == != < <= > >= += -= *= /= %= in`) or with `and`, `or`, `not`, `else`, `elif` or `if` continues on the next line.
- Inside `( )`, `[ ]` and map literals (`{ ... }` with keys and colons), newlines are ignored, so calls, lists and maps can be split freely.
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

Slices take a part of a list without changing the original:

```bibo
numbers = [10, 20, 30, 40, 50]
print(numbers[1:4])     # [20, 30, 40]
print(numbers[:2])      # [10, 20]
print(numbers[3:])      # [40, 50]
print(numbers[-2:])     # [40, 50]
print(numbers[:])       # a copy of the whole list
```

A slice is `start:end` or `start:end:step`; `start` is included and `end` is not. Negative positions count from the end, negative steps go backwards (`numbers[::-1]` is the reversed list) and positions outside the list are clamped instead of giving an error. A step of `0` is an error, and you cannot assign to a slice (`numbers[1:2] = [9]` is a syntax error). `lists.slice(numbers, start, end)` returns the same slice without a step as a function call.

`in` checks whether a list contains a value, using the same equality rules as `==`: `2 in [1, 2, 3]` is `true`. If both lengths match, `a, b = [1, 2]` unpacks a list into variables. `items[0] += 5` updates one item, and `items += [4]` is the same as `items = items + [4]`, which creates a new list.

### Maps

A map stores values under string keys. Write one with braces and colons:

```bibo
user = {"name": "Sam", "age": 18}
empty = {}
print(user["name"])           # Sam
print(len(user), type(user))  # 2 map

user["age"] = 19              # change a value
user["city"] = "Paris"        # add a new key
print(user)                   # {"name": "Sam", "age": 19, "city": "Paris"}
```

- Keys must be strings. `user[1]` and `{1: "one"}` give a runtime error: `Map keys must be strings, but got a number.`
- Reading a key that is not in the map gives `Key 'city' was not found in the map.` Use `maps.get(map, key, default)` when a missing key is normal.
- `in` checks keys: `"name" in user` is `true`.
- `for key in user { ... }` visits the keys in insertion order (the order in which they were first added). Changing a value keeps its position; adding a new key adds it at the end.
- `print` shows maps with quoted keys: `{"name": "Sam", "age": 19}`. Lists and maps can be nested freely: `user["tags"][0]` works when the value under `"tags"` is a list.
- Maps are shared by reference, like lists: assigning a map to another variable does not copy it. `==` compares maps by their keys and values, ignoring order; `1` and `true` are still different values.
- An empty map `{}` counts as false in conditions, just like `[]` and `""`.
- Map literals can span several lines (`{` then one `"key": value,` per line, then `}`), and a trailing comma is allowed.

The `maps` module has helpers for maps:

```bibo
import maps

user = {"name": "Sam", "age": 18}
print(maps.keys(user))                   # ["name", "age"]
print(maps.values(user))                 # ["Sam", 18]
print(maps.items(user))                  # [["name", "Sam"], ["age", 18]]
print(maps.get(user, "city", "unknown")) # unknown
print(maps.remove(user, "age"))          # 18
print(user)                              # {"name": "Sam"}
```

`maps.items` returns a list of `[key, value]` lists, because Bibo has no tuples. `maps.remove` changes the map and returns the removed value; removing a missing key is an error.

### Sets

A set is a collection with no duplicate values. Write it with braces and commas; `{}` stays an empty map, so use `set()` for an empty set. A set keeps the order in which values were first added when you print it or loop over it:

```bibo
s = {1, 2, 3, 2, 1}
print(s)                 # {1, 2, 3}
print(len(s), type(s))   # 3 set
print(2 in s, 5 in s)    # true false
empty = set()            # empty set
```

Sets hold numbers, text, booleans and null. Lists, maps and other sets cannot be items and give a clear error. `1` and `1.0` are the same item, while `true` and `1` are different, following Bibo's equality rules. `add(set, value)`, `remove(set, value)` (an error when the value is missing) and `discard(set, value)` change a set in place:

```bibo
s = {1, 2}
add(s, 3)                # {1, 2, 3}
remove(s, 1)             # {2, 3}
discard(s, 9)            # no error when it is missing

a = {1, 2}
b = {2, 3}
print(a | b, a & b, a - b, a ^ b)   # {1, 2, 3} {2} {1} {1, 3}
print(a == {2, 1}, a == [1, 2])     # true false
print(set([1, 2, 2, 3]), set("aba"))  # {1, 2, 3} {"a", "b"}
```

`|` is union, `&` is intersection, `-` is difference and `^` is symmetric difference; the same symbols work as bitwise operators on whole numbers. `for x in s { ... }`, `len(s)`, `x in s`, `set(s)` and equality all work as expected. An empty set is false in a condition. Sets are shown as `set()` when empty and as `{1, 2}` otherwise, with text quoted inside them. JSON cannot store sets: convert one to a list before calling `json.stringify`, or build a list with `for x in s { append(items, x) }`.

### for loops

`for` runs a block once for every item of a list, every character of a string, or every key of a map:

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

user = {"name": "Sam", "age": 18}
for key in user {
    print(key, user[key])   # name Sam / age 18
}
```

- `range(stop)` gives `0` up to but not including `stop`. `range(start, stop)` and `range(start, stop, step)` work like in Python.
- In a `for` loop, `range(...)` is lazy: `for n in range(10000000)` iterates over the numbers without building a list first. Used as a value (`numbers = range(3)`), `range` still returns a normal list. If you assign a function of your own to `range`, `for` uses yours.
- `break` and `continue` work the same way as in `while` loops, also inside `try` blocks.
- The loop variable is an ordinary variable in the current scope. After the loop it keeps the last value it had.
- `for` accepts a list, a string or a map. Other values give a `RuntimeError`.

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

Escape sequences inside strings: `\n` (newline), `\t` (tab), `\r`, `\\`, `\"` and `\'`. Strings can be indexed and sliced like lists: `"bibo"[0]` is `"b"` and `"bibo"[1:3]` is `"ib"`. `in` checks whether a piece of text appears in a string: `"bi" in "bibo"` is `true`. Index assignment does not work on strings.

A string can be written on several lines with triple quotes, `"""..."""` or `'''...'''`. Normal single-quoted and double-quoted strings cannot span lines.

```bibo
message = """Hello,
Bibo!"""
print(message)
```

An f-string starts with `f` before the quote. Anything inside `{ ... }` is evaluated and inserted as text; `{{` and `}}` produce literal braces:

```bibo
name = "Sam"
items = [1, 2, 3]
print(f"{name} has {len(items)} items: {items[0] + items[1]}")  # Sam has 3 items: 3
print(f"{{ {name} }}")                                         # { Sam }
```

The expression inside `{ ... }` can be any expression, including a map lookup: `f"{user['name']}"`. A plain string `"{name}"` without the `f` prefix is not changed. Triple-quoted f-strings (`f"""..."""`) work too.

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

- Parameters can have default values. Defaults must be at the end of the parameter list:

```bibo
fn greet(name, greeting = "Hello") {
    return greeting + ", " + name
}
print(greet("Sam"))          # Hello, Sam
print(greet("Sam", "Hi"))    # Hi, Sam
```

  The default expression is evaluated once, when the function is defined (not on every call). Too few or too many arguments give errors such as `Function 'greet' expects at least 1 argument, but got 0.` or `Function 'greet' expects at most 2 arguments, but got 3.`
- A function returns one value. To return several values, return a list and unpack it:

```bibo
import lists
fn min_max(items) {
    return [lists.min(items), lists.max(items)]
}
low, high = min_max([4, 9, 2])
print(low, high)   # 2 9
```

  `a, b = list` works with any list that has exactly as many items as there are variables (`a, b, c = [1, 2, 3]`). The right side can be any expression, and `a, b = [b, a]` swaps two variables. Unpacking something that is not a list, or a list of the wrong length, gives a runtime error.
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

- `import name` loads a module and binds it to `name`. A dotted name such as `import pkg.mathx` loads `pkg/mathx.bibo` (or `pkg/mathx/__init__.bibo`) and binds its last segment, here `mathx`.
- `import name as alias` uses another name. `import a, b` loads several modules in one line.
- `from name import member` copies one public member into a variable. `from name import member as alias` renames it. `from name import *` is not supported.
- `module.member` reads a member, which can be a function or a value such as `math.pi`. Only modules have members: `x.y` on a number is a runtime error. Assigning to a member (`math.pi = 3`) is a syntax error.
- A module is a value with type `"module"`. `print(math)` shows `<module math>`. Importing the same module again returns the same module and does not run the file a second time, so names and lists inside the module keep their values.
- Names that start with `_` are private. `text._lowercase` and `from text import _lowercase` give an error. This applies to the standard library too.
- Bibo looks in the standard library (`bibo/lib/`) first, then for `name.bibo`, `name/__init__.bibo` or the package file `pkg/mod.bibo` in the program folder. Standard library names (`files`, `json`, `lists`, `maps`, `math`, `random`, `sqlite`, `text`, `time`, `web`) are reserved, so a local `math.bibo` cannot replace the real `math`. If a module is missing, the error lists the standard library names.
- Modules can import other modules. Circular imports are not allowed: if `a` imports `b` and `b` imports `a`, the program stops with `Circular import: a -> b -> a.`
- An `import` inside a function is local to that function call, like any other assignment. The name is not visible outside, and reading it before the `import` line gives `Variable '...' is not defined yet.`
- When code inside a module fails, the error shows the module's own file, line and source line.
- Package folders work without configuration: `pkg/__init__.bibo` is the package module, and `import pkg.mod` or `from pkg.mod import name` loads `pkg/mod.bibo` (or `pkg/mod/__init__.bibo`). Use `import pkg.mod as alias` for another binding name.
- A local module can define its own function with a built-in name; for example `files` defines `append(path, text)` and `read(path)`.

The [standard library](stdlib.md) has 20 modules. The table lists selected members. See [Web apps](#web-apps) for web and SQLite examples.

| Module | Selected members |
|---|---|
| [`csv`](stdlib.md#csv) | `parse`, `stringify`, `each_row` |
| [`files`](stdlib.md#files) | `read`, `write`, `append`, `read_bytes`, `remove`, `each_line`, `size`, `read_lines` |
| [`game`](stdlib.md#game) | `clamp`, `lerp`, `vec2`, `vec2_add`, `move_towards`, `reflect`, `intersection`, `vec2_rotate` |
| [`gui`](stdlib.md#gui) | `available`, `window`, `hide`, `show`, `clear`, `set_items`, `select_item`, `set_coords` |
| [`json`](stdlib.md#json) | `parse`, `stringify`, `pretty`, `each_line`, `read`, `write` |
| [`lists`](stdlib.md#lists) | `sum`, `min`, `max`, `contains`, `find`, `any`, `all`, `partition` |
| [`maps`](stdlib.md#maps) | `keys`, `values`, `items`, `get`, `remove`, `merge`, `from_items`, `pick` |
| [`math`](stdlib.md#math) | `pi`, `e`, `power`, `idiv`, `sqrt`, `hypot`, `is_close` |
| [`media`](stdlib.md#media) | `ffmpeg_path`, `available`, `wav_write`, `wav_info`, `transcode`, `thumbnail`, `extract_audio`, `wav_channel` |
| [`native`](stdlib.md#native) | `load`, `function`, `call`, `struct`, `errno`, `set_errno`, `release`, `with_buffer` |
| [`net`](stdlib.md#net) | `tcp_listen`, `tcp_accept`, `tcp_connect`, `local_port`, `udp_socket`, `udp_send`, `udp_recv`, `recv_exact` |
| [`numeric`](stdlib.md#numeric) | `backend`, `backends`, `available`, `array`, `softmax`, `gradient_step`, `release`, `squared_distance` |
| [`paths`](stdlib.md#paths) | `join`, `normalize`, `name`, `parent`, `extension`, `stem`, `is_absolute` |
| [`process`](stdlib.md#process) | `run`, `start`, `wait`, `poll`, `pid`, `release`, `which`, `checked` |
| [`py`](stdlib.md#py) | `load`, `available`, `attr`, `set_attr`, `describe`, `bytes`, `tuple`, `call_module` |
| [`random`](stdlib.md#random) | `seed`, `random`, `randint`, `choice`, `shuffle`, `sample`, `uniform` |
| [`sqlite`](stdlib.md#sqlite) | `open`, `execute`, `execute_many`, `query`, `last_id`, `close`, `each_row`, `query_one` |
| [`text`](stdlib.md#text) | `upper`, `lower`, `capitalize`, `trim_left`, `pad_right`, `lines`, `casefold`, `normalize` |
| [`time`](stdlib.md#time) | `timestamp`, `today`, `now`, `clock`, `sleep`, `utc_iso`, `parse_iso` |
| [`web`](stdlib.md#web) | `html`, `text`, `json`, `json_parse`, `fetch`, `get`, `post`, `problem` |

`json.parse(text)` reads JSON into maps, lists, numbers, strings, booleans and null; `json.stringify(value)` turns Bibo values into JSON text; `json.stringify(value, true)` and `json.pretty(value)` indent it with two spaces. Sets and functions cannot be stored in JSON. `time.timestamp()` is seconds since 1970 as a decimal number, `time.today()` is `YYYY-MM-DD`, `time.now()` is a map with `date`, `time`, `year`, `month`, `day`, `hour`, `minute` and `second`, `time.clock()` is a monotonic timer in seconds and `time.sleep(seconds)` pauses the program.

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
| `idiv(a, b)` | Whole-number division rounded down: `idiv(7, 2)` is `3`, `idiv(-7, 2)` is `-4`. Use this for floor division because `//` starts a comment |

```bibo
import math
print(math.sqrt(2))          # 1.414213563373095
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
| `slice(s, start, end)` | The part of `s` from `start` up to (not including) `end`; negative positions count from the end |
| `count(s, part)` | How many times `part` appears in `s` without overlapping (`count("aaaa", "aa")` is `2`); `part` cannot be empty |
| `title(s)` | Uppercase the first ASCII letter of every word and lowercase the other ASCII letters; digits stay inside a word |
| `pad_left(s, width, fill)`, `pad_right(s, width, fill)` | Add `fill` characters (one character) on the left or right until `s` is `width` characters long |
| `lines(s)` | Split `s` at newlines into a list without the newline characters; a trailing newline does not add an empty last line, and a `\r` before a newline is removed |

```bibo
import text
print(text.upper("Bibo"))                # BIBO
print(text.trim("  hi  "))               # hi
print(text.split("a,b,c", ","))          # ["a", "b", "c"]
print(text.join(["a", "b", "c"], " | ")) # a | b | c
print(text.count("banana", "an"))         # 2
print(text.title("hello world"))          # Hello World
print("[" + text.pad_left("7", 3, "0") + "]")  # [007]
print(text.lines("a\nb\n"))              # ["a", "b"]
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
| `sort(items)` | A new list in ascending order. The development version uses stable natural merge sort and preserves the input. Works on all numbers or all strings |
| `unique(items)` | A new list with each value once, in the order of first appearance |
| `map(items, func)` | A new list with `func(item)` for every item |
| `filter(items, func)` | A new list with the items for which `func(item)` is true |
| `reduce(items, func, start)` | Combine the items from left to right with `func(acc, item)`, beginning with `start` |
| `zip(a, b)` | Pairs from two lists as `[a_item, b_item]` lists, up to the shorter length |

```bibo
import lists
numbers = [7, 2, 9, 2, 4]
print(lists.sum(numbers))          # 24
print(lists.sort(numbers))         # [2, 2, 4, 7, 9]
print(lists.unique(numbers))       # [7, 2, 9, 4]
print(lists.slice(numbers, 1, 3))  # [2, 9]
print(lists.slice(numbers, -2, len(numbers)))  # [2, 4]
print(numbers)                     # [7, 2, 9, 2, 4]

fn double(x) { return x * 2 }
fn add(a, b) { return a + b }
fn is_even(x) { return x % 2 == 0 }
print(lists.map([1, 2, 3], double))    # [2, 4, 6]
print(lists.filter(numbers, is_even))  # [2, 2, 4]
print(lists.reduce(numbers, add, 0))   # 24
print(lists.zip([1, 2], ["a", "b"]))   # [[1, "a"], [2, "b"]]
```

#### maps

| Function | What it does |
|---|---|
| `keys(map)` | A list of the keys, in insertion order |
| `values(map)` | A list of the values, in insertion order |
| `items(map)` | A list of `[key, value]` lists, in insertion order |
| `get(map, key, default)` | The value for `key`, or `default` when the key is not in the map |
| `remove(map, key)` | Remove `key` from the map and return its value; a missing key gives an error |

#### files

`files` reads and writes UTF-8 text (`read`, `write`, `append`) and raw binary data as lists of byte values 0-255 (`read_bytes`, `write_bytes`, `append_bytes`). Relative paths are relative to the folder where you started the program.

| Function | What it does |
|---|---|
| `read(path)` | The whole file as a string. A missing file gives `File 'notes.txt' was not found.` |
| `write(path, text)` | Create the file or replace its contents with `text` |
| `append(path, text)` | Add `text` to the end of the file, creating it when it does not exist |
| `exists(path)` | `true` when the path exists |
| `is_file(path)` | `true` when the path is an existing file (not a folder) |
| `is_dir(path)` | `true` when the path is an existing folder (not a file) |
| `read_bytes(path)` | The whole file as a list of byte values (whole numbers 0-255) |
| `write_bytes(path, data)` | Create or replace the file with a list of byte values (0-255) |
| `append_bytes(path, data)` | Add byte values (0-255) to the end of a file |

```bibo
import files

files.write("notes.txt", "hello\n")
files.append("notes.txt", "world\n")
print(files.read("notes.txt"))   # hello / world
print(files.exists("notes.txt")) # true
print(files.is_file("notes.txt"), files.is_dir("notes.txt")) # true false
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

### Web apps

`web` is a full standard library module for local websites and JSON APIs, using only Bibo and Python's standard library. There is nothing to install. The complete guide is in [`docs/web.md`](web.md).

The best example is [`examples/web/notes_site.bibo`](../examples/web/notes_site.bibo), a complete notebook website with templates, static CSS/JavaScript, SQLite storage, sessions, CSRF-protected forms, a body limit, flash messages, search, edit/delete, a JSON API and custom 404 and 403 pages:

```bash
bibo serve examples/web/notes_site.bibo 8080
```

Open `http://127.0.0.1:8080/`. Smaller examples are `examples/web/hello_site.bibo` and `examples/web/guestbook.bibo`.

A minimal app still looks like this:

```bibo
import web

fn home(req) {
    name = web.input(req, "name", "world")
    body = web.render("<h1>Hello, {{ name }}!</h1>", {"name": name})
    return web.html(web.page("Home", body))
}

fn greet(req) {
    return web.json({"message": "Hello, " + web.input(req, "name", "world") + "!"})
}

app = web.app({
    "GET /": home,
    "GET /greet": greet,
    "GET /users/{name}": home
})

web.serve(app, 8080)
```

| Area | Functions |
|---|---|
| Routing | `web.app`, `web.route`, `web.mount`, `web.static`, `{name}` params, `{path...}` wildcard |
| Requests | `web.input`, `web.upload`, `web.upload_text`, `web.save_upload`; `req` has `method`, `path`, `url`, `query`, `params`, `headers`, `cookies`, `body`, `form`, `json`, `files`, `client`, `session` |
| Responses | `web.html`, `web.text`, `web.json`, `web.redirect`, `web.cookie`, `web.delete_cookie` |
| Templates | `web.set_templates`, `web.render`, `web.render_file`, `web.page`; `{% if %}`, `{% for %}` with `{% else %}`, `{% include %}`, `{% extends %}` / `{% block %}`, filters |
| Sessions | `web.sessions`, `web.flash`, `web.flashes`; signed cookie id, JSON session files |
| Security | `web.max_body_size`, `web.csrf_token`, `web.csrf_field`, `web.check_csrf`, `web.password_hash`, `web.verify_password` |
| Middleware and errors | `web.before`, `web.after`, `web.on_error`, `web.log_requests` |
| Server and tests | `web.serve`, `web.handle` |
| Client | `web.fetch`, `web.get`, `web.post` |

Templates are Bibo's own safe style: `{{ value }}` is HTML-escaped by default, `{{ value | raw }}` opts out, and layouts use `{% extends %}` and `{% block %}` like this:

```html
{% extends "base.html" %}
{% block content %}
<h1>{{ title }}</h1>
{% for note in notes %}
    <article><a href="/notes/{{ note.id }}">{{ note.title }}</a></article>
{% else %}
    <p>No notes yet.</p>
{% endfor %}
{% endblock %}
```

Security helpers are small and opt-in. `web.max_body_size(app, 100000)` caps bodies and uploads (2 MB by default; `0` or `null` turns the limit off) and returns a `413` response for bigger requests. `web.csrf_field(req)` adds a hidden token to a form and `web.check_csrf(req)` checks the token from a form, a JSON body or the `X-CSRF-Token` header; both need `web.sessions(app)`. `web.password_hash(password)` and `web.verify_password(password, stored)` store and check passwords with PBKDF2-HMAC-SHA256 and a random salt.

```bibo
fn save(req) {
    if not web.check_csrf(req) {
        return web.text("That form expired.", 403)
    }
    return web.redirect("/")
}
```

The `sqlite` module gives web apps real storage without dependencies:

```bibo
import sqlite
db = sqlite.open("notes.db")
sqlite.execute(db, "CREATE TABLE IF NOT EXISTS notes (id INTEGER PRIMARY KEY, title TEXT)")
sqlite.execute(db, "INSERT INTO notes (title) VALUES (?)", ["Hello"])
print(sqlite.query(db, "SELECT id, title FROM notes"))   # [{"id": 1, "title": "Hello"}]
sqlite.close(db)
```

Bibo's web style is intentionally different from Python frameworks: no classes and no decorators, only route maps and ordinary functions. Errors inside a handler become a `500` response instead of stopping the server; without a custom 500 page the client sees only `500 - Internal server error`. The default server serializes requests. See the [web guide](web.md) for concurrency options. See [`comparisons.md`](comparisons.md) and [`comparisons/ease.md`](comparisons/ease.md) for side-by-side Python comparisons.

### Built-in functions

| Function | What it does | Example |
|---|---|---|
| `print(...)` | Prints values separated by spaces, then a newline | `print("x =", 5)` |
| `input(prompt?)` | Reads one line from the user and returns it as a string | `name = input("Name: ")` |
| `len(text_list_map_or_set)` | Number of characters in a string, items in a list, keys in a map or items in a set | `len("Bibo")` -> `4`, `len([1, 2])` -> `2`, `len({1, 2, 2})` -> `2` |
| `type(value)` | Type name: `"number"`, `"string"`, `"bool"`, `"null"`, `"list"`, `"map"`, `"set"`, `"function"`, `"module"` | `type(3)` -> `"number"`, `type(set())` -> `"set"` |
| `str(value)` | Converts a value to a string | `str(42)` -> `"42"` |
| `num(value)` | Converts a string (or number) to a number | `num("3.14")` -> `3.14` |
| `is_number(value)` | `true` when the value is a number or a string that `num` accepts | `is_number("3.5")` -> `true`, `is_number("abc")` -> `false` |
| `append(list, value)` | Adds a value to the end of a list (changes the list) | `append(items, 4)` |
| `pop(list)` | Removes and returns the last item of a list | `last = pop(items)` |
| `set()` / `set(list_or_string_or_set)` | An empty set or a new set of the given values | `set()`, `set([1, 2, 2])` |
| `add(set, value)` | Adds a value to a set (changes the set) | `add(tags, "new")` |
| `remove(set, value)` / `discard(set, value)` | Removes a value; `remove` errors when it is missing, `discard` does not | `remove(tags, "old")` |
| `range(stop)` / `range(start, stop)` / `range(start, stop, step)` | Returns a list of numbers. Inside a `for` loop, `range(...)` is iterated lazily | `range(1, 4)` -> `[1, 2, 3]` |
| `error(message)` | Stops the program and shows `message` as a runtime error | `error("Not allowed")` |
| `raise(value)` | Stops the program with `value` as the error message, or re-raises a caught error value; `raise value` is the statement form | `raise("Not allowed")` |
| `exit(code?)` | Stops the program at once with the given exit code (0 by default). `try` / `catch` does not catch it | `exit(1)` |
| `assert(condition, message?)` | Test helper: stops the current test when `condition` is false | `assert(total == 3)` |
| `assert_true(value, message?)` / `assert_false(value, message?)` | Test helpers for boolean expectations | `assert_true(ready)` |
| `assert_equal(actual, expected, message?)` / `assert_not_equal(actual, unexpected, message?)` | Test helpers that compare two Bibo values | `assert_equal(add(2, 3), 5)` |
| `test(name, function)` | Registers a named test for `bibo test` in a project test file | `test("addition", test_add)` |
| `fail(message?)` | Stops the current test as failed | `fail("not implemented")` |

`error(message)` is how the standard library reports bad arguments. You can call it in your own functions too; for example `if age < 0 { error("Age cannot be negative.") }` stops the program with that sentence, the file, the line and a `^` pointer.

`args` is a list of strings with the command-line arguments that follow the script name. `bibo greet.bibo Sam 18` gives `args == ["Sam", "18"]`. It is empty when no arguments are passed and in the REPL.

### The interactive shell (REPL)

Run `bibo` (or `python -m bibo` in the source folder) with no arguments, or run `bibo repl` explicitly, to open the REPL. It runs each line as you type it and prints expression results:

```text
Bibo 2.11.0 - interactive shell
Press Ctrl+D (on Windows: Ctrl+Z, then Enter) to exit, or type :help.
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

The REPL keeps reading with the `... ` prompt while `(`, `[` or `{` is unclosed, and when a line ends with an operator (`+`, `**`, `+=` and so on), `and`, `or`, `not`, `in`, `else`, `elif`, `catch` or `finally`. A finished top-level `if` can be extended with `elif` or `else` on the next line, and a finished `try` can be followed by `catch` or `finally`; when the next line is a new statement, the waiting block runs first. Put `} else {` or `} catch err {` on the closing-brace line to run immediately. Type `:help` for the REPL commands, `:vars` to list variables and functions defined in the session, and `:quit` (or `:exit`) to leave; `exit()` closes the shell and returns its exit code. When Python's `readline` module is available, Tab completes keywords, built-ins and session names, and command history is saved to `~/.bibo_history`. The [Bibo IDE](ide.md) (`bibo ide`) runs the same REPL in its Terminal tab and adds history navigation even on Windows.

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
RuntimeError: Module 'nope' was not found. Use a standard library module (files, lists, maps, math, random, text) or put nope.bibo in the program folder. (example.bibo, line 1, column 1)
  1 | import nope
    | ^
```

When the error happens inside an imported module, the file, line and source line are the module's own:

```text
RuntimeError: math.sqrt needs a number that is 0 or more, but got -1. (...\bibo\lib\math.bibo, line 90, column 9)
  90 |         error("math.sqrt needs a number that is 0 or more, but got " + x + ".")
     |         ^
```

When the error happens inside a function, the error also lists the calls that led to it:

```text
RuntimeError: Division by zero is not allowed. (demo.bibo, line 2, column 12)
  2 |     return x / 0
    |            ^
  called from line 5, in run
  called from line 7, in main
```

For a typo in a variable, function or module member name, the message suggests the closest name: `Variable 'totl' is not defined. Create it first with 'totl = ...'. Did you mean 'total'?`

`try` / `catch` catches runtime errors. The catch variable is a string-compatible error value: printing or joining it uses the message, and its fields `err.kind`, `err.message`, `err.line`, `err.col`, `err.filename` and `err.trace` are available. `trace` is a list of maps with `function`, `line` and `column` keys:

```bibo
try {
    print(10 / 0)
} catch err {
    print(err)                     # Division by zero is not allowed.
    print(err.kind, err.line)      # RuntimeError 2
    print("problem: " + err.message)
}
```

Use `raise value`, `raise(err)` or `raise("message")` to raise a runtime error. `raise err` inside a catch block re-raises the caught error, keeping its kind, message, line and column. `raise` is a soft keyword: existing code may still use `raise` as a variable or function name, and `raise("...")` calls the built-in.

```bibo
try {
    raise "Bad input"
} catch err {
    print(err.kind, err.message, err.line)   # RuntimeError Bad input 2
    raise err
}
```

### Limitations (v2.2.0)

- The VS Code extension 0.8.0 includes a language server client (diagnostics, completion, hover, symbols, definition and formatting). `bibo lsp` speaks the Language Server Protocol over stdio, so other editors can connect to it, but ready-made plugins exist only for VS Code.
- No tuples. Sets exist (`{1, 2}`, `set()`); maps always use string keys and `maps.items` returns `[key, value]` lists.
- No list or string methods (`"abc".upper()` does not work). Use the standard library functions and modules instead.
- Slices support `start:end:step`; slice assignment (`items[1:2] = [9]`) and slicing maps are not supported.
- Bibo uses `//` for comments, so `7 // 2` is a comment, not floor division. Use `math.idiv(7, 2)`.
- `**` gives a runtime error for a negative number to a fractional power (`(-1) ** 0.5`).
- `try` / `catch` catches runtime errors only. The catch variable is a string-compatible error value with fields, but all errors have kind `RuntimeError` (there are no custom error types yet). `finally` works with or without `catch`. Syntax errors in the program itself are not caught; a syntax error in an imported module is.
- `range` is lazy only directly inside a `for` loop. `numbers = range(1000000)` still creates a real list, so very large ranges use memory when stored.
- No keyword arguments, anonymous functions (`fn(x) { ... }`) or lambdas.
- Default parameter values are evaluated once at definition time. A list or map used as a default is shared by all calls, like in Python.
- No `global` or `nonlocal`: a function cannot assign to an outer variable. Return the new value instead. A name assigned inside a function is local for the whole call, so read a local only after assigning it.
- No classes or objects. Only modules and caught error values have members, and lists, strings, maps and `lazy_range` values can be indexed.
- Package folders and dotted imports (`import pkg.mod`, `from pkg.mod import name`) work, but `from x import *` is not supported and circular imports are not allowed. Package submodules are loaded directly from `pkg/mod.bibo` or `pkg/mod/__init__.bibo`; `pkg/__init__.bibo` runs when `pkg` itself is imported.
- Standard library names (`files`, `json`, `lists`, `maps`, `math`, `random`, `sqlite`, `text`, `time`, `web`) are reserved and cannot be replaced by a local file with the same name.
- Imported module files are searched only in the standard library and in the program folder (including package folders there).
- `files` text helpers use UTF-8 only; binary data uses `read_bytes`, `write_bytes` and `append_bytes` with lists of byte values 0-255. Relative paths are relative to the folder where you started the program, not the folder of the script.
- The REPL uses the reference VM (the CLI and `run()` use the fast backend) and keeps history only when Python's `readline` module is available. A finished `if` or `try` block waits one line so it can be extended with `elif`/`else` or `catch`/`finally`; an empty line or the next statement runs it.
- Assignment is a statement, so `x = y = 1` does not work and `=` cannot appear inside an expression.
- Numbers use a dot as the decimal separator: `3.14`, not `3,14`.
- Recursion is guarded so infinite recursion gives a clean error. Both engines stop at 1,000 nested calls and report the same Bibo error.
- The `python -m bibo` fallback adds Python's `runpy` startup cost; use `bibo` / `bibo.cmd` or `python -S bibo/launcher.py` for the fastest start.
- The fast backend is the default only for running programs and `run()`. The interactive REPL still uses the reference VM.
- `web.serve` defaults to local HTTP. See the [web guide](web.md) for opt-in TLS, parallel handlers and worker processes.
- Web sessions exist, and `web.password_hash` / `web.verify_password` plus the CSRF helpers cover storing passwords and protecting forms, but there is no user account system, rate limiting or admin panel. Sessions use JSON files in a folder with a required secret of at least 32 characters and a server-side expiry; use `web.random_secret()`, keep the folder private and set `secure = true` behind HTTPS.
- Templates are deliberately small: no custom filters, macros, `super` in blocks or arbitrary function calls. `{% for %}` supports an `{% else %}` branch for empty loops.
- Uploaded files are read into memory; `web.max_body_size` caps bodies and uploads (2 MB by default; set it to `0` or `null` to turn the limit off), and there is no virus scanning. SQLite is the only database module, with no ORM or migration system.
- `web.fetch` only calls `http://` and `https://` URLs, follows http/https redirects, limits response size (1 MB by default) and returns the final response; it does not support cookies, proxies or streaming, and it can reach any address the host can reach (do not pass untrusted URLs to it from a public server). It is for simple HTTP requests and learning, not a full HTTP client.
- Bibo code runs with the permissions of the user running it. `files.*` can read, write and remove any file that user can access; run untrusted Bibo programs only inside an operating-system sandbox. Embedding `run()` calls from several threads is supported by the test suite, but each call should use its own stdout/stdin objects and no shared mutable values.
- `files` text helpers read and write UTF-8 only. Use `read_bytes`/`write_bytes` for raw bytes, uploads for uploaded bytes and SQLite for structured data.

## Collection helpers in 2.12.0

`lists.chunks(items, 3)` splits into groups of at most three. `lists.group_by(items, key_fn)` groups in input order using string keys. `maps.merge(base, overrides)` returns a shallow copy with collisions resolved in favor of overrides.

## Memory and batches in v2.11.0

- `lazy_range(start, stop, step)` is immutable, repeatable and sliceable with the same bounds as `range`. Zero steps are invalid.
- `files.each_line(path, callback)` passes each UTF-8 line without a line terminator. Returning `false` stops early. The result counts lines delivered.
- `numeric.release(a)` drops an array from the registry. Aliases stop working as well.
- `sqlite.execute_many(db, sql, rows)` takes a list of parameter lists and returns the affected row count. Batch errors roll back to a savepoint. SQLite `OR ROLLBACK` may end the entire transaction.

## Large data in v2.12.0

`sqlite.each_row(db, sql, callback, params = [], batch_size = 256)` passes a fresh map per row in pages of 1 to 4096 rows. Only `false` stops delivery. The count includes that final row. Add `ORDER BY` when order matters. Errors propagate and the cursor closes. The owner of the connection should close it in `finally`. Use `sqlite.query` to retain the entire result. [Runnable example](../examples/stream_rows.bibo).

`lists.unique` keeps the first occurrence. For example, `[true, 1, 1.0, 0, false]` becomes `[true, 1, 0, false]`. Scalar inputs have expected linear running time and extra space proportional to distinct values. Nested values can still need quadratic comparisons.
