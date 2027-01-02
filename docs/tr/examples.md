# Bibo örnekleri

`examples/` klasöründeki bütün örnekler, tam kodları ve çıktılarıyla.
Bibo 2.12.0 sürüm kontrolü belgelenen çıktıları komut satırında doğrular. Girdi isteyen örnekler, kendi bölümlerinde yazan örnek
girdiyle çalıştırıldı.

Bir örneği proje klasöründe çalıştırmak için:

```bash
bibo run examples/hello.bibo

# Python modülüyle yedek yol
python -m bibo examples/hello.bibo
```

Bibo'nun kendi komutları da proje klasöründe çalışır: `bibo test` bütün
testleri (1300 test), `bibo test v12 -v` tek grubu her
test adıyla çalıştırır, `bibo serve examples/web/notes_site.bibo 8080` ise
bir web örneğini başlatır (bkz. [Web örnekleri](#web-örnekleri)).

| Örnek | Gösterdikleri |
|---|---|
| `stream_rows.bibo` | SQLite satırlarını oku, karelerini yaz ve ikinci satırda dur |
| `hello.bibo` | Değişkenler, metinler ve `print` |
| `factorial.bibo` | 5! = 120 hesaplayan bir `while` döngüsü |
| `even_or_odd.bibo` | `input`, `num`, `%` ve `if` / `else` |
| `star_triangle.bibo` | İç içe döngüler ve metin oluşturma |
| `sum_1_to_10.bibo` | Toplayıcı deseni, 1'den 10'a toplam |
| `fizzbuzz.bibo` | Klasik FizzBuzz ve `else if` zinciri |
| `functions.bibo` | Fonksiyon tanımlama, `return`, fonksiyonu argüman olarak verme |
| `recursion.bibo` | Özyinelemeli faktöriyel ve Fibonacci |
| `closures.bibo` | Closure döndüren bir fonksiyon |
| `break_continue.bibo` | Döngüde `break` ve `continue` |
| `lists.bibo` | Liste oluşturma, indeksleme, `append` ve `pop` |
| `for_loop.bibo` | `break` ve `continue` içeren bir `for` döngüsü |
| `times_table.bibo` | `for` ve `range`: 7'ler tablosunu yazdırır |
| `todo_list.bibo` | `input`, liste ve `for` ile etkileşimli yapılacaklar listesi |
| `string_loop.bibo` | Metin üzerinde döngü ve metin indeksleme |
| `flexible_syntax.bibo` | `#` yorumları, serbest girinti, `elif`, satır devamı ve doğruluk değerleri |
| `repeat_and_join.bibo` | `*` ile metin ve liste tekrarı, `+` ile değer birleştirme |
| `modules.bibo` | `math`, `text`, `lists` ve `random` standart kütüphane modüllerini kullanma |
| `word_stats.bibo` | `text` ile kelime sayma, en uzun kelimeyi bulma ve metni ters çevirme |
| `guess_number.bibo` | `random`, `input` ve `while` ile sayı tahmin oyunu |
| `maps.bibo` | Map'ler, `maps.keys/values`, f-string'ler ve anahtarları sıralama |
| `word_frequency.bibo` | Map ile kelime sayma ve anahtarları sırayla yazdırma |
| `try_catch.bibo` | `try` / `catch` ile sıfıra bölme hatasını yakalama |

## Web örnekleri

`examples/web/` klasöründe üç küçük web programı var. Yalnızca yerleşik `web`
modülünü (not sitesi için bir de `sqlite` modülünü) kullanırlar; kurulacak paket
yoktur. Her birini proje klasöründen başlatıp `http://127.0.0.1:8080/`
adresini açabilirsin:

| Örnek | Gösterdikleri | Çalıştırma |
|---|---|---|
| `hello_site.bibo` | Bir HTML sayfası, JSON API'si ve JSON yankı uç noktası | `bibo serve examples/web/hello_site.bibo 8080` |
| `guestbook.bibo` | Formlar, yönlendirmeler, HTML kaçışı ve dosyaya yazan misafir defteri | `bibo serve examples/web/guestbook.bibo 8080` |
| `notes_site.bibo` | Kalıtımlı şablonlar, statik CSS/JS, SQLite, imzalı oturumlar, CSRF korumalı formlar, gövde sınırı, flash mesajları, arama, JSON API ve özel 404 ile 403 sayfaları | `bibo serve examples/web/notes_site.bibo 8080` |

`hello_site.bibo` şöyle yanıt verir (Bibo 1.1.0 ile kontrol edildi):

```text
GET /api/greet?name=Ada -> 200 {"message": "Hello, Ada!"}
GET / -> 200 HTML page with "Hello, world!" rendered safely by the template engine
POST /api/echo with {"text": "hi"} -> 201 {"you_sent": "hi", "method": "POST"}
```

`guestbook.bibo` her mesajı başlattığın klasördeki `guestbook.txt` dosyasına
ekler ve HTML'de göstermeden önce her mesajı kaçırır. `notes_site.bibo` v0.9.0
vitrin girişinin arkasındaki eksiksiz örnektir; tam kaynağı ve şablonları
`examples/web/notes_site.bibo` ile `examples/web/notes_templates/` içindedir.
Çalışan bir sunucuyu Ctrl+C ile durdurabilirsin.

## stream_rows.bibo

SQLite satırlarını oku, karelerini yaz ve ikinci satırda dur.

[examples/stream_rows.bibo](../../examples/stream_rows.bibo)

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

Çıktı:

```text
4
9
2
```

## hello.bibo

- Değişkenler, metinler ve `print`

Kaynak: [`examples/hello.bibo`](../../examples/hello.bibo)

```bibo
// Hello from Bibo!
// Run it with:  bibo run examples/hello.bibo

print("Hello, Bibo!")

name = "Axdesh"
print("I'm " + name + " and I'm building this language in the open.")
```

Çıktı:

```text
Hello, Bibo!
I'm Axdesh and I'm building this language in the open.
```


## factorial.bibo

- 5! = 120 hesaplayan bir `while` döngüsü

Kaynak: [`examples/factorial.bibo`](../../examples/factorial.bibo)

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

Çıktı:

```text
5 factorial = 120
```


## even_or_odd.bibo

- `input`, `num`, `%` ve `if` / `else`

Kaynak: [`examples/even_or_odd.bibo`](../../examples/even_or_odd.bibo)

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

Örnek girdi:

```text
14
```

Çıktı:

```text
Enter a number: 14 is even.
```


## star_triangle.bibo

- İç içe döngüler ve metin oluşturma

Kaynak: [`examples/star_triangle.bibo`](../../examples/star_triangle.bibo)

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

Çıktı:

```text
*
**
***
****
*****
```


## sum_1_to_10.bibo

- Toplayıcı deseni, 1'den 10'a toplam

Kaynak: [`examples/sum_1_to_10.bibo`](../../examples/sum_1_to_10.bibo)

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

Çıktı:

```text
The sum of numbers from 1 to 10 is 55
```


## fizzbuzz.bibo

- Klasik FizzBuzz ve `else if` zinciri

Kaynak: [`examples/fizzbuzz.bibo`](../../examples/fizzbuzz.bibo)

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

Çıktı:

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

- Fonksiyon tanımlama, `return`, fonksiyonu argüman olarak verme

Kaynak: [`examples/functions.bibo`](../../examples/functions.bibo)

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

Çıktı:

```text
Hello, Bibo!
Hello, world!
2 + 3 = 5
double twice: 20
```


## recursion.bibo

- Özyinelemeli faktöriyel ve Fibonacci

Kaynak: [`examples/recursion.bibo`](../../examples/recursion.bibo)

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

Çıktı:

```text
5! = 120
10! = 3628800
fib(10) = 55
```


## closures.bibo

- Closure döndüren bir fonksiyon

Kaynak: [`examples/closures.bibo`](../../examples/closures.bibo)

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

Çıktı:

```text
3 + 5 = 8
3 + 10 = 13
```


## break_continue.bibo

- Döngüde `break` ve `continue`

Kaynak: [`examples/break_continue.bibo`](../../examples/break_continue.bibo)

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

Çıktı:

```text
1
3
5
7
```


## lists.bibo

- Liste oluşturma, indeksleme, `append` ve `pop`

Kaynak: [`examples/lists.bibo`](../../examples/lists.bibo)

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

Çıktı:

```text
["apple", "banana", "cherry"]
apple cherry
["apple", "blueberry", "cherry"] 3 date
```


## for_loop.bibo

- `break` ve `continue` içeren bir `for` döngüsü

Kaynak: [`examples/for_loop.bibo`](../../examples/for_loop.bibo)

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

Çıktı:

```text
sum: 8
```


## times_table.bibo

- `for` ve `range`: 7'ler tablosunu yazdırır

Kaynak: [`examples/times_table.bibo`](../../examples/times_table.bibo)

```bibo
// Prints the 7 times table using for and range.

for n in range(1, 11) {
    print("7 x", n, "=", 7 * n)
}
```

Çıktı:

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

- `input`, liste ve `for` ile etkileşimli yapılacaklar listesi

Kaynak: [`examples/todo_list.bibo`](../../examples/todo_list.bibo)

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

Örnek girdi:

```text
buy milk
list
done
```

Çıktı:

```text
> Added: buy milk
> - buy milk
> TODO: buy milk
```


## string_loop.bibo

- Metin üzerinde döngü ve metin indeksleme

Kaynak: [`examples/string_loop.bibo`](../../examples/string_loop.bibo)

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

Çıktı:

```text
programming has 3 vowels
first letter: p | last letter: g
```


## flexible_syntax.bibo

- `#` yorumları, serbest girinti, `elif`, satır devamı ve doğruluk değerleri

Kaynak: [`examples/flexible_syntax.bibo`](../../examples/flexible_syntax.bibo)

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

Çıktı:

```text
Hello, Bibo! Age: 7
Grade: B
Numbers: [3, 12]
The list is empty.
Text is truthy: true
```


## repeat_and_join.bibo

- `*` ile metin ve liste tekrarı, `+` ile değer birleştirme

Kaynak: [`examples/repeat_and_join.bibo`](../../examples/repeat_and_join.bibo)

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

Çıktı:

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

- `math`, `text`, `lists` ve `random` standart kütüphane modüllerini kullanma

Kaynak: [`examples/modules.bibo`](../../examples/modules.bibo)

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

Çıktı:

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

- `text` ile kelime sayma, en uzun kelimeyi bulma ve metni ters çevirme

Kaynak: [`examples/word_stats.bibo`](../../examples/word_stats.bibo)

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

Çıktı:

```text
Sentence: Bibo has a compiler and its own virtual machine
Words: 9
Longest word: compiler (8 letters)
Reversed: enihcam lautriv nwo sti dna relipmoc a sah obiB
Upper: BIBO HAS A COMPILER AND ITS OWN VIRTUAL MACHINE
```


## guess_number.bibo

- `random`, `input` ve `while` ile sayı tahmin oyunu

Kaynak: [`examples/guess_number.bibo`](../../examples/guess_number.bibo)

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

Örnek girdi:

```text
99
40
70
95
```

Çıktı:

```text
I picked a number from 1 to 100. Can you guess it?
Your guess: Too high.
Your guess: Too low.
Your guess: Too low.
Your guess: Correct! You needed 4 tries.
```


## maps.bibo

- Map'ler, `maps.keys/values`, f-string'ler ve anahtarları sıralama

Kaynak: [`examples/maps.bibo`](../../examples/maps.bibo)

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

Çıktı:

```text
Ada: 90
Sam: 80
Lee: 84
Kai: 88
names: ["Ada", "Sam", "Lee", "Kai"]
average: 85.5
```


## word_frequency.bibo

- Map ile kelime sayma ve anahtarları sırayla yazdırma

Kaynak: [`examples/word_frequency.bibo`](../../examples/word_frequency.bibo)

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

Çıktı:

```text
and: 2
bird: 1
cat: 1
dog: 1
the: 3
```


## try_catch.bibo

- `try` / `catch` ile sıfıra bölme hatasını yakalama

Kaynak: [`examples/try_catch.bibo`](../../examples/try_catch.bibo)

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

Çıktı:

```text
5
Cannot divide: Division by zero is not allowed.
null
```
