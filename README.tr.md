# Bibo 🐣

[English](README.md) | **Türkçe**

**Bibo**, sıfırdan Python ile yazılmış küçük ve öğrenmesi kolay bir programlama dilidir — lexer, parser, yorumlayıcı, hepsi bizim. Sade ve tanıdık bir sözdizimi vardır, hiçbir harici pakete ihtiyaç duymaz ve hata mesajları nerede neyin yanlış gittiğini gerçekten anlatır.

Amaç, Bibo'yu açık şekilde adım adım büyütüp herkesin öğrenebileceği, kullanabileceği ve üzerine bir şeyler inşa edebileceği gerçek, genel amaçlı bir dile dönüştürmek.

> **Güncel sürüm: v0.2.0** — fonksiyonlar, closure'lar, özyineleme ve `break` / `continue`.

## Neden Bibo?

Bibo, Python'un ya da JavaScript'in yerini almak için yarışmıyor. Farkı, ne için tasarlandığında:

- **Bir oturuşta okuyabileceğin bir dil.** Tüm uygulama dokuz küçük dosyada yaklaşık 1.650 satır sade Python — bağımlılık yok, parser üreteci yok, sihir yok. Bir programın metinden sonuca giden yolunu takip edip programlama dillerinin nasıl çalıştığını gerçekten anlayabilirsin.
- **Makinelere değil, öğrenenlere göre tasarlandı.** Koşullar gerçek mantıksal değer ister; `"1" + 1` sürpriz bir sonuç değil, ipucu veren bir hata mesajıdır; `=` ile `==` karıştırıldığında net bir uyarı alırsın. Hatalar dosyayı, satırı, sütunu ve tam karakteri gösterir.
- **Küçük çekirdek, gerçek kavramlar.** Bibo'da şimdiden birinci sınıf fonksiyonlar, closure'lar, özyineleme, sözlüksel kapsamlar ve `break` / `continue` var — hem de bir günde öğrenilebilecek kadar küçük bir dilde.
- **Açık şekilde, adım adım geliştiriliyor.** Her sürüm; kod, test, örnek, doküman ve benchmark içeren eksiksiz bir kilometre taşı. Yol haritası herkese açık.
- **İki dilli dokümantasyon.** Dünya için İngilizce, buradaki topluluk için Türkçe.

Bibo şu an **değil**: en hızlı dil, yeni bir programlama paradigması ya da üretime hazır bir araç. Bugün hız ya da dev kütüphaneler gerekiyorsa Python, JavaScript veya Rust kullan. Bibo, bir dilin nasıl çalıştığını öğrenmek ve bir dilin yapımına yardım etmek için gideceğin yerdir.

## Özellikler (v0.2.0)

- **Değişkenler** ve `//` yorumları
- **Değerler:** sayılar, metinler, mantıksal değerler (`true`, `false`) ve `null`
- **İşlemler:** `+ - * / %`, karşılaştırmalar (`== != < <= > >=`) ve mantık (`and`, `or`, `not`)
- **Koşullar:** `{ ... }` bloklarıyla `if`, `else if`, `else`
- **Döngüler:** `while`, ayrıca `break` ve `continue`
- **Fonksiyonlar:** `fn ad(a, b) { ... return ... }` — değer olarak kullanılabilir, özyineleme, closure, yerel kapsam
- **Hazır fonksiyonlar:** `print`, `input`, `len`, `type`, `str`, `num`
- **Etkileşimli kabuk (REPL)**
- **Yardımcı hata mesajları:** dosya, satır, sütun, ilgili kaynak satırı ve `^` işaretçisi
- **Sıfır bağımlılık** — yalnızca Python 3.10 veya üzeri gerekir

## Hızlı Başlangıç

Tek ihtiyacın **Python 3.10+** (pip ile bir şey kurman gerekmiyor).

```bash
git clone https://github.com/<kullanici-adin>/bibo.git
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

Dosyayı `hello.bibo` adıyla kaydet ve `python -m bibo hello.bibo` ile çalıştır.

### Fonksiyonlardan bir tat

```bibo
fn factorial(n) {
    if n <= 1 {
        return 1
    }
    return n * factorial(n - 1)
}

print(factorial(5))   // 120
```

## Dil Kılavuzu

### Yorumlar

```bibo
// Bu bir yorumdur. Bibo // işaretinden satır sonuna kadar her şeyi yok sayar.
print("Hello") // yorumlar kodun sağına da yazılabilir
```

### Değerler ve değişkenler

| Tür | Örnekler | `type(x)` sonucu |
|---|---|---|
| Sayı | `42`, `3.14`, `-7` | `"number"` |
| Metin | `"hello"`, `'hello'` | `"string"` |
| Mantıksal değer | `true`, `false` | `"bool"` |
| Boş değer | `null` | `"null"` |
| Fonksiyon | `fn add(a, b) { ... }`, `print` | `"function"` |

```bibo
name = "Bibo"
year = 2026
pi = 3.14
is_fun = true
nothing = null

year = year + 1       // değişkenlerin değeri sonradan değiştirilebilir
```

Değişken adları harf, rakam ve alt çizgi içerebilir; rakamla başlayamaz ve anahtar kelime olamaz. Unicode harfler de çalışır: `yaş = 16` geçerli bir değişken adıdır.

Hazır fonksiyonlar ve `fn` ile tanımladığın fonksiyonlar aslında birer değişkendir: `fn len(x) { ... }` yazarsan ya da `len`'e değer atarsan hazır fonksiyonun yerini yeni değer alır. Kendi değişkenlerin için `print`, `len` gibi isimleri kullanmamaya çalış.

### İşlemler

Öncelik sırası en yüksekten en düşüğe:

| Öncelik | İşlemler | Anlamı |
|---|---|---|
| 1 | `( ... )`, `ad(...)` | parantez, fonksiyon çağrısı |
| 2 | `-x` | tekli eksi |
| 3 | `*`, `/`, `%` | çarpma, bölme, mod |
| 4 | `+`, `-` | toplama, çıkarma (`+` iki metni de birleştirir) |
| 5 | `<`, `<=`, `>`, `>=`, `==`, `!=` | karşılaştırma |
| 6 | `not` | mantıksal değil |
| 7 | `and` | mantıksal ve (kısa devre) |
| 8 | `or` | mantıksal veya (kısa devre) |
| 9 | `=` | atama (ifade değil, ayrı bir deyimdir) |

Bilmen iyi olan şeyler:

- `not x == 5` demek `not (x == 5)` demektir; `x + 1 == 6` demek `(x + 1) == 6` demektir.
- `and` ve `or` kısa devre yapar: `false and (1 / 0 == 0)` sadece `false` olur, sağ taraf hiç hesaplanmaz.
- `and`, `or`, `not` ve koşullar gerçek mantıksal değer ister (`true` / `false`). Sayılar otomatik olarak doğru/yanlış sayılmaz.
- `==` değerleri karşılaştırır; farklı türdeki değerler asla eşit değildir (`1 == "1"` → `false`, `1 == true` → `false`). Fonksiyonlar yalnızca aynı fonksiyonsa eşittir.
- `+` iki sayı ya da iki metin ister. `"age: " + 5` hata verir; bunun yerine `"age: " + str(5)` yaz.
- `/` gerektiğinde ondalıklı sonuç verir: `10 / 4` → `2.5`, `6 / 2` ekranda `3` olarak görünür.

### Yazdırma ve girdi alma

```bibo
print("Hello", "Bibo", 3)      // Hello Bibo 3
print()                        // boş satır yazar

name = input("Your name: ")    // sorar, cevabı metin olarak döndürür
age = num(input("Your age: ")) // cevabı sayıya çevirir
```

### Koşullar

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

- `{ }` bir bloğu belirtir. Deyimler satır sonu ya da `;` ile ayrılır.
- Blok tek satırda yazılabilir: `if score > 50 { print("Passed") }`.
- Dosyalarda süslü parantezler kendi satırına yazılabilir; ancak `} else {` şeklinde aynı satırda yazmak alışılmış stildir.

### Döngüler

```bibo
count = 1
while count <= 3 {
    print(count)
    count = count + 1
}
```

`break` en içteki döngüden hemen çıkar; `continue` bir sonraki tura atlar:

```bibo
number = 0
while number < 10 {
    number = number + 1
    if number % 2 == 0 {
        continue        // çift sayıları atla
    }
    if number > 7 {
        break           // 9'a gelmeden döngüden çık
    }
    print(number)       // 1, 3, 5, 7
}
```

`break` veya `continue`'yu döngü dışında kullanmak sözdizimi hatasıdır. İkisi de yalnızca içinde bulundukları en içteki `while` döngüsünü etkiler.

### Fonksiyonlar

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

- `fn ad(parametreler) { ... }` bir fonksiyon tanımlar. Parametreler virgülle ayrılır; istediğin kadar parametre kullanabilirsin.
- `return deger` bir değeri geri verir ve fonksiyonu hemen durdurur. Değersiz `return` ya da fonksiyonun sonuna ulaşmak `null` döndürür.
- Fonksiyonlar birer **değerdir**: değişkenlere atanabilir, başka fonksiyonlara argüman olarak verilebilir ve fonksiyonlardan döndürülebilir:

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

- Fonksiyonlar kendilerini çağırabilir — buna **özyineleme** denir:

```bibo
fn factorial(n) {
    if n <= 1 {
        return 1
    }
    return n * factorial(n - 1)
}

print(factorial(5))   // 120
```

- Yanlış sayıda argümanla çağırmak hatadır: `Function 'add' expects 2 arguments, but got 1.`
- Özyineleme derinliği sınırlıdır (Bibo Python üzerinde çalıştığı için yaklaşık 150–200 çağrı). Daha derine inmek programı çökertmez; temiz bir `RuntimeError: Maximum recursion depth exceeded...` hatası verir.

### Kapsamlar ve closure'lar

Kurallar kısa:

1. Tek bir **genel kapsam** ve her fonksiyon çağrısı için bir **yerel kapsam** vardır. Bloklar (`if`, `while`) yeni kapsam oluşturmaz.
2. Bir fonksiyon, tanımlandığı kapsamdaki ve onun atalarındaki değişkenleri okuyabilir; bu zincir genel kapsama kadar uzanır.
3. Fonksiyon içindeki atama (`x = ...`) o çağrıya ait **yerel** bir değişken oluşturur ya da günceller. Dışarıdaki bir değişkeni asla değiştirmez.

```bibo
x = 1

fn change() {
    x = 2        // bu yeni bir yerel x
    print(x)     // 2
}

change()
print(x)         // 1  (dışarıdaki x değişmedi)
```

Dışarıdaki bir değeri "değiştirmek" için yeni değeri `return` ile geri verip dışarıda atamak gerekir — Bibo'da alışılmış yol budur:

```bibo
count = 1

fn increased(n) {
    return n + 1
}

count = increased(count)
print(count)   // 2
```

Başka bir fonksiyonun içinde tanımlanan fonksiyon, dıştaki fonksiyonun değişkenlerini dıştaki çağrı bittikten sonra bile hatırlar. Buna **closure** denir:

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

`make_adder`'ın her çağrısı kendi `amount` değerini oluşturur; bu yüzden `add_five` ve `add_ten` birbirinden bağımsızdır. Henüz `global` / `nonlocal` anahtar kelimesi yok: iç fonksiyonlar dıştaki yerel değişkenleri okuyabilir, değişiklikleri dışarı aktarmanın yolu `return`'dür.

### Hazır fonksiyonlar

| Fonksiyon | Görevi | Örnek |
|---|---|---|
| `print(...)` | Değerleri aralarında boşlukla yazdırır, sonra satır sonuna geçer | `print("x =", 5)` |
| `input(prompt?)` | Kullanıcıdan bir satır okur, metin olarak döndürür | `name = input("Name: ")` |
| `len(text)` | Metnin karakter sayısı | `len("Bibo")` → `4` |
| `type(value)` | Tür adı: `"number"`, `"string"`, `"bool"`, `"null"`, `"function"` | `type(3)` → `"number"` |
| `str(value)` | Değeri metne çevirir | `str(42)` → `"42"` |
| `num(value)` | Metni (ya da sayıyı) sayıya çevirir | `num("3.14")` → `3.14` |

### Etkileşimli kabuk (REPL)

`python -m bibo` komutunu argümansız çalıştırınca REPL açılır. Yazdığın her satırı hemen çalıştırır ve ifadelerin sonucunu ekrana yazar:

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

REPL'de açılış `{` işaretini `if` / `while` / `fn` ile aynı satırda tut ve `} else {` kısmını tek satırda yaz. `.bibo` dosyalarında parantezleri istediğin gibi alt satırlara bölebilirsin.

### Hata mesajları

Bibo nerede ve neden yanlış gittiğini anlatır:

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

### Bilinen sınırlar (v0.2.0)

- Liste/dizi yok, `for ... in` döngüsü yok, `switch`/`match` yok.
- Varsayılan ya da isteğe bağlı parametre yok, anahtar kelimeli argüman yok, isimsiz (anonim) fonksiyon yok.
- Bir çağrının sonucunu doğrudan çağırmak (`make_adder(5)(3)`) henüz desteklenmiyor — önce değişkene ata (`add5 = make_adder(5)`), sonra çağır (`add5(3)`).
- `global` / `nonlocal` yok: bir fonksiyon dıştaki değişkene atama yapamaz. Yeni değeri `return` ile döndür.
- Modül, `import` ya da standart kütüphane yok.
- Metinler birden fazla satıra yayılamaz.
- Atama bir deyimdir: `x = y = 1` çalışmaz ve `=` ifade içinde kullanılamaz.
- Sayılarda her zaman nokta kullanılır: `3,14` değil `3.14`.
- Özyineleme yaklaşık 150–200 seviyeyle sınırlıdır.
- Programlar tek dosyada çalışır.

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
| [`examples/closures.bibo`](examples/closures.bibo) | Closure döndüren bir fonksiyon fabrikası |
| [`examples/break_continue.bibo`](examples/break_continue.bibo) | Döngüde `break` ve `continue` |

```bash
python -m bibo examples/recursion.bibo
```

## Performans

Bibo ham hız için değil, öğrenmek için yazıldı — ama hızını da dürüstçe ölçüyoruz. [`benchmarks/run_benchmarks.py`](benchmarks/run_benchmarks.py) sonuçları (Windows, Python 3.11.6, 3 çalıştırmanın en iyisi, süreç başlangıcı dahil):

| Benchmark | Bibo v0.2.0 | CPython 3.11 | Oran |
|---|---|---|---|
| Özyinelemeli `fib(25)` (242.785 çağrı) | 3,125 sn | 0,076 sn | ~41 kat yavaş |
| `while` döngüsü, 200.000 tur | 1,660 sn | 0,089 sn | ~19 kat yavaş |

**Neden:** Bibo v0.2, Python ile yazılmış bir ağaç-gezen (tree-walking) yorumlayıcıdır. Her işlem, koşul ve çağrı Python nesneleri üzerinde gezilir ve Python metotlarıyla yürütülür; CPython ise C ile yazılmış önceden derlenmiş bytecode'u çalıştırır. Saf hesaplamada CPython'dan 20–40 kat yavaş olmak, ilk yorumlayıcılar için normaldir.

**Bu ne demek:** Bibo v0.2 öğrenmek, küçük script'ler ve girdi bekleyen programlar için harika. Ağır sayısal hesaplar için henüz uygun değil.

**Nasıl hızlanacak:** v1.0.0'da ağaç-gezen yorumlayıcının yerini kendi bytecode derleyicimiz ve küçük bir yığın sanal makinesi alacak. Hedef, bugünküne göre 5–10 kat hızlanmak. [`benchmarks/README.md`](benchmarks/README.md) içindeki sayılar her sürümde yeniden ölçülüp güncellenecek.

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
│   ├── interpreter.py   # AST -> çalışan program, kapsamlar, hazır fonksiyonlar
│   ├── repl.py          # etkileşimli kabuk
│   └── errors.py        # hata sınıfları ve güzel hata çıktısı
├── examples/            # örnek Bibo programları
├── benchmarks/          # CPython ile hız karşılaştırmaları
├── tests/               # otomatik testler (unittest)
├── README.md            # İngilizce dokümantasyon
├── README.tr.md         # bu dosya (Türkçe)
├── LICENSE              # MIT
└── .gitignore
```

## Bibo nasıl çalışır?

Bir programlama dili iki şeyden oluşur: **sözdizimi** (nasıl yazıldığı) ve **anlam** (çalışınca ne olduğu). Bibo kaynak kodu dört basit aşamadan geçer:

```text
dosya.bibo --> [Lexer] --> token'lar --> [Parser] --> AST --> [Interpreter] --> çıktı
```

1. **Lexer** (`lexer.py`) metni küçük parçalara böler: sayılar, metinler, isimler, işleçler, anahtar kelimeler. `age = 18` → `IDENT("age")`, `OP("=")`, `NUMBER(18)`, `NEWLINE`.
2. **Parser** (`parser.py`) bu parçaları dilin gramerine göre bir ağaca (AST) dizer. Ağaç anlamı taşır: "şu değeri şu değişkene ata", "şu parametrelerle bir fonksiyon tanımla", "koşul doğru oldukça şu bloğu tekrarla".
3. **Interpreter** (`interpreter.py`) ağacı gezer ve her düğümün ne yapacağına bakar: `print(...)` ekrana yazar, `fn` tanımlandığı kapsamı hatırlayan bir fonksiyon değeri oluşturur, fonksiyon çağrısı taze bir yerel kapsam açar; `return` / `break` / `continue` ise doğru yere kadar çözülen küçük iç sinyallerle gerçekleştirilir.
4. Herhangi bir aşamada bir sorun çıkarsa `errors.py` bunu dosya, satır, sütun ve tam karakteri gösteren bir `^` işaretçisiyle düz İngilizce anlatır. (Dilin global kullanıcı kitlesi hedeflendiği için hata mesajları İngilizcedir.)

## Test Etme

Bibo kendini test eder. Proje klasöründe:

```bash
python -m unittest                                    # hepsi (212 test, ~6 sn)
python -m unittest tests.test_bibo.TestFunctions -v   # yalnızca fonksiyon testleri
python -m bibo examples/recursion.bibo                # tek bir örneği çalıştır
python -m bibo                                        # REPL'de kendin dene
python benchmarks/run_benchmarks.py                   # CPython ile hızı karşılaştır
```

Testler; aritmetiği, metinleri, değişkenleri, mantığı, `if` / `else if`, `while`, fonksiyonları, closure'ları, kapsamları, `break` / `continue`'yu, hazır fonksiyonları, sözdizimi ve çalışma zamanı hatalarını, REPL'i, tüm örnek dosyaları, benchmark sonuçlarını ve komut satırını dener.

## Yol Haritası

| Sürüm | Hedef | Durum |
|---|---|---|
| **v0.1.0** | Çekirdek dil: değişkenler, ifadeler, `if` / `else if` / `else`, `while`, hazır fonksiyonlar, REPL, testler, dokümanlar | ✅ Tamamlandı |
| **v0.2.0** | Fonksiyonlar ve akış kontrolü: `fn`, `return`, yerel kapsamlar, closure'lar, özyineleme, `break`, `continue` | ✅ Tamamlandı |
| **v0.3.0** | Listeler ve döngüler: `[1, 2, 3]`, indeksleme, `for x in list { ... }`, liste fonksiyonları, metin indeksleme | 🔜 Sırada |
| **v0.4.0** | Veri ve modüller: sözlükler, daha fazla metin fonksiyonu, `import`, standart kütüphane | Planlandı |
| **v0.5.0** | Araçlar: paketleme (`pip install`), `bibo` komutu, editör sözdizimi desteği, web oyun alanı | Planlandı |
| **v1.0.0** | Hız için bytecode sanal makinesi, eksiksiz dokümantasyon, kararlı dil | Hayal |

## Katkı

Bibo açık bir öğrenme projesidir. Fikirler, hata bildirimleri ve pull request'ler memnuniyetle karşılanır:

- Bir şey kafa karıştırıcı, eksik ya da bozuksa issue aç.
- Kodu sade ve okunaklı tut — bir programlama dilinin nasıl çalıştığını öğrenmek isteyen biri `bibo/` klasörünü baştan sona okuyup anlayabilmeli.
- Değişiklik göndermeden önce `python -m unittest` çalıştır ve yeni özellikler için test ekle.

### Kendi kopyanı GitHub'da yayınlamak

```bash
git remote add origin https://github.com/<kullanici-adin>/bibo.git
git push -u origin main
```

## Lisans

MIT — ayrıntılar için [LICENSE](LICENSE).
