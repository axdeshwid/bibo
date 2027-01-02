# Bibo examples

Every example in the `examples/` folder, with its full code and output.
Bibo 2.12.0 checks the documented outputs with the command line during release verification. Examples that ask for input were run with the sample input
listed in their section.

To run one from the project root:

```bash
bibo run examples/hello.bibo

# or with the Python module fallback
python -m bibo examples/hello.bibo
```

Bibo's own commands work from the project root too: `bibo test` runs the
whole suite (1300 tests), `bibo test v12 -v` runs one group
with each test name, and `bibo serve examples/web/notes_site.bibo 8080`
starts a web example (see [Web examples](#web-examples)).

| Example | What it shows |
|---|---|
| `stream_rows.bibo` | Read SQLite rows, print squares and stop at the second row |
| `hello.bibo` | Variables, strings and `print` |
| `factorial.bibo` | A `while` loop that computes 5! = 120 |
| `even_or_odd.bibo` | `input`, `num`, `%` and `if` / `else` |
| `star_triangle.bibo` | Nested loops and building a string |
| `sum_1_to_10.bibo` | Accumulator pattern, sums 1..10 |
| `fizzbuzz.bibo` | `else if` chains with FizzBuzz |
| `functions.bibo` | Defining functions, `return`, passing functions as arguments |
| `recursion.bibo` | Recursive factorial and Fibonacci |
| `closures.bibo` | A function that returns a closure |
| `break_continue.bibo` | `break` and `continue` in a loop |
| `lists.bibo` | Creating lists, indexing, `append` and `pop` |
| `for_loop.bibo` | A `for` loop with `break` and `continue` |
| `times_table.bibo` | `for` and `range`: prints the 7 times table |
| `todo_list.bibo` | An interactive to-do list with `input`, lists and `for` |
| `string_loop.bibo` | Looping over a string and string indexing |
| `flexible_syntax.bibo` | `#` comments, free indentation, `elif`, line continuation and truthiness |
| `repeat_and_join.bibo` | Repeating text and lists with `*`, joining values with `+` |
| `modules.bibo` | Using the standard library modules `math`, `text`, `lists` and `random` |
| `word_stats.bibo` | Counting words, the longest word and reversed text with `text` |
| `guess_number.bibo` | A number guessing game with `random`, `input` and `while` |
| `maps.bibo` | Maps, `maps.keys/values`, f-strings and sorting keys |
| `word_frequency.bibo` | Counting words in a map and printing the keys in order |
| `try_catch.bibo` | Catching a division-by-zero error with `try` / `catch` |

## Web examples

The `examples/web/` folder has three small web programs. They need only the
built-in `web` module (and `sqlite` for the notes site), with no packages to
install. Start each one from the project root and open
`http://127.0.0.1:8080/`:

| Example | What it shows | Run it |
|---|---|---|
| `hello_site.bibo` | An HTML page, a JSON API and a JSON echo endpoint | `bibo serve examples/web/hello_site.bibo 8080` |
| `guestbook.bibo` | Forms, redirects, HTML escaping and a file-backed guestbook | `bibo serve examples/web/guestbook.bibo 8080` |
| `notes_site.bibo` | Templates with inheritance, static CSS/JS, SQLite, signed sessions, CSRF-protected forms, a body limit, flash messages, search, a JSON API and custom 404 and 403 pages | `bibo serve examples/web/notes_site.bibo 8080` |

`hello_site.bibo` responds like this (checked with Bibo 1.1.0):

```text
GET /api/greet?name=Ada -> 200 {"message": "Hello, Ada!"}
GET / -> 200 HTML page with "Hello, world!" rendered safely by the template engine
POST /api/echo with {"text": "hi"} -> 201 {"you_sent": "hi", "method": "POST"}
```

`guestbook.bibo` appends each message to `guestbook.txt` in the folder where
you start it and escapes every message before showing it in HTML.
`notes_site.bibo` is the complete example behind the v0.9.0 showcase entry;
its full source and templates are in `examples/web/notes_site.bibo` and
`examples/web/notes_templates/`. Stop a running server with Ctrl+C.

## stream_rows.bibo

Read SQLite rows, print squares and stop at the second row.

[examples/stream_rows.bibo](../examples/stream_rows.bibo)

```bibo
import sqlite

db = sqlite.open(":memory:")
fn square(row) {
    n = row["n"]
    n **= 2
    print(n)
    return n < 9
}

try {
    sql = "SELECT ? AS n UNION ALL SELECT 3 UNION ALL SELECT 4"
    count = sqlite.each_row(db, sql, square, [2], 1)
    print(count)
} finally {
    sqlite.close(db)
}
```

Output:

```text
4
9
2
```

## hello.bibo

- Variables, strings and `print`

Source: [`examples/hello.bibo`](../examples/hello.bibo)

```bibo
// Hello from Bibo!
// Run it with:  bibo run examples/hello.bibo

print("Hello, Bibo!")

name = "Axdesh"
print("I'm " + name + " and I'm building this language in the open.")
```

Output:

```text
Hello, Bibo!
I'm Axdesh and I'm building this language in the open.
```


## factorial.bibo

- A `while` loop that computes 5! = 120

Source: [`examples/factorial.bibo`](../examples/factorial.bibo)

```bibo
// Computes 5! = 5 * 4 * 3 * 2 * 1 = 120
// Shows variables, a while loop and multiplication.

number = 5
result = 1
counter = 2

while counter <= number {
    result = result * counter
    counter = counter + 1
}

print(number, "factorial =", result)
```

Output:

```text
5 factorial = 120
```


## even_or_odd.bibo

- `input`, `num`, `%` and `if` / `else`

Source: [`examples/even_or_odd.bibo`](../examples/even_or_odd.bibo)

```bibo
// Asks for a number and tells whether it is even or odd.
// Shows input, num(), if/else and the % operator.

number = num(input("Enter a number: "))

if number % 2 == 0 {
    print(number, "is even.")
} else {
    print(number, "is odd.")
}
```

Sample input:

```text
14
```

Output:

```text
Enter a number: 14 is even.
```


## star_triangle.bibo

- Nested loops and building a string

Source: [`examples/star_triangle.bibo`](../examples/star_triangle.bibo)

```bibo
// Nested loops: draws a triangle made of stars.
// Shows building a string step by step and a loop inside a loop.

row = 1
height = 5

while row <= height {
    stars = ""
    count = 1
    while count <= row {
        stars = stars + "*"
        count = count + 1
    }
    print(stars)
    row = row + 1
}
```

Output:

```text
*
**
***
****
*****
```


## sum_1_to_10.bibo

- Accumulator pattern, sums 1..10

Source: [`examples/sum_1_to_10.bibo`](../examples/sum_1_to_10.bibo)

```bibo
// Adds up the numbers from 1 to 10.
// Shows an accumulator variable and a while loop.

total = 0
number = 1

while number <= 10 {
    total = total + number
    number = number + 1
}

print("The sum of numbers from 1 to 10 is", total)
```

Output:

```text
The sum of numbers from 1 to 10 is 55
```


## fizzbuzz.bibo

- `else if` chains with FizzBuzz

Source: [`examples/fizzbuzz.bibo`](../examples/fizzbuzz.bibo)

```bibo
// Classic FizzBuzz from 1 to 15.
// Shows else-if chains and the % operator.

n = 1
while n <= 15 {
    if n % 15 == 0 {
        print("FizzBuzz")
    } else if n % 3 == 0 {
        print("Fizz")
    } else if n % 5 == 0 {
        print("Buzz")
    } else {
        print(n)
    }
    n = n + 1
}
```

Output:

```text
1
2
Fizz
4
Buzz
Fizz
7
8
Fizz
Buzz
11
Fizz
13
14
FizzBuzz
```


## functions.bibo

- Defining functions, `return`, passing functions as arguments

Source: [`examples/functions.bibo`](../examples/functions.bibo)

```bibo
// Functions: define once, call many times.
// Shows parameters, return values and passing a function to another function.

fn greet(name) {
    return "Hello, " + name + "!"
}

fn add(a, b) {
    return a + b
}

fn double(n) {
    return n * 2
}

fn apply_twice(f, value) {
    return f(f(value))
}

print(greet("Bibo"))
print(greet("world"))
print("2 + 3 =", add(2, 3))
print("double twice:", apply_twice(double, 5))
```

Output:

```text
Hello, Bibo!
Hello, world!
2 + 3 = 5
double twice: 20
```


## recursion.bibo

- Recursive factorial and Fibonacci

Source: [`examples/recursion.bibo`](../examples/recursion.bibo)

```bibo
// Recursion: a function that calls itself.
// Shows the same factorial from earlier, now written with a function.

fn factorial(n) {
    if n <= 1 {
        return 1
    }
    return n * factorial(n - 1)
}

fn fib(n) {
    if n < 2 {
        return n
    }
    return fib(n - 1) + fib(n - 2)
}

print("5! =", factorial(5))
print("10! =", factorial(10))
print("fib(10) =", fib(10))
```

Output:

```text
5! = 120
10! = 3628800
fib(10) = 55
```


## closures.bibo

- A function that returns a closure

Source: [`examples/closures.bibo`](../examples/closures.bibo)

```bibo
// Closures: an inner function remembers the variables around it.
// make_adder returns a new function that adds `amount` to its argument.

fn make_adder(amount) {
    fn add(number) {
        return number + amount
    }
    return add
}

add_five = make_adder(5)
add_ten = make_adder(10)

print("3 + 5 =", add_five(3))
print("3 + 10 =", add_ten(3))
```

Output:

```text
3 + 5 = 8
3 + 10 = 13
```


## break_continue.bibo

- `break` and `continue` in a loop

Source: [`examples/break_continue.bibo`](../examples/break_continue.bibo)

```bibo
// break: leave the loop early.   continue: skip to the next iteration.
// Prints the odd numbers below 10, but stops before 9.

number = 0
while number < 10 {
    number = number + 1
    if number % 2 == 0 {
        continue
    }
    if number > 7 {
        break
    }
    print(number)
}
```

Output:

```text
1
3
5
7
```


## lists.bibo

- Creating lists, indexing, `append` and `pop`

Source: [`examples/lists.bibo`](../examples/lists.bibo)

```bibo
// Lists: create, read, change, add and remove items.

fruits = ["apple", "banana", "cherry"]

print(fruits)
print(fruits[0], fruits[-1])     // first and last item

fruits[1] = "blueberry"          // change an item
append(fruits, "date")           // add to the end
last = pop(fruits)               // remove and return the last item

print(fruits, len(fruits), last)
```

Output:

```text
["apple", "banana", "cherry"]
apple cherry
["apple", "blueberry", "cherry"] 3 date
```


## for_loop.bibo

- A `for` loop with `break` and `continue`

Source: [`examples/for_loop.bibo`](../examples/for_loop.bibo)

```bibo
// for loops over a list, with break and continue.

numbers = [3, 8, 5, 12, 7, 20]
total = 0

for n in numbers {
    if n % 2 == 1 {
        continue        // skip odd numbers
    }
    if n > 10 {
        break           // stop at the first even number above 10
    }
    total = total + n
}

print("sum:", total)
```

Output:

```text
sum: 8
```


## times_table.bibo

- `for` and `range`: prints the 7 times table

Source: [`examples/times_table.bibo`](../examples/times_table.bibo)

```bibo
// Prints the 7 times table using for and range.

for n in range(1, 11) {
    print("7 x", n, "=", 7 * n)
}
```

Output:

```text
7 x 1 = 7
7 x 2 = 14
7 x 3 = 21
7 x 4 = 28
7 x 5 = 35
7 x 6 = 42
7 x 7 = 49
7 x 8 = 56
7 x 9 = 63
7 x 10 = 70
```


## todo_list.bibo

- An interactive to-do list with `input`, lists and `for`

Source: [`examples/todo_list.bibo`](../examples/todo_list.bibo)

```bibo
// A tiny to-do list. Type "list" to see the items, "done" to finish.
// Example session: buy milk -> list -> done

todos = []

while true {
    command = input("> ")

    if command == "done" {
        break
    } else if command == "list" {
        if len(todos) == 0 {
            print("Nothing to do yet.")
        } else {
            for item in todos {
                print("-", item)
            }
        }
    } else {
        append(todos, command)
        print("Added:", command)
    }
}

for item in todos {
    print("TODO:", item)
}
```

Sample input:

```text
buy milk
list
done
```

Output:

```text
> Added: buy milk
> - buy milk
> TODO: buy milk
```


## string_loop.bibo

- Looping over a string and string indexing

Source: [`examples/string_loop.bibo`](../examples/string_loop.bibo)

```bibo
// Loops over the characters of a string and checks each one.

word = "programming"
count = 0

for letter in word {
    if letter == "a" or letter == "e" or letter == "i" or letter == "o" or letter == "u" {
        count = count + 1
    }
}

print(word, "has", count, "vowels")
print("first letter:", word[0], "| last letter:", word[-1])
```

Output:

```text
programming has 3 vowels
first letter: p | last letter: g
```


## flexible_syntax.bibo

- `#` comments, free indentation, `elif`, line continuation and truthiness

Source: [`examples/flexible_syntax.bibo`](../examples/flexible_syntax.bibo)

```bibo
# Bibo v0.4: comments can start with '#' and indentation is free.
# A line that ends with an operator continues on the next line.

name = "Bibo"
age =
    3 +
    4
print("Hello, " + name + "! Age: " + age)

# Braces show the blocks. 'elif', True, False and None also work.
score = 72
if score >= 90 {
print("Grade: A")
} elif
score >= 70 {
  print("Grade: B")
} else {
print("Grade: C")
}

# Inside ( ) or [ ] newlines do not matter at all.
numbers = [
    1
    + 2,
    3 * 4,
]
print(
    "Numbers: " + numbers
)

# Every value can be a condition: 0, "", [] and None are false.
items = []
if not items {
    print("The list is empty.")
}
if "ready" {
    print("Text is truthy: " + True)
}
```

Output:

```text
Hello, Bibo! Age: 7
Grade: B
Numbers: [3, 12]
The list is empty.
Text is truthy: true
```


## repeat_and_join.bibo

- Repeating text and lists with `*`, joining values with `+`

Source: [`examples/repeat_and_join.bibo`](../examples/repeat_and_join.bibo)

```bibo
# Repeat text and lists with '*', and join text with '+' even when one side is
# a number or a list.

line = "-" * 24
print(line)
print(" Bibo v0.4 ")
print(line)

print("*" * 3 + " ready " + 3 * "*")
print("Level " + 4 + " unlocked")

row = [0] * 5
print("Start: " + row)

row = row + [1, 2] * 2
print("After: " + row)
print("Items: " + len(row))
```

Output:

```text
------------------------
 Bibo v0.4 
------------------------
*** ready ***
Level 4 unlocked
Start: [0, 0, 0, 0, 0]
After: [0, 0, 0, 0, 0, 1, 2, 1, 2]
Items: 9
```


## modules.bibo

- Using the standard library modules `math`, `text`, `lists` and `random`

Source: [`examples/modules.bibo`](../examples/modules.bibo)

```bibo
# Standard library modules: math, text, lists and random.
import math
import text
import lists
import random

print("sqrt(144) = " + math.sqrt(144))
print("2^10 = " + math.power(2, 10))
print("gcd(84, 30) = " + math.gcd(84, 30))

sentence = "  Bibo makes programming friendly  "
print(text.upper(text.trim(sentence)))
print(text.join(text.words(sentence), " | "))

numbers = [7, 2, 9, 2, 4]
print("sum: " + lists.sum(numbers))
print("sorted: " + lists.sort(numbers))
print("unique: " + lists.unique(numbers))
print("max: " + lists.max(numbers))

random.seed(99)
print("dice: " + random.randint(1, 6) + ", " + random.randint(1, 6))
print("pick: " + random.choice(["math", "text", "lists", "random"]))
```

Output:

```text
sqrt(144) = 12
2^10 = 1024
gcd(84, 30) = 6
BIBO MAKES PROGRAMMING FRIENDLY
Bibo | makes | programming | friendly
sum: 24
sorted: [2, 2, 4, 7, 9]
unique: [7, 2, 9, 4]
max: 9
dice: 4, 6
pick: lists
```


## word_stats.bibo

- Counting words, the longest word and reversed text with `text`

Source: [`examples/word_stats.bibo`](../examples/word_stats.bibo)

```bibo
# Count the words in a sentence and find the longest one.
import text

sentence = "Bibo has a compiler and its own virtual machine"
words = text.words(sentence)

longest = ""
for word in words {
    if len(word) > len(longest) {
        longest = word
    }
}

print("Sentence: " + sentence)
print("Words: " + len(words))
print("Longest word: " + longest + " (" + len(longest) + " letters)")
print("Reversed: " + text.reverse(sentence))
print("Upper: " + text.upper(sentence))
```

Output:

```text
Sentence: Bibo has a compiler and its own virtual machine
Words: 9
Longest word: compiler (8 letters)
Reversed: enihcam lautriv nwo sti dna relipmoc a sah obiB
Upper: BIBO HAS A COMPILER AND ITS OWN VIRTUAL MACHINE
```


## guess_number.bibo

- A number guessing game with `random`, `input` and `while`

Source: [`examples/guess_number.bibo`](../examples/guess_number.bibo)

```bibo
# Guess the secret number between 1 and 100.
import random

random.seed(7)      # change this number for a different secret
secret = random.randint(1, 100)
tries = 0

print("I picked a number from 1 to 100. Can you guess it?")
while true {
    guess = num(input("Your guess: "))
    tries = tries + 1
    if guess == secret {
        print("Correct! You needed " + tries + " tries.")
        break
    } elif guess < secret {
        print("Too low.")
    } else {
        print("Too high.")
    }
}
```

Sample input:

```text
99
40
70
95
```

Output:

```text
I picked a number from 1 to 100. Can you guess it?
Your guess: Too high.
Your guess: Too low.
Your guess: Too low.
Your guess: Correct! You needed 4 tries.
```


## maps.bibo

- Maps, `maps.keys/values`, f-strings and sorting keys

Source: [`examples/maps.bibo`](../examples/maps.bibo)

```bibo
// maps.bibo - maps (dictionaries) and the maps module.
import lists
import maps

scores = {"Ada": 90, "Sam": 75, "Lee": 84}
scores["Sam"] = 80
scores["Kai"] = 88

for name in scores {
    print(f"{name}: {scores[name]}")
}

print("names:", maps.keys(scores))
print("average:", lists.sum(maps.values(scores)) / len(scores))
```

Output:

```text
Ada: 90
Sam: 80
Lee: 84
Kai: 88
names: ["Ada", "Sam", "Lee", "Kai"]
average: 85.5
```


## word_frequency.bibo

- Counting words in a map and printing the keys in order

Source: [`examples/word_frequency.bibo`](../examples/word_frequency.bibo)

```bibo
// word_frequency.bibo - count how often each word appears in a sentence.
import lists
import maps
import text

sentence = "the cat and the dog and the bird"
counts = {}

for word in text.words(sentence) {
    if word in counts {
        counts[word] += 1
    } else {
        counts[word] = 1
    }
}

for word in lists.sort(maps.keys(counts)) {
    print(f"{word}: {counts[word]}")
}
```

Output:

```text
and: 2
bird: 1
cat: 1
dog: 1
the: 3
```


## try_catch.bibo

- Catching a division-by-zero error with `try` / `catch`

Source: [`examples/try_catch.bibo`](../examples/try_catch.bibo)

```bibo
// try_catch.bibo - catching errors instead of stopping the program.
fn safe_divide(a, b) {
    try {
        return a / b
    } catch problem {
        print("Cannot divide:", problem)
        return null
    }
}

print(safe_divide(10, 2))
print(safe_divide(7, 0))
```

Output:

```text
5
Cannot divide: Division by zero is not allowed.
null
```
