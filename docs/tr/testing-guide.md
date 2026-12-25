# Bibo'yu kendin test etme rehberi

> Bibo'yu hiç kullanmadıysan ve "nereden başlayacağım?" diyorsan önce [getting-started.md](getting-started.md) rehberine bak. Buradaki rehber test etme ve alıştırmalar için.

Bu rehber Bibo'yu kendi bilgisayarında adım adım denemen için yazıldı. Terminali `Bibo` klasöründe aç (örnek: `cd C:\Bibo`) ve sırayla ilerle. Her komutun beklenen çıktısı yanında yazıyor.

## 1. Tek komutla kontrol

```powershell
python tools/self_check.py
```

Bu script sırayla Python sürümünü, 344 otomatik testi, dilin özelliklerini (v0.4.0 dahil), örnek dosyaları ve REPL'i kontrol eder. Her satırın başında `[OK]` görürsen iş tamamdır:

```text
Bibo 0.4.0 - self check
========================================

1) Python version
  [OK]   Python 3.11.6 (3.10 or newer required)
...
All good! Bibo works.
```

Bir satırda `[FAIL]` görürsen ayrıntı için `python -m unittest` çalıştır.

## 2. Otomatik testleri kendin çalıştır

```powershell
python -m unittest
```

Son satırlarda `Ran 344 tests in ...` ve `OK` görmelisin. Tek bir grubu görmek istersen:

```powershell
python -m unittest tests.test_bibo.TestLists -v          # liste testleri
python -m unittest tests.test_bibo.TestForLoops -v       # for döngüsü testleri
python -m unittest tests.test_bibo.TestFunctions -v      # fonksiyon testleri
python -m unittest tests.test_bibo.TestFlexibleSyntax -v # esnek sözdizimi testleri
python -m unittest tests.test_bibo.TestTruthiness -v     # koşul ve mantık testleri
python -m unittest tests.test_bibo.TestMixedOperators -v # metin birleştirme ve tekrar
```

Testler `tests/test_bibo.py` dosyasında. Kendi testini eklemek için dosyanın sonundaki `if __name__ == "__main__":` satırının üstüne şunu ekle:

```python
class TestMyExtras(unittest.TestCase):
    def test_sum_of_squares(self):
        source = (
            "total = 0\n"
            "for n in range(1, 5) {\n"
            "    total = total + n * n\n"
            "}\n"
            "print(total)\n"
        )
        self.assertEqual(run_source(source), "30\n")
```

Sonra sadece kendi testini çalıştır:

```powershell
python -m unittest tests.test_bibo.TestMyExtras -v
```

Beklenen sonuç: `test_sum_of_squares ... ok` ve `OK`. Testi kasten bozup (`"30\n"` yerine `"31\n"` yazıp) kırmızı bir `FAIL` görmeyi de dene; testlerin nasıl çalıştığını böyle anlarsın.

## 3. Yeni örnekleri çalıştır (v0.4.0)

Önce serbest sözdizimini ve yeni işlemleri gösteren iki örneği dene:

```powershell
python -m bibo examples/flexible_syntax.bibo
python -m bibo examples/repeat_and_join.bibo
```

`flexible_syntax.bibo` çıktısı:

```text
Hello, Bibo! Age: 7
Grade: B
Numbers: [3, 12]
The list is empty.
Text is truthy: true
```

`repeat_and_join.bibo` çıktısı (ilk ve üçüncü satır 24 tireden oluşur):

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

v0.3.0'dan gelen örnekler de çalışmaya devam ediyor:

```powershell
python -m bibo examples/lists.bibo
```

```text
["apple", "banana", "cherry"]
apple cherry
["apple", "blueberry", "cherry"] 3 date
```

```powershell
python -m bibo examples/for_loop.bibo
python -m bibo examples/string_loop.bibo
python -m bibo examples/times_table.bibo
```

Beklenen çıktılar: `sum: 8`, `programming has 3 vowels` (bir satır daha), 7'ler tablosu (10 satır).

Etkileşimli örnek:

```powershell
python -m bibo examples/todo_list.bibo
```

Sırayla `süt al`, `list`, `done` yaz. Göreceğin çıktı:

```text
> Added: süt al
> - süt al
> TODO: süt al
```

## 4. REPL'de kendin dene

```powershell
python -m bibo
```

Şunları yazıp Enter'a bas:

```text
bibo> numbers = [3, 1, 2]
bibo> append(numbers, 5)
bibo> numbers[0]
3
bibo> for n in numbers {
  ...     print(n * 10)
  ... }
30
10
20
50
bibo> numbers[-1]
5
bibo> fn add(a, b) {
  ...     return a + b
  ... }
bibo> add(2, 3)
5
```

v0.4 ile REPL'de şunları da dene:

```text
bibo> 1 +
  ... 2 * 3
7
bibo> yas =
  ... 20
bibo> if yas >= 18 { print("Yetişkin") } elif [] { print("boş") } else { print("Genç") }
Yetişkin
bibo> "ab" * 3
"ababab"
bibo> "Yas: " + 18
"Yas: 18"
bibo> not 0
true
bibo> 0 or "yedek"
"yedek"
bibo> # bu bir yorum, bir şey yazmaz
bibo>
```

`1 +` satırı işlemle bittiği için REPL `...` ile devam satırı ister. `elif` ya da `else` kısmını `}` ile aynı satıra yazmayı unutma. Çıkmak için Ctrl+D (Windows'ta Ctrl+Z, sonra Enter).

## 5. Kendi programını yaz

`Bibo` klasöründe `deneme.bibo` adında bir dosya oluştur (ya da `first_program.bibo` dosyasını kopyala) ve içine şunu yaz:

```bibo
// deneme.bibo - ilk kendi programım
isimler = ["Axdesh", "Bibo", "Dünya"]

for isim in isimler {
    print("Merhaba", isim + "!")
}
```

Çalıştır:

```powershell
python -m bibo deneme.bibo
```

```text
Merhaba Axdesh!
Merhaba Bibo!
Merhaba Dünya!
```

## 6. Hataları bilerek yap

Hata mesajlarının nasıl göründüğünü görmek için bunları dene. Her biri dosya, satır, sütun ve `^` işaretçisi gösterir:

| Yazdığın kod | Beklenen hata |
|---|---|
| `print([1, 2][5])` | `RuntimeError: List index 5 is out of range for a list of length 2.` |
| `print("abc"[3])` | `RuntimeError: String index 3 is out of range for a string of length 3.` |
| `for x in 5 { }` | `RuntimeError: 'for' can only loop over a list or a string, but got a number.` |
| `s = "abc"` / `s[0] = "x"` | `RuntimeError: Strings cannot be changed. Index assignment works only on lists.` |
| `x = y = 1` | `SyntaxError: Chained assignment is not supported. Assign one variable at a time.` |
| `print([1] + 1)` | `RuntimeError: '+' cannot combine a list and a number. Use two numbers, two lists, or a string to join values as text.` |
| `print(true + 1)` | `RuntimeError: '+' cannot combine a boolean and a number. Use two numbers, two lists, or a string to join values as text.` |
| `print("a" * 1.5)` | `RuntimeError: '*' cannot repeat a value 1.5 times. Use a whole number.` |
| `fn f() { print(x) \n x = 1 }` / `f()` | `RuntimeError: Variable 'x' is not defined yet. Assign it before reading it.` |
| `print("abc" - 1)` | `RuntimeError: '-' needs two numbers, but got a string and a number.` |

## 7. Küçük alıştırmalar

Önce kendin çözmeyi dene, sonra çözüme bak.

1. `range(1, 6)` ile 1'den 5'e kadar sayıların karelerini topla. Beklenen çıktı: `55`.
2. `[4, 9, 2, 7]` listesindeki en büyük sayıyı `for` ile bul. Beklenen çıktı: `9`.
3. `[1, 2, 3, 4]` listesini ters çevirip yeni bir listede tut. Beklenen çıktı: `[4, 3, 2, 1]`.
4. `"merhaba"` kelimesindeki sesli harf sayısını bul (`a, e, i, o, u`). Beklenen çıktı: `3`.
5. `[1, 2, 3, 4, 5, 6]` listesini çiftler ve tekler olarak iki yeni listeye ayır. Beklenen çıktı: `çiftler: [2, 4, 6]` ve `tekler: [1, 3, 5]`.
6. Bir liste alıp elemanlarının toplamını döndüren `toplam(items)` fonksiyonunu yaz. `print(toplam([10, 20, 30]))` → `60`.
7. `*` ile tekrar kullanarak tek satırda `abababcdcd` yazdır. (İpucu: `"ab" * 3` ve `"cd" * 2`.)
8. `nota(score)` fonksiyonu `elif` kullanarak 90 ve üzeri için `"A"`, 70 ve üzeri için `"B"`, altı için `"C"` döndürsün. `print(nota(85), nota(95), nota(40))` → `B A C`.

<details>
<summary>1. alıştırmanın çözümü</summary>

```bibo
total = 0
for n in range(1, 6) {
    total = total + n * n
}
print(total)
```
</details>

<details>
<summary>2. alıştırmanın çözümü</summary>

```bibo
numbers = [4, 9, 2, 7]
biggest = numbers[0]
for n in numbers {
    if n > biggest {
        biggest = n
    }
}
print(biggest)
```
</details>

<details>
<summary>3. alıştırmanın çözümü</summary>

```bibo
items = [1, 2, 3, 4]
reversed_items = []
for item in items {
    reversed_items = [item] + reversed_items
}
print(reversed_items)
```
</details>

<details>
<summary>4. alıştırmanın çözümü</summary>

```bibo
word = "merhaba"
count = 0
for letter in word {
    if letter == "a" or letter == "e" or letter == "i" or letter == "o" or letter == "u" {
        count = count + 1
    }
}
print(count)
```
</details>

<details>
<summary>5. alıştırmanın çözümü</summary>

```bibo
numbers = [1, 2, 3, 4, 5, 6]
evens = []
odds = []

for n in numbers {
    if n % 2 == 0 {
        append(evens, n)
    } else {
        append(odds, n)
    }
}

print("çiftler:", evens)
print("tekler:", odds)
```
</details>

<details>
<summary>6. alıştırmanın çözümü</summary>

```bibo
fn toplam(items) {
    total = 0
    for n in items {
        total = total + n
    }
    return total
}

print(toplam([10, 20, 30]))
```
</details>

<details>
<summary>7. alıştırmanın çözümü</summary>

```bibo
print("ab" * 3 + "cd" * 2)
```
</details>

<details>
<summary>8. alıştırmanın çözümü</summary>

```bibo
fn nota(score) {
    if score >= 90 {
        return "A"
    } elif score >= 70 {
        return "B"
    } else {
        return "C"
    }
}

print(nota(85), nota(95), nota(40))
```
</details>

## 8. Bir şey ters giderse

- `python` komutu tanınmıyorsa `py` dene: `py -m bibo`, `py -m unittest`.
- Komutları `Bibo` klasörünün içinde çalıştırdığından emin ol.
- Hata mesajının tamamını okumadan geçme; satır ve sütun numarası sorunun tam yerini gösterir.
- `python -m unittest` kırmızıysa hangi testin kırıldığını görmek için `-v` ekle ve son satırları oku.
