# Bibo

[English](README.md) | **Türkçe**

> **Bibo'yu ilk kez kullanacaksan:** sıfırdan adım adım anlatan [docs/tr/getting-started.md](docs/tr/getting-started.md) rehberinden başla (Türkçe). İçinde hazır bir `first_program.bibo` dosyası ve çift tıklamalık `bibo.cmd` başlatıcısı da var.

Bibo, Python ile sıfırdan yazdığım küçük bir programlama dili. Bir dilin nasıl çalıştığını öğrenmek için başladım ve her sürümde biraz daha büyütüyorum.

Uygulama, Python 3.10+ ile yazılmış yaklaşık 2.890 satır: lexer, parser, bytecode derleyici, yığın sanal makinesi, REPL ve 344 test. Harici bağımlılık yok.

**Güncel sürüm: v0.4.0** (esnek sözdizimi, daha rahat işlemler ve bytecode sanal makinesi). Sürümlerde ne değiştiğini [CHANGELOG.md](CHANGELOG.md) dosyasında bulabilirsin.

## Bu proje hakkında

Bibo'yu dillerin nasıl yapıldığını öğrenmek için geliştiriyorum; bu yüzden kodu baştan sona okunabilecek kadar küçük tutuyorum. Bazı tercihler bu hedeften geliyor:

- Uygulama on bir küçük Python dosyasından oluşuyor; sade kod var, parser üreteci yok.
- Bloklar yalnızca `{ }` ile yazılır, girinti önemli değildir. Bir satır işlemden sonra ya da `( )` / `[ ]` içinde alt satıra devam edebilir.
- Bibo küçük konularda Python'dan daha rahattır: her değer koşul olabilir (`0`, `""`, `[]` ve `null` yanlış sayılır), `+` metinle sayıyı birleştirir, `*` metni ve listeyi tekrarlar.
- Hatalar dosyayı, satırı, sütunu, ilgili kaynak satırını ve tam karakteri gösterir.
- Her sürümde testler, örnekler ve bir benchmark var; dokümanlardaki sayılar gerçekten ölçülen sayılar.

Bibo hâlâ CPython'dan yavaş (aşağıdaki benchmark'larda yaklaşık 9 ile 18 kat) ve yeni bir programlama yaklaşımı getirmiyor. Bugün hız ya da geniş bir ekosistem gerekiyorsa Python, JavaScript veya Rust daha iyi birer araç. Bibo öğrenmek, küçük script'ler yazmak ve bir derleyici ile sanal makinenin nasıl çalıştığını merak edenler için.

## v0.4.0'da neler var?

- Değişkenler; `#` ya da `//` ile yorumlar
- Sayılar, metinler, mantıksal değerler (`true`, `false`, `True`, `False`) ve boş değer (`null`, `None`)
- Listeler: `[1, 2, 3]`, indeksleme (`items[0]`, `items[-1]`), indekse atama (`items[0] = 5`) ve listeleri birleştiren `+`
- Metinlerde indeksleme (`"hello"[0]`), kaçış dizileri ve tekrar (`"ab" * 3`)
- İşlemler: `+ - * / %`, karşılaştırmalar (`== != < <= > >=`), `and`, `or`, `not`
- Doğruluk değeri: `if`, `while`, `and`, `or` ve `not` her değeri kabul eder; `0`, `0.0`, `""`, `[]`, `false` ve `null` yanlıştır
- `+` bir taraf metinse değerleri metin olarak birleştirir; `*` metin ve listeyi iki taraftan birindeki tam sayıyla tekrarlar
- `{ ... }` bloklarıyla `if`, `elif`, `else if`, `else`; girinti serbest, ifadeler işlemden sonra ya da parantez içinde satırlara bölünebilir
- `break` ve `continue` destekli `while` döngüleri ve `for x in liste { ... }` döngüleri (listeler ve metinler)
- Fonksiyonlar: `fn ad(a, b) { ... return ... }`, değer olarak kullanılabilen fonksiyonlar, 1.000 çağrıya kadar özyineleme, closure'lar, yerel kapsamlar
- Bytecode derleyici ve sık kullanılan kalıpları birleştiren komutlara sahip yığın sanal makinesi
- Hazır fonksiyonlar: `print`, `input`, `len`, `type`, `str`, `num`, `append`, `pop`, `range`
- Satır sonundaki işlem ya da anahtar kelimeden sonra devam eden etkileşimli kabuk (REPL)
- Dosya, satır, sütun ve `^` işaretçisi gösteren hata mesajları

## Hızlı Başlangıç

Python 3.10 veya üzeri gerekir. pip ile kurulacak bir şey yok.

```bash
git clone https://github.com/axdeshwid/bibo.git
cd bibo

# Bir programı çalıştır
python -m bibo examples/hello.bibo

# Etkileşimli kabuğu aç
python -m bibo

# Testleri çalıştır
python -m unittest

# CPython ile hızı karşılaştır
python benchmarks/run_benchmarks.py
```

Windows'ta `python` komutu tanınmıyorsa `py -m bibo ...` deneyebilirsin.

### Merhaba, Bibo!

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

Dosyayı `hello.bibo` adıyla kaydet ve `python -m bibo hello.bibo` ile çalıştır.

### Fonksiyonlar

```bibo
fn factorial(n) {
    if n <= 1 {
        return 1
    }
    return n * factorial(n - 1)
}

print(factorial(5))   # 120
```

## Dil Kılavuzu

### Yorumlar

Bibo'da iki yorum stili var. İkisi de yorum işaretinden satır sonuna kadar her şeyi yok sayar:

```bibo
# Bu bir yorumdur.
// Bu da bir yorumdur.
print("Hello")  # yorumlar kodun sağına da yazılabilir
```

### Değerler ve değişkenler

| Tür | Örnekler | `type(x)` sonucu |
|---|---|---|
| Sayı | `42`, `3.14`, `-7` | `"number"` |
| Metin | `"hello"`, `'hello'` | `"string"` |
| Mantıksal değer | `true`, `false` (ayrıca `True`, `False`) | `"bool"` |
| Boş değer | `null` (ayrıca `None`) | `"null"` |
| Liste | `[1, 2, 3]`, `[]` | `"list"` |
| Fonksiyon | `fn add(a, b) { ... }`, `print` | `"function"` |

```bibo
name = "Bibo"
year = 2026
pi = 3.14
is_fun = true
nothing = null

year = year + 1       # değişkenlerin değeri sonradan değiştirilebilir
```

Değişken adları harf, rakam ve alt çizgi içerebilir; rakamla başlayamaz ve anahtar kelime olamaz. Unicode harfler de çalışır: `yaş = 16` geçerli bir değişken adıdır.

Hazır fonksiyonlar ve `fn` ile tanımladığın fonksiyonlar sıradan birer değişkendir. `fn len(x) { ... }` yazarsan ya da `len`'e değer atarsan hazır fonksiyonun yerini yeni değer alır. Kendi değişkenlerin için `print`, `len` gibi isimleri kullanmamaya çalış.

### İşlemler

Öncelik sırası en yüksekten en düşüğe:

| Öncelik | İşlemler | Anlamı |
|---|---|---|
| 1 | `( ... )`, `ad(...)`, `deger[indeks]` | parantez, fonksiyon çağrısı, indeksleme |
| 2 | `-x` | tekli eksi |
| 3 | `*`, `/`, `%` | çarpma, bölme, mod |
| 4 | `+`, `-` | toplama, çıkarma (`+` metni ve listeyi de birleştirir) |
| 5 | `<`, `<=`, `>`, `>=`, `==`, `!=` | karşılaştırma |
| 6 | `not` | mantıksal değil |
| 7 | `and` | mantıksal ve (kısa devre) |
| 8 | `or` | mantıksal veya (kısa devre) |
| 9 | `=` | atama (ifade değil, ayrı bir deyimdir) |

Notlar:

- `not x == 5` demek `not (x == 5)` demektir; `x + 1 == 6` demek `(x + 1) == 6` demektir.
- `and` ve `or` kısa devre yapar ve Python'daki gibi bir operandını döndürür: `print(0 or 5)` → `5`, `print("a" and 2)` → `2`. Sağ taraf yalnızca gerektiğinde hesaplanır. `not` her zaman `true` ya da `false` döndürür.
- Her değer koşul olarak kullanılabilir. `false`, `null`, `0`, `0.0`, `""` ve `[]` yanlıştır; diğer bütün değerler doğrudur. Yani `if items { ... }` listesi boş değilken çalışır.
- `==` değerleri karşılaştırır. Farklı türdeki değerler asla eşit değildir (`1 == "1"` → `false`, `1 == true` → `false`). Listeler aynı elemanlara aynı sırada sahipse eşittir. Fonksiyonlar yalnızca aynı fonksiyonsa eşittir.
- `+` iki sayıyı toplar ya da iki listeyi yeni bir listede birleştirir: `[1, 2] + [3]` → `[1, 2, 3]`. Taraflardan biri metinse `+` iki tarafı da metin olarak birleştirir: `"age: " + 5` → `"age: 5"`, `[1, 2] + " end"` → `"[1, 2] end"`. Diğer birleşimler hata verir ve hata mesajı nelerin çalıştığını söyler.
- `*` iki sayıyı çarpar. Ayrıca metni ya da listeyi iki taraftan birindeki tam sayıyla tekrarlar: `"ab" * 3` ve `3 * "ab"` → `"ababab"`, `[0] * 3` → `[0, 0, 0]`. `1.5` ya da `0.5` kez tekrar hata verir, `2.0` çalışır.
- `-`, `/` ve `%` yalnızca sayılarla çalışır.
- Listeler `==` ve `!=` ile karşılaştırılabilir; `<`, `>`, `<=`, `>=` ile karşılaştırılamaz.
- `/` gerektiğinde ondalıklı sonuç verir: `10 / 4` → `2.5`, `6 / 2` ekranda `3` olarak görünür.

### Yazdırma ve girdi alma

```bibo
print("Hello", "Bibo", 3)      # Hello Bibo 3
print()                        # boş satır yazar

name = input("Your name: ")    # sorar, cevabı metin olarak döndürür
age = num(input("Your age: ")) # cevabı sayıya çevirir
```

### Koşullar ve yerleşim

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

- `{ }` bir bloğu belirtir; girinti yalnızca okunaklık içindir. Boşluk, sekme ya da hiç girinti olmaması fark etmez.
- `elif` ile `else if` aynı şeydir. `elif` ve `else`, `}` işaretinden sonra alt satırda da başlayabilir.
- Blok tek satırda yazılabilir: `if score > 50 { print("Passed") }`.
- Bir satır işlemle (`+ - * / % == != < <= > >= =`) ya da `and`, `or`, `not`, `else`, `elif`, `if` ile bitiyorsa sonraki satırda devam eder.
- `( )` ve `[ ]` içinde satır sonları yok sayılır; çağrılar ve listeler serbestçe satırlara bölünebilir.
- Yeni satırın başında işlem yazmak (önceki satır işlemle bitmiyorsa) sözdizimi hatasıdır. İşlemi önceki satırın sonuna yaz.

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

### Döngüler

```bibo
count = 1
while count <= 3 {
    print(count)
    count = count + 1
}
```

`break` en içteki döngüden hemen çıkar. `continue` bir sonraki tura atlar:

```bibo
number = 0
while number < 10 {
    number = number + 1
    if number % 2 == 0 {
        continue        # çift sayıları atla
    }
    if number > 7 {
        break           # 9'a gelmeden döngüden çık
    }
    print(number)       # 1, 3, 5, 7
}
```

`break` ve `continue`, `for` döngülerinde de çalışır (aşağıya bak). İkisini döngü dışında kullanmak sözdizimi hatasıdır. İkisi de yalnızca içinde bulundukları en içteki döngüyü etkiler.

`while` da `if` ile aynı doğruluk kurallarını kullanır; liste boşalana kadar koşul olarak çalışır:

```bibo
items = [1, 2, 3]
while items {
    print(len(items))
    pop(items)
}
```

### Listeler

Liste, sıralı bir değer grubudur. Köşeli parantezle yazılır:

```bibo
fruits = ["apple", "banana", "cherry"]
numbers = [1, 2, 3]
mixed = [1, "two", true, null, [3, 4]]
empty = []
```

Listeler birden fazla satıra yayılabilir ve sonunda virgül kalabilir.

İndeksleme 0'dan başlar. Negatif indeksler sondan sayar; `items[-1]` son elemandır:

```bibo
print(fruits[0])           # apple
print(fruits[-1])          # cherry
print(fruits[1])           # banana

fruits[1] = "blueberry"    # bir elemanı değiştir
print(fruits)              # ["apple", "blueberry", "cherry"]
```

Sınırın dışına okumaya ya da yazmaya çalışmak, indeksi ve liste uzunluğunu söyleyen bir `RuntimeError` verir. İndeks tam sayı olmalıdır; `items[1.0]` çalışır, `items[0.5]` çalışmaz.

Listeler referansla paylaşılır: bir listeyi değişkene atamak ya da fonksiyona vermek onu kopyalamaz.

```bibo
a = [1, 2]
b = a
b[0] = 99
print(a)      # [99, 2]
```

İki listeyi birleştirip yeni bir liste yapmak için `+`, eleman sayısı için `len`, sona eleman eklemek için `append(liste, deger)`, son elemanı çıkarıp döndürmek için `pop(liste)` kullanılır:

```bibo
numbers = [1, 2]
numbers = numbers + [3]     # [1, 2, 3], yeni bir liste
append(numbers, 4)          # numbers artık [1, 2, 3, 4]
last = pop(numbers)         # last = 4, numbers = [1, 2, 3]
print(len(numbers))         # 3
```

`*` bir listeyi tekrarlar: `[0] * 4` → `[0, 0, 0, 0]`, `2 * [1, 2]` → `[1, 2, 1, 2]`; sıfır ya da negatif sayı `[]` verir.

`print`, listelerin içindeki metinleri tırnak içinde gösterir: `print(["a", 1])` → `["a", 1]`. İç içe listeler de aynı şekilde yazılır: `[[1, 2], [3]]`.

### for döngüleri

`for`, bir listenin her elemanı ya da bir metnin her karakteri için bloğu bir kez çalıştırır:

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

- `range(stop)` 0'dan başlayıp `stop` hariç sayıları verir. `range(start, stop)` ve `range(start, stop, step)` Python'daki gibi çalışır ve normal bir liste döndürür.
- `break` ve `continue`, `while` döngüsündeki gibi çalışır.
- Döngü değişkeni geçerli kapsamda sıradan bir değişkendir. Döngü bittikten sonra son değerini korur.
- `for` yalnızca liste ya da metin kabul eder. Diğer değerler `RuntimeError` verir.

### Metinler

Metinler çift ya da tek tırnakla yazılabilir. `+` metinleri ya da bir metinden sonra gelen her değeri birleştirir, `*` metni tekrarlar, `==` karşılaştırır, `[...]` tek bir karakteri okur:

```bibo
greeting = "Hello" + ", " + "Bibo!"
print(greeting)          # Hello, Bibo!
print(greeting[0])       # H
print(greeting[-1])      # !
print(len(greeting))     # 12
print("ab" * 3)          # ababab
print("Total: " + 12)    # Total: 12
```

Metin içindeki kaçış dizileri: `\n` (satır sonu), `\t` (sekme), `\r`, `\\`, `\"` ve `\'`. Metinler indeks atamasıyla değiştirilemez ve birden fazla satıra yayılamaz.

### Fonksiyonlar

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

- `fn ad(parametreler) { ... }` bir fonksiyon tanımlar. Parametreler virgülle ayrılır.
- `return deger` bir değeri geri verir ve fonksiyonu durdurur. Değersiz `return` ya da fonksiyonun sonuna ulaşmak `null` döndürür.
- Fonksiyonlar birer değerdir. Değişkenlere atanabilir, başka fonksiyonlara argüman olarak verilebilir ve fonksiyonlardan döndürülebilir:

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

- Bir fonksiyon kendini çağırabilir:

```bibo
fn factorial(n) {
    if n <= 1 {
        return 1
    }
    return n * factorial(n - 1)
}

print(factorial(5))   # 120
```

- Yanlış sayıda argümanla çağırmak çalışma zamanı hatasıdır: `Function 'add' expects 2 arguments, but got 1.`
- Bibo 1.000 iç içe çağrıya izin verir. Daha derine inmek programı çökertmez; `RuntimeError: Maximum recursion depth exceeded. Check that your function has a base case that stops the recursion.` hatası verir.

### Kapsamlar ve closure'lar

1. Tek bir genel kapsam ve her fonksiyon çağrısı için bir yerel kapsam vardır. Bloklar (`if`, `while`) yeni kapsam oluşturmaz.
2. Bir fonksiyon, tanımlandığı kapsamdaki ve onun dışındaki tüm kapsamlardaki değişkenleri genel kapsama kadar okuyabilir.
3. Fonksiyon içindeki atama (`x = ...`) o çağrıya ait yerel bir değişken oluşturur ya da günceller. Dışarıdaki bir değişkeni asla değiştirmez. Bir fonksiyonun gövdesinde herhangi bir yerde atama yapılan isim, atama bir `if` içinde olsa ya da okunduğu satırdan sonra gelse bile, tüm çağrı boyunca yereldir.

```bibo
x = 1

fn change() {
    x = 2        # yeni ve yerel bir x
    print(x)     # 2
}

change()
print(x)         # 1
```

`show` içinde `x`'e atama yapıldığı için `x` tüm çağrı boyunca yereldir. Atama çalışmadan önce okumak hata verir:

```bibo
x = 10

fn show() {
    print(x)     # RuntimeError: Variable 'x' is not defined yet...
    x = 1
}
```

Dışarıdaki bir değeri değiştirmek için yeni değeri `return` ile döndürüp dışarıda atamak gerekir:

```bibo
count = 1

fn increased(n) {
    return n + 1
}

count = increased(count)
print(count)   # 2
```

Başka bir fonksiyonun içinde tanımlanan fonksiyon, dıştaki fonksiyonun değişkenlerini dıştaki çağrı bittikten sonra da hatırlar. Buna closure denir:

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

`make_adder`'ın her çağrısı kendi `amount` değerini oluşturur; bu yüzden `add_five` ve `add_ten` birbirinden bağımsızdır. Bir closure, dıştaki yerel değişkeni o değişkene atama yapıldıktan sonra okuyabilir; atamadan önce okumak aynı "not defined yet" hatasını verir. Henüz `global` ya da `nonlocal` anahtar kelimesi yok.

### Hazır fonksiyonlar

| Fonksiyon | Görevi | Örnek |
|---|---|---|
| `print(...)` | Değerleri aralarında boşlukla yazdırır, sonra satır sonuna geçer | `print("x =", 5)` |
| `input(prompt?)` | Kullanıcıdan bir satır okur, metin olarak döndürür | `name = input("Name: ")` |
| `len(metin_veya_liste)` | Metnin karakter sayısı ya da listenin eleman sayısı | `len("Bibo")` -> `4`, `len([1, 2])` -> `2` |
| `type(value)` | Tür adı: `"number"`, `"string"`, `"bool"`, `"null"`, `"list"`, `"function"` | `type(3)` -> `"number"` |
| `str(value)` | Değeri metne çevirir | `str(42)` -> `"42"` |
| `num(value)` | Metni (ya da sayıyı) sayıya çevirir | `num("3.14")` -> `3.14` |
| `append(liste, deger)` | Listenin sonuna değer ekler (listeyi değiştirir) | `append(items, 4)` |
| `pop(liste)` | Listenin son elemanını çıkarır ve döndürür | `last = pop(items)` |
| `range(stop)` / `range(start, stop)` / `range(start, stop, step)` | Döngüler için sayı listesi döndürür | `range(1, 4)` -> `[1, 2, 3]` |

### Etkileşimli kabuk (REPL)

`python -m bibo` komutunu argümansız çalıştırınca REPL açılır. Yazdığın her satırı hemen çalıştırır ve ifadelerin sonucunu ekrana yazar:

```text
Bibo 0.4.0 - interactive shell
Press Ctrl+D (on Windows: Ctrl+Z, then Enter) to exit.
Try: print("Hello!")   or   2 + 3 * 4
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
bibo>
```

REPL, `(`, `[` ya da `{` kapanmamışken ve satır bir işlemle, `=`, `and`, `or`, `not`, `else` ya da `elif` ile bittiğinde `... ` istemiyle okumaya devam eder. `elif` ile biten satırın koşulu sonraki satırda yazılabilir. REPL'in yapamadığı tek şey, çalışması bitmiş bir `if` bloğundan sonra yeni satırda `elif` ya da `else` yazmaktır. `} else {` kısmını kapanış satırına yaz ya da yazarken parantezi açık tut.

### Hata mesajları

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

Hata mesajları dilin hedef kitlesi uluslararası olduğu için İngilizcedir.

### Bilinen sınırlar (v0.4.0)

- Henüz sözlük (map), küme ya da demet (tuple) yok.
- Liste dilimleme (`items[1:3]`) ve metotlar yok. `append`, `pop`, `len` ve `range` hazır fonksiyonlarını kullan.
- `range` gerçek bir liste döndürür; çok büyük aralıklar bellek kullanır.
- Varsayılan parametre, anahtar kelimeli argüman ya da isimsiz fonksiyon yok.
- Bir çağrının sonucunu doğrudan çağırmak (`make_adder(5)(3)`) desteklenmiyor. Önce değişkene ata, sonra çağır.
- `global` veya `nonlocal` yok: bir fonksiyon dıştaki değişkene atama yapamaz. Yeni değeri `return` ile döndür. Fonksiyon içinde atanan bir isim tüm çağrı boyunca yereldir; bu yüzden yerel değişkeni atadıktan sonra oku.
- Modül, `import` ya da standart kütüphane yok.
- Metinler birden fazla satıra yayılamaz.
- Atama bir deyimdir: `x = y = 1` çalışmaz ve `=` ifade içinde kullanılamaz.
- Sayılarda ondalık ayırıcı noktadır: `3,14` değil `3.14`.
- Özyineleme 1.000 iç içe çağrıyla sınırlıdır.
- Bir program tek dosyadan oluşur.

## Örnekler

| Dosya | Gösterdikleri |
|---|---|
| [`examples/hello.bibo`](examples/hello.bibo) | Değişkenler, metinler ve `print` |
| [`examples/factorial.bibo`](examples/factorial.bibo) | 5! = 120 hesaplayan bir `while` döngüsü |
| [`examples/even_or_odd.bibo`](examples/even_or_odd.bibo) | `input`, `num`, `%` ve `if` / `else` |
| [`examples/star_triangle.bibo`](examples/star_triangle.bibo) | İç içe döngüler ve metin oluşturma |
| [`examples/sum_1_to_10.bibo`](examples/sum_1_to_10.bibo) | Toplayıcı deseni, 1'den 10'a toplam |
| [`examples/fizzbuzz.bibo`](examples/fizzbuzz.bibo) | Klasik FizzBuzz ve `else if` zinciri |
| [`examples/functions.bibo`](examples/functions.bibo) | Fonksiyon tanımlama, `return`, fonksiyonu argüman olarak verme |
| [`examples/recursion.bibo`](examples/recursion.bibo) | Özyinelemeli faktöriyel ve Fibonacci |
| [`examples/closures.bibo`](examples/closures.bibo) | Closure döndüren bir fonksiyon |
| [`examples/break_continue.bibo`](examples/break_continue.bibo) | Döngüde `break` ve `continue` |
| [`examples/lists.bibo`](examples/lists.bibo) | Liste oluşturma, indeksleme, `append` ve `pop` |
| [`examples/for_loop.bibo`](examples/for_loop.bibo) | `break` ve `continue` içeren bir `for` döngüsü |
| [`examples/times_table.bibo`](examples/times_table.bibo) | `for` ve `range`: 7'ler tablosunu yazdırır |
| [`examples/todo_list.bibo`](examples/todo_list.bibo) | `input`, liste ve `for` ile etkileşimli yapılacaklar listesi |
| [`examples/string_loop.bibo`](examples/string_loop.bibo) | Metin üzerinde döngü ve metin indeksleme |
| [`examples/flexible_syntax.bibo`](examples/flexible_syntax.bibo) | `#` yorumları, serbest girinti, `elif`, satır devamı ve doğruluk değerleri |
| [`examples/repeat_and_join.bibo`](examples/repeat_and_join.bibo) | `*` ile metin ve liste tekrarı, `+` ile değer birleştirme |

```bash
python -m bibo examples/lists.bibo
```

## Performans

[`benchmarks/run_benchmarks.py`](benchmarks/run_benchmarks.py) aynı iki programı Bibo ve CPython ile çalıştırır. Aşağıdaki sonuçlar Windows'ta Python 3.11.6 ile alındı (3 çalıştırmanın en iyisi, süreç başlangıcı dahil):

| Benchmark | Bibo v0.3.0 | Bibo v0.4.0 | CPython 3.11 | Oran (v0.4.0) |
|---|---|---|---|---|
| Özyinelemeli `fib(25)` (242.785 çağrı) | 3,796 sn | 1,405 sn | 0,078 sn | ~18 kat yavaş |
| `while` döngüsü, 200.000 tur | 2,012 sn | 0,768 sn | 0,088 sn | ~9 kat yavaş |

Bibo v0.4 programları kendi bytecode'una derler ve Python ile yazılmış bir yığın sanal makinesinde çalıştırır. Derleyici sık kullanılan komut kalıplarını (`total = total + i`, `i = i + 1` gibi) tek birleşik komuta çevirir; fonksiyon çağrıları Python özyinelemesi yerine açık bir çağrı yığını kullanır. Bu değişiklikler iki benchmark'ı v0.3.0'ın ağaç-gezen yorumlayıcısına göre yaklaşık 2,7 ve 2,6 kat hızlandırdı; CPython ile aradaki fark yaklaşık 48 ve 22 kattan 18 ve 9 kata indi.

Her Bibo komutu hâlâ Python koduyla çalıştırılır; CPython ise C ile derlenmiş bytecode çalıştırır. Bu yüzden saf hesaplamada Bibo hâlâ daha yavaş. [`benchmarks/README.md`](benchmarks/README.md) içindeki sayılar her sürümden sonra yeniden ölçülür.

Bibo öğrenmek ve zamanının çoğunu girdi bekleyerek geçiren küçük script'ler için yeterli. Ağır sayısal hesaplar için henüz uygun değil.

## Proje Yapısı

```text
Bibo/
├── bibo/
│   ├── __init__.py      # paket giriş noktası ve run() kolaylığı
│   ├── __main__.py      # komut satırı: python -m bibo
│   ├── tokens.py        # token türleri
│   ├── lexer.py         # kaynak kod -> token'lar
│   ├── ast_nodes.py     # AST düğüm sınıfları
│   ├── parser.py        # token'lar -> AST
│   ├── bytecode.py      # komut kodları ve Code nesneleri
│   ├── compiler.py      # AST -> bytecode, yerel yuvalar, peephole iyileştirici
│   ├── vm.py            # yığın sanal makinesi, değerler, hazır fonksiyonlar
│   ├── repl.py          # etkileşimli kabuk
│   └── errors.py        # hata sınıfları ve hata biçimlendirme
├── examples/            # örnek Bibo programları
├── benchmarks/          # CPython ile hız karşılaştırmaları
├── tests/               # otomatik testler (unittest)
├── tools/
│   └── self_check.py    # tek komutla kontrol aracı
├── docs/
│   ├── github/          # repo ayarları, sürüm notları ve gönderi taslakları (İngilizce)
│   └── tr/              # Türkçe anlatımlar (başlangıç, test, paylaşım rehberi)
├── first_program.bibo   # yeni başlayanlar için ilk program
├── bibo.cmd             # Windows başlatıcı (REPL)
├── CHANGELOG.md         # sürümlerde nelerin değiştiği
├── README.md            # İngilizce dokümantasyon
├── README.tr.md         # bu dosya (Türkçe)
├── LICENSE              # MIT
└── .gitignore
```

## Bibo nasıl çalışır?

Kaynak kod dört aşamadan geçer:

```text
dosya.bibo -> [Lexer] -> token'lar -> [Parser] -> AST -> [Compiler] -> bytecode -> [VM] -> çıktı
```

1. Lexer (`lexer.py`) metni token'lara böler: sayılar, metinler, isimler, işleçler, anahtar kelimeler ve satır sonları. `age = 18` → `IDENT("age")`, `OP("=")`, `NUMBER(18)`, `NEWLINE`. `#` ve `//` işaretlerini yorum sayar; `( )` ve `[ ]` içindeki satır sonlarını atlar.
2. Parser (`parser.py`) token'lardan bir ağaç (AST) kurar; dilin grameri dosyanın en başında yazılı. Her düğüm bir işi temsil eder: değer atamak, fonksiyon tanımlamak, döngü çalıştırmak gibi.
3. Derleyici (`compiler.py`) AST'yi `Code` nesnelerine (`bytecode.py`) çevirir: her komut için `(opcode, argüman)` çiftlerinden oluşan düz bir liste ve her komutun kaynak satırı ile sütunu. Hangi isimlerin bir fonksiyonda yerel olduğuna derleme sırasında karar verir, yerellere yuva numarası verir ve closure'lar için dıştaki yerelleri hücrelerde saklar. Bir peephole (göz dikizleme) adımı, `total = total + i` gibi sık kalıpları birleşik komutlarla değiştirir.
4. VM (`vm.py`) bytecode'u bir operand yığınıyla çalıştırır. Her komut için bir Python fonksiyonu vardır; Bibo'nun çağrı yığınını bir Python listesinde tutar (böylece Bibo özyinelemesi Python özyinelemesini kullanmaz) ve Bibo listeleri için sıradan Python listelerini kullanır. Listeler referansla paylaşılır; `append` ve indeks ataması aynı liste nesnesini değiştirir. `print`, `len`, `range` gibi hazır fonksiyonlar da aynı dosyadadır.

Bir şey ters giderse lexer, parser ya da VM bir `BiboSyntaxError` veya `BiboRuntimeError` fırlatır. `errors.py` bunu dosya, satır, sütun, kaynak satırı ve hatalı karakterin altındaki bir `^` ile biçimlendirir.

## Test Etme

Proje klasöründe:

```bash
python tools/self_check.py                                 # tek komutla kontrol
python -m unittest                                         # 344 testin hepsi, ~3-4 saniye
python -m unittest tests.test_bibo.TestFlexibleSyntax -v   # esnek sözdizimi testleri
python -m unittest tests.test_bibo.TestBytecodeFusion -v   # birleşik bytecode komutları
python -m bibo examples/lists.bibo                         # tek bir örneği çalıştır
python -m bibo                                             # REPL'i aç
python benchmarks/run_benchmarks.py                        # CPython ile hızı karşılaştır
```

Testler aritmetiği, metinleri, değişkenleri, mantığı, `if` / `else if`, `while`, fonksiyonları, closure'ları, kapsamları, `break` / `continue`'yu, listeleri, indekslemeyi, `for` döngülerini, liste fonksiyonlarını, sözdizimi ve çalışma zamanı hatalarını, REPL'i, tüm örnek dosyaları, benchmark çıktılarını ve komut satırını denetler. v0.4 testleri ayrıca `#` yorumlarını, `elif`'i, satır devamını, doğruluk değerlerini, karışık `+` ve `*` işlemlerini, bütün birleşik komutları, yerel değişken kuralını ve REPL devamını kapsar.

Türkçe anlatımlar: [`docs/tr/getting-started.md`](docs/tr/getting-started.md) (sıfırdan başlangıç) ve [`docs/tr/testing-guide.md`](docs/tr/testing-guide.md) (test etme + küçük alıştırmalar).

## Yol Haritası

| Sürüm | Hedef | Durum |
|---|---|---|
| **v0.1.0** | Çekirdek dil: değişkenler, ifadeler, `if` / `else if` / `else`, `while`, hazır fonksiyonlar, REPL, testler, dokümanlar | Bitti |
| **v0.2.0** | Fonksiyonlar ve akış kontrolü: `fn`, `return`, yerel kapsamlar, closure'lar, özyineleme, `break`, `continue` | Bitti |
| **v0.3.0** | Listeler ve döngüler: `[1, 2, 3]`, indeksleme, `for x in list { ... }`, `append`, `pop`, `range`, metin indeksleme | Bitti |
| **v0.4.0** | Esnek sözdizimi, daha rahat işlemler, bytecode derleyici ve yığın sanal makinesi | Bitti |
| **v0.5.0** | Veri ve modüller: sözlükler, daha fazla metin fonksiyonu, `import`, standart kütüphane | Sırada |
| **v0.6.0** | Araçlar: paketleme (`pip install`), `bibo` komutu, editör sözdizimi desteği, web oyun alanı | Planlandı |
| **v1.0.0** | Kararlı dil ve eksiksiz dokümantasyon | Uzun vadeli hedef |

## Katkı

Hata bildirimleri, sorular ve pull request'ler memnuniyetle karşılanır. Bir değişiklik göndermek istersen:

- Önce `python -m unittest` çalıştır; yeni davranış için test ekle.
- Kodu sade tut. `bibo/` içindeki dosyalar baştan sona okunacak şekilde yazıldı.
- Neyi neden değiştirdiğini ve nasıl test ettiğini kendi cümlelerinle anlat.

### Kendi kopyanı GitHub'da yayınlamak

```bash
git remote add origin https://github.com/axdeshwid/bibo.git
git push -u origin main
```

## Lisans

MIT. Ayrıntılar için [LICENSE](LICENSE).
