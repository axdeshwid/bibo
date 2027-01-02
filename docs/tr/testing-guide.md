# Bibo'yu kendin test etme rehberi

> Bibo'yu hiç kullanmadıysan ve "nereden başlayacağım?" diyorsan önce [getting-started.md](getting-started.md) rehberine bak. Buradaki rehber test etme ve alıştırmalar için.

Bu rehber Bibo'yu kendi bilgisayarında adım adım denemen için yazıldı. Terminali `Bibo` klasöründe aç (örnek: `cd C:\Bibo`) ve sırayla ilerle. Her komutun beklenen çıktısı yanında yazıyor. Bütün örneklerin tam kodu ve çıktısı ayrıca [`examples.md`](examples.md) sayfasında.

## 1. Tek komutla kontrol

```powershell
python tools/self_check.py
```

Bu script sırayla Python sürümünü, 1324 otomatik testi, dilin özelliklerini (v0.5'ten modüller ve standart kütüphane, v0.6'dan map'ler, dilimleme, `try` / `catch`, f-string'ler ve dosyalar, v0.8'den `web` modülü, v0.9'dan şablonlar, statik dosyalar, oturumlar ve `sqlite`, v0.11'den kümeler, bit düzeyi işlemler, `finally` ile `json` ve `time`, v0.12'den gövde sınırı, CSRF, `for-else` ve şifre yardımcıları dahil), örnek dosyaları, Bibo'nun kendi ürettiği proje sitesinin derlemesini ve REPL'i kontrol eder. Her satırın başında `[OK]` görürsen iş tamamdır:

```text
Bibo 2.2.0 - self check
========================================

1) Python version
  [OK]   Python 3.11.6 (3.10 or newer required)
...
All good! Bibo works.
```

Bir satırda `[FAIL]` görürsen ayrıntı için `.\bibo.cmd test` (ya da `python -m bibo test`) çalıştır.

VS Code eklentisinin yardımcı fonksiyonlarının ayrı kontrolleri de var. Node.js kuruluysa şunu çalıştır:

```powershell
node tools/test_vscode_extension.js
```

On dört `ok` satırı ve `All 14 extension checks passed.` görmelisin. Bu kontroller başlatıcıyı (`bibo.cmd`) bulmayı, PATH'te `bibo` aramayı, boşluk ya da kesme işareti olan yolları tırnaklamayı, Code Runner ayarının varlığını, paket meta verilerini, ikonu ve `.bibo` dosya ikonu tanımlarını dener; VS Code'un açık olmasına gerek yoktur.

## 2. Otomatik testleri kendin çalıştır

```powershell
.\bibo.cmd test
```

Son satırlarda `Ran 1324 tests in ...` ve `OK` görmelisin. Bibo'nun kendi test komutu budur; `pip install .` ile kurduysan `bibo test`, kurmadan Windows'ta `bibo.cmd test`, Linux/macOS'ta ya da kaynak klasörde `python -m bibo test` aynı işi yapar. Tek bir grubu ya da tek bir testi görmek istersen:

```powershell
.\bibo.cmd test tests.test_bibo.TestLists -v           # liste testleri
.\bibo.cmd test tests.test_bibo.TestForLoops -v        # for döngüsü testleri
.\bibo.cmd test tests.test_bibo.TestFunctions -v       # fonksiyon testleri
.\bibo.cmd test tests.test_bibo.TestFlexibleSyntax -v  # esnek sözdizimi testleri
.\bibo.cmd test tests.test_bibo.TestTruthiness -v      # koşul ve mantık testleri
.\bibo.cmd test tests.test_bibo.TestMixedOperators -v  # metin birleştirme ve tekrar
.\bibo.cmd test tests.test_bibo.TestModules -v         # modüller ve import
.\bibo.cmd test tests.test_bibo.TestStandardLibrary -v # standart kütüphane
.\bibo.cmd test tests.test_bibo.TestErrorBuiltin -v    # error() hazır fonksiyonu
.\bibo.cmd test v06 -v                                 # v0.6: map, try/catch, f-string, dosya ...
.\bibo.cmd test v07 -v                                 # v0.7: hızlı arka uç, VM eşdeğerliği, CLI seçenekleri
.\bibo.cmd test v08 -v                                 # v0.8: web handle/sunucu, şablon, JSON, defter, fetch
.\bibo.cmd test v09 -v                                 # v0.9: şablonlar, statik, oturum, yükleme, sqlite, notes sitesi
.\bibo.cmd test v10 -v                                 # yardımcılar, komutlar ve hızlı arka uç regresyon testleri
.\bibo.cmd test v11 -v                                 # bit düzeyi, kümeler, dilim adımı, finally, json ve time
.\bibo.cmd test v12 -v                                 # gövde sınırı, CSRF, for-else, şifre ve dosya yardımcıları
.\bibo.cmd test website -v                             # proje sitesi: Bibo ile derleme, önizlemeler, kaynaklar, Pages workflow
.\bibo.cmd run --emit-python examples/hello.bibo       # hızlı arka ucun ürettiği Python kodu
.\bibo.cmd run --vm examples/hello.bibo                # referans VM ile çalıştır
.\bibo.cmd serve examples/web/hello_site.bibo 8080     # küçük web örneğini başlat
.\bibo.cmd serve examples/web/notes_site.bibo 8080     # tam not defteri sitesini başlat
.\bibo.cmd run docs/website/site.bibo build _site           # GitHub Pages sitesini Bibo ile derle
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

## 3. Yeni örnekleri çalıştır (v0.5.0)

Önce standart kütüphaneyi gösteren örneği dene:

```powershell
python -m bibo examples/modules.bibo
```

Beklenen çıktı:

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

`text` modülüyle kelime sayan örnek:

```powershell
python -m bibo examples/word_stats.bibo
```

```text
Sentence: Bibo has a compiler and its own virtual machine
Words: 9
Longest word: compiler (8 letters)
Reversed: enihcam lautriv nwo sti dna relipmoc a sah obiB
Upper: BIBO HAS A COMPILER AND ITS OWN VIRTUAL MACHINE
```

Ve klavyeden tahmin aldığı için `input` bekleyen küçük oyun:

```powershell
python -m bibo examples/guess_number.bibo
```

Sırayla `99`, `40`, `70`, `95` yaz (her birinden sonra Enter). Göreceğin çıktı:

```text
I picked a number from 1 to 100. Can you guess it?
Your guess: Too high.
Your guess: Too low.
Your guess: Too low.
Your guess: Correct! You needed 4 tries.
```

Oyun gizli sayıyı `random.seed(7)` ile seçiyor; bu yüzden her çalıştırmada aynı sayı gelir. `guess_number.bibo` dosyasındaki 7'yi değiştirip farklı bir sayıyla oynayabilirsin.

Önceki sürümlerden gelen örnekler de çalışmaya devam ediyor. Önce serbest sözdizimini ve işlemleri gösteren iki örnek:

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

### v0.6.0 örnekleri

```powershell
python -m bibo examples/maps.bibo
```

```text
Ada: 90
Sam: 80
Lee: 84
Kai: 88
names: ["Ada", "Sam", "Lee", "Kai"]
average: 85.5
```

```powershell
python -m bibo examples/word_frequency.bibo
```

```text
and: 2
bird: 1
cat: 1
dog: 1
the: 3
```

```powershell
python -m bibo examples/try_catch.bibo
```

```text
5
Cannot divide: Division by zero is not allowed.
null
```

Yeni özellikleri kendin de deneyebilirsin: `try { print(1 / 0) } catch e { print(e) }` yazıp çalıştır ya da `python -m unittest tests.test_v06 -v` ile v0.6 testlerini gör.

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

v0.5 ile modülleri de REPL'de dene:

```text
bibo> import math
bibo> math.floor(2.9)
2
bibo> from text import upper
bibo> upper("bibo")
"BIBO"
bibo> import lists
bibo> lists.sum([1, 2, 3])
6
```

`import` satırı bir şey yazdırmaz; sonraki satırda modülün üyelerini kullanırsın. `1 +` satırı işlemle bittiği için REPL `...` ile devam satırı ister. `elif` ya da `else` kısmını `}` ile aynı satıra yazmayı unutma. Çıkmak için Ctrl+D (Windows'ta Ctrl+Z, sonra Enter).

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
| `for x in 5 { }` | `RuntimeError: 'for' can only loop over a list, a string or a map, but got a number.` |
| `s = "abc"` / `s[0] = "x"` | `RuntimeError: Strings cannot be changed. Index assignment works only on lists.` |
| `x = y = 1` | `SyntaxError: Chained assignment is not supported. Assign one variable at a time.` |
| `print([1] + 1)` | `RuntimeError: '+' cannot combine a list and a number. Use two numbers, two lists, or a string to join values as text.` |
| `print(true + 1)` | `RuntimeError: '+' cannot combine a boolean and a number. Use two numbers, two lists, or a string to join values as text.` |
| `print("a" * 1.5)` | `RuntimeError: '*' cannot repeat a value 1.5 times. Use a whole number.` |
| `fn f() { print(x) \n x = 1 }` / `f()` | `RuntimeError: Variable 'x' is not defined yet. Assign it before reading it.` |
| `print("abc" - 1)` | `RuntimeError: '-' needs two numbers, but got a string and a number.` |
| `import nope` | `RuntimeError: Module 'nope' was not found. Use a standard library module (lists, math, random, text) or put nope.bibo in the program folder.` |
| `import math` / `math.nope` | `RuntimeError: Module 'math' has no member 'nope'. Available: abs, ceil, clamp, e, factorial, floor, gcd, max, min, pi, power, round, sqrt.` |
| `import math` / `math.sqrt(-1)` | `RuntimeError: math.sqrt needs a number that is 0 or more, but got -1.` (dosya olarak `bibo\lib\math.bibo` görünür) |
| `import math` / `math.sqrt("x")` | `RuntimeError: math.sqrt needs a number, but got string.` |
| `import text` / `text._lowercase` | `RuntimeError: Module 'text' has no member '_lowercase'. Names starting with '_' are private to the module.` |
| `error("stop")` | `RuntimeError: stop` |
| `import math` / `math.pi = 3` | `SyntaxError: You can only assign to a variable, a list element or a map entry.` |

## 7. Küçük alıştırmalar

Önce kendin çözmeyi dene, sonra çözüme bak. 9-13 numaralı alıştırmalar modüller ve standart kütüphaneyle ilgili.

1. `range(1, 6)` ile 1'den 5'e kadar sayıların karelerini topla. Beklenen çıktı: `55`.
2. `[4, 9, 2, 7]` listesindeki en büyük sayıyı `for` ile bul. Beklenen çıktı: `9`.
3. `[1, 2, 3, 4]` listesini ters çevirip yeni bir listede tut. Beklenen çıktı: `[4, 3, 2, 1]`.
4. `"merhaba"` kelimesindeki sesli harf sayısını bul (`a, e, i, o, u`). Beklenen çıktı: `3`.
5. `[1, 2, 3, 4, 5, 6]` listesini çiftler ve tekler olarak iki yeni listeye ayır. Beklenen çıktı: `çiftler: [2, 4, 6]` ve `tekler: [1, 3, 5]`.
6. Bir liste alıp elemanlarının toplamını döndüren `toplam(items)` fonksiyonunu yaz. `print(toplam([10, 20, 30]))` → `60`.
7. `*` ile tekrar kullanarak tek satırda `abababcdcd` yazdır. (İpucu: `"ab" * 3` ve `"cd" * 2`.)
8. `nota(score)` fonksiyonu `elif` kullanarak 90 ve üzeri için `"A"`, 70 ve üzeri için `"B"`, altı için `"C"` döndürsün. `print(nota(85), nota(95), nota(40))` → `B A C`.
9. `import math` kullanarak `math.factorial(6)` ve `math.gcd(84, 30)` sonuçlarını yazdır. Beklenen çıktı: `720 6`.
10. `text.words` ile `"Bibo is fun to learn"` cümlesindeki kelime sayısını bul. Beklenen çıktı: `5`.
11. `lists.sort` ve `lists.unique` ile `[3, 1, 2, 3, 1]` listesinin sıralı ve benzersiz hallerini yazdır. Beklenen çıktı: `[1, 1, 2, 3, 3]` ve `[3, 1, 2]`.
12. `random.seed(7)` çağırıp `random.randint(1, 6)` ile üç zar at. Beklenen çıktı: `5 1 5`.
13. Kendi modülünü yaz: `kendi.bibo` dosyasına `fn kare(x) { return x * x }` koy; başka bir dosyada `import kendi` deyip `print(kendi.kare(5))` yazdır. Beklenen çıktı: `25`.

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

<details>
<summary>9. alıştırmanın çözümü</summary>

```bibo
import math
print(math.factorial(6), math.gcd(84, 30))
```
</details>

<details>
<summary>10. alıştırmanın çözümü</summary>

```bibo
import text
print(len(text.words("Bibo is fun to learn")))
```
</details>

<details>
<summary>11. alıştırmanın çözümü</summary>

```bibo
import lists
numbers = [3, 1, 2, 3, 1]
print(lists.sort(numbers))
print(lists.unique(numbers))
```
</details>

<details>
<summary>12. alıştırmanın çözümü</summary>

```bibo
import random
random.seed(7)
print(random.randint(1, 6), random.randint(1, 6), random.randint(1, 6))
```
</details>

<details>
<summary>13. alıştırmanın çözümü</summary>

`kendi.bibo`:

```bibo
fn kare(x) {
    return x * x
}
```

`deneme.bibo` (aynı klasörde):

```bibo
import kendi
print(kendi.kare(5))
```
</details>

## 8. Kurulum dosyasını dene (isteğe bağlı)

Kurulum dosyasını kendin oluşturmak için:

```powershell
python tools/build_installer.py
```

Bu komut iki dosya oluşturur: `dist\BiboSetup.exe` ve içine gömülen VS Code eklentisi `dist\bibo-0.8.1.vsix`. Sadece eklentiyi yeniden derlemek için `python tools/build_vscode_extension.py` yeterlidir.

Denemek için:

1. `dist\BiboSetup.exe` dosyasına çift tıkla. Başlığında gerçek Bibo `[B]` logosu olan Python kurulumuna benzeyen sihirbaz açılır: ilk sayfada **Install Now** ile varsayılan kurulumu başlatabilir ya da **Customize installation** > **Optional Features** / **Advanced Options** sayfalarından eklentiyi, PATH'i, Başlat menüsü kısayolunu ve klasörü seçebilirsin. Kurulum Python 3.10 veya üzerinin kurulu olup olmadığını kontrol eder, Bibo'yu `%LOCALAPPDATA%\Programs\Bibo` klasörüne kurar, PATH'e ekler, Başlat menüsüne kısayol koyar ve Windows Ayarlar → Yüklü uygulamalar listesine **Bibo Language 2.12.2** olarak kaydolur (`bibo` diye aratınca çıkar). Bilgisayarda VS Code varsa (stable ya da Insiders) **Optional Features** sayfasında "Bibo extension for VS Code" işaretli gelir ve eklenti VS Code'a kurulur; istemiyorsan işareti kaldır.
2. **Yeni** bir terminal aç (eski terminal PATH değişikliğini görmez) ve şunları dene:

```powershell
bibo --version
bibo examples\hello.bibo
bibo
```

3. Kaldırmak için Windows Ayarlar → Yüklü uygulamalar → Bibo Language 2.12.2 → Kaldır yolunu kullan ya da `%LOCALAPPDATA%\Programs\Bibo\uninstall.exe` dosyasını çalıştır. Kaldırıcı, eklentiyi de VS Code'dan siler ve Yüklü uygulamalar kaydını temizler.

### VS Code eklentisini dene

Kurulumdan sonra VS Code açıksa kapatıp yeniden aç (ya da Ctrl+Shift+P → **Developer: Reload Window**). `first_program.bibo` ya da `examples\hello.bibo` dosyasını aç:

- Gezgin'de `.bibo` dosyası, `.py` dosyalarındaki Python logosu gibi Bibo `[B]` ikonuyla görünür.
- Anahtar kelimeler, metinler, sayılar ve yorumlar renklenir.
- Düzenleyici başlığında bir oynat düğmesi (üçgen) çıkar. Tıkla: dosya kaydedilir ve `Bibo: hello.bibo` adlı yeni bir terminalde çalışır. `examples\guess_number.bibo` gibi `input()` kullanan bir programı da bu düğmeyle çalıştırabilirsin; terminal cevap yazman için açık kalır.
- Ctrl+Shift+P ile komut paletini açıp **Bibo: Open Bibo REPL** komutunu çalıştırırsan `Bibo REPL` adlı terminalde etkileşimli kabuk açılır.
- Gezgin'de bir `.bibo` dosyasına sağ tıklayıp **Run Bibo File** ile de çalıştırabilirsin.

Code Runner kuruluysa `.bibo` dosyası açtığında Bibo eklentisi, kullanıcı ayarlarına `code-runner.executorMapByFileExtension` içinde `".bibo": "bibo"` girdisini ekler ve bir bilgi mesajı gösterir. Bundan sonra Code Runner'ın **Run Code** düğmesi de dosyayı çalıştırır. Denemek için: VS Code'u yeniden yükle, bir `.bibo` dosyası aç, Ctrl+Shift+P → **Preferences: Open User Settings (JSON)** ile `"code-runner.executorMapByFileExtension"` içinde `".bibo": "bibo"` satırını gör ve Code Runner'ın **Run Code** düğmesine bas. Code Runner varsayılan olarak Output panelinde çalıştırdığı için `input()` orada çalışmaz; `guess_number.bibo` gibi programlarda Bibo'nun oynat düğmesini kullan ya da Code Runner ayarlarında `code-runner.runInTerminal` seçeneğini aç. Kendi `.bibo` girdisini önceden yazdıysan eklenti ona dokunmaz.

Bibo hiç kurulu değilse (yalnızca VS Code eklentisi kuruluysa) oynat düğmesi ve **Bibo: Open Bibo REPL** komutu, indirme bağlantısını yazan bir uyarı ve **Open download page** düğmesi gösterir.

Eklentiyi elle de kurabilirsin:

```powershell
code --install-extension dist\bibo-0.8.1.vsix
```

VS Code içinde **Extensions: Install from VSIX...** komutuyla `dist\bibo-0.8.1.vsix` dosyasını seçmek de olur. Kaldırmak için `code --uninstall-extension axdeshwid.bibo` ya da Extensions listesinden kaldırma yeterlidir.

Sessiz kurulumu başka bir klasöre, PATH ve kayıt defterine dokunmadan da deneyebilirsin. `/NOVSCODE` eklentiyi kurmaz, böylece kendi VS Code'un değişmez:

```powershell
$test = Join-Path $env:TEMP "bibo-install-test"
Start-Process "dist\BiboSetup.exe" -ArgumentList "/S", "/D=$test", "/NOPATH", "/NOSTARTMENU", "/NOREG", "/NOVSCODE" -Wait
& "$test\bibo.cmd" --version
Start-Process "$test\uninstall.exe" -ArgumentList "/UNINSTALL", "/S", "/D=$test", "/NOVSCODE" -Wait
```

İlk komut kurulumun bitmesini bekler; `bibo.cmd --version` `Bibo 2.1.0` yazmalı. Son komut kaldırıcıyı çalıştırır ve birkaç saniye içinde test klasörü silinir. Kurulumu `/NOREG` ile yaptığımız için kayıt defterinde kayıtlı bir klasör yok; bu yüzden kaldırıcıya klasörü `/D=$test` ile tekrar söylüyoruz. Sessiz kurulum başarısız olursa hata `%TEMP%\BiboSetup-error.log` dosyasına yazılır.

Eklentinin otomatik kurulumunu da denemek istersen aynı komutlardan `/NOVSCODE` seçeneğini çıkar. Kurulumdan sonra `code --list-extensions --show-versions` çıktısında `axdeshwid.bibo@0.8.0` görünür; kaldırıcı çalıştıktan sonra bu satır kaybolur. Bu deneme eklentiyi kendi VS Code'una kurup kaldırır.

## 9. Site ve gerçek VS Code testleri

Siteyi derledikten sonra HTML, erişilebilirlik, yerel bağlantı ve dış bağlantı kontrolünü çalıştırabilirsin:

```powershell
python -m bibo run docs/website/site.bibo build _site
python tools/check_site.py _site --external
```

`tools/check_site.py`, `code/` altındaki kopya şablonlar dışındaki tüm HTML sayfalarını denetler: doctype, `lang`, charset, viewport, başlık, açıklama, tek `<main id="main-content">`, içerik sayfalarında tek `<h1>`, skip link, canonical/`og:url`, 404 `noindex`, benzersiz id, görsel `alt`, iframe başlığı, bağlantı ve düğme erişilebilir adları, ARIA referansları, form etiketleri, pozitif tabindex ve `target="_blank"` için `rel=noopener`. Yerel bağlantı, çapa ve varlıkları, kendi sitesine ait mutlak adresleri ve GitHub repo bağlantılarını yerel kopyaya karşı doğrular; diğer dış adresleri yeniden denemeli olarak ister. `--all-external` tüm dış adresleri ağ üzerinden dener. CI ve Website iş akışı bu kontrolü yayından önce çalıştırır.

Gerçek VS Code Extension Host testi `tools/vscode-test/` klasöründedir:

```powershell
cd tools\vscode-test
npm ci
npm test
```

Linux CI'da `xvfb-run -a npm test` ile çalışır. Test gerçek VS Code içinde eklentiyi etkinleştirir, `bibo` dilini açar, `bibo.runFile` ve `bibo.openRepl` komutlarını çalıştırır ve `Bibo: hello.bibo` ile `Bibo REPL` terminallerinin açıldığını doğrular. `@vscode/test-electron` yalnızca test bağımlılığıdır; Bibo çalışma zamanına ve `.vsix` paketine girmez.

Bellek (RSS), web throughput/gecikme, şablon ve SQLite çalışma zamanı benchmark'larını çalıştırıp performans kapısından geçirmek için:

```powershell
python tools/benchmarks/run_runtime_benchmarks.py --repeats 3 --warmups 1 --json tools/benchmarks/results/runtime-ci.json
python tools/benchmarks/check_regression.py tools/benchmarks/results/runtime-ci.json --json-out tools/benchmarks/results/runtime-gate.json
```

`check_regression.py`, `tools/benchmarks/performance_gate.json` içindeki statik eşikleri ve aynı platforma ait `v2.0.0-runtime-*.json` taban çizgisini kullanır. Gürültüye dayanıklı olması için bir metrik ancak taban çizgisini aynı anda tüm toleranslarda aşarsa hata sayılır: 2 kat faktör, 8 MAD sapması ve mutlak gürültü tabanı. CI Ubuntu'da benchmark'ları çalıştırır, kapıyı uygular ve `runtime-ci.json` ile `runtime-gate.json` dosyalarını GitHub Actions artifact'i olarak saklar.

### v2.1.0 araçları: biçimlendirici, dil sunucusu ve fuzzing

```bash
bibo fmt --check examples/hello.bibo     # biçim denetimi; bibo fmt dosyayı düzenler
bibo lsp                                 # stdio üzerinde dil sunucusu (VS Code eklentisi otomatik başlatır)
python tools/fuzz.py --iterations 100 --seed 1
ruff check . && mypy                     # lint ve tip denetimi (pip install ruff mypy)
```

`bibo fmt --stdin` standart girdiyi biçimlendirip yazar. `bibo lint` kullanılmayan import/değişken, ulaşılamayan kod, hazır fonksiyon gölgeleme ve yinelenen map anahtarlarını bildirir (`--json` ve `--stdin` destekler). Bir Bibo projesinde `tests/test_*.bibo` dosyaları `bibo test` ile `test(name, fn)`, `assert_equal` ve arkadaşları kullanılarak çalıştırılır. `tools/build_package.py` tekerlek ve kaynak paketi üretir; site tarayıcı oyun alanına sahiptir. `tools/fuzz.py` kayıtlı corpus (`tests/fuzz_corpus.json`), üretilen programlar ve mutasyonları iki motorda karşılaştırır; hata bulursa `--update-corpus` ile corpus'a eklenebilir. CI'da `lint` ve `fuzz` işleri ayrıca çalışır.

## 10. Bir şey ters giderse

- `python` komutu tanınmıyorsa `py` dene: `py -m bibo`, `py -m unittest`.
- `bibo` komutu tanınmıyorsa kurulumdan sonra yeni bir terminal açtığından emin ol; kurulum yapmadıysan `python -m bibo` ya da `bibo.cmd` kullan.
- Komutları `Bibo` klasörünün içinde çalıştırdığından emin ol.
- Hata mesajının tamamını okumadan geçme; satır ve sütun numarası sorunun tam yerini gösterir. Hata bir modülün içindeyse dosya adı o modülü gösterir.
- `python -m unittest` kırmızıysa hangi testin kırıldığını görmek için `-v` ekle ve son satırları oku.
