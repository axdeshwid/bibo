# Bibo 🐣

[English](README.md) | **Türkçe**

**Bibo**, sıfırdan Python ile yazılmış küçük ve öğrenmesi kolay bir programlama dilidir — lexer, parser, yorumlayıcı, hepsi bizim. Sade ve tanıdık bir sözdizimi vardır, hiçbir harici pakete ihtiyaç duymaz ve hata mesajları nerede neyin yanlış gittiğini gerçekten anlatır.

Amaç, Bibo'yu açık şekilde adım adım büyütüp herkesin öğrenebileceği, kullanabileceği ve üzerine bir şeyler inşa edebileceği gerçek, genel amaçlı bir dile dönüştürmek.

> **Güncel sürüm: v0.1.0** — ilk çalışan sürüm.

## Özellikler (v0.1.0)

- **Değişkenler** ve `//` yorumları
- **Değerler:** sayılar, metinler, mantıksal değerler (`true`, `false`) ve `null`
- **İşlemler:** `+ - * / %`, karşılaştırmalar (`== != < <= > >=`) ve mantık (`and`, `or`, `not`)
- **Koşullar:** `{ ... }` bloklarıyla `if`, `else if`, `else`
- **Döngüler:** `while`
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

```bibo
name = "Bibo"
year = 2026
pi = 3.14
is_fun = true
nothing = null

year = year + 1       // değişkenlerin değeri sonradan değiştirilebilir
```

Değişken adları harf, rakam ve alt çizgi içerebilir; rakamla başlayamaz ve anahtar kelime olamaz. Unicode harfler de çalışır: `yaş = 16` geçerli bir değişken adıdır.

Hazır fonksiyonlar aslında sıradan birer değişkendir: birine değer atarsan o isim artık fonksiyon olmaktan çıkar. Yani kendi değişkenlerin için `print`, `len` gibi isimleri kullanmamaya çalış.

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
- `==` değerleri karşılaştırır; farklı türdeki değerler asla eşit değildir (`1 == "1"` → `false`, `1 == true` → `false`).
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

Bibo v0.1'de henüz `break`, `continue` ya da `for` yok — yol haritasına bakabilirsin.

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

REPL'de açılış `{` işaretini `if` / `while` ile aynı satırda tut ve `} else {` kısmını tek satırda yaz. `.bibo` dosyalarında parantezleri istediğin gibi alt satırlara bölebilirsin.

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

### Bilinen sınırlar (v0.1.0)

- Henüz kullanıcının kendi fonksiyonlarını tanımlaması yok (`fn ad(a, b) { ... return ... }` v0.2'de geliyor).
- Liste yok, `for ... in` döngüsü yok, `break` / `continue` yok.
- Modül ya da standart kütüphane yok.
- Tek bir genel kapsam var; bloklar yeni kapsam oluşturmaz.
- Metinler birden fazla satıra yayılamaz.
- Atama bir deyimdir: `x = y = 1` çalışmaz ve `=` ifade içinde kullanılamaz (`if (x = 5)` hata verir; `==` kullan).
- Sayılarda her zaman nokta kullanılır: `3,14` değil `3.14`.
- Programlar tek dosyada çalışır; henüz `import` yok.

## Örnekler

| Dosya | Gösterdikleri |
|---|---|
| [`examples/hello.bibo`](examples/hello.bibo) | Değişkenler, metinler ve `print` |
| [`examples/factorial.bibo`](examples/factorial.bibo) | 5! = 120 hesaplayan bir `while` döngüsü |
| [`examples/even_or_odd.bibo`](examples/even_or_odd.bibo) | `input`, `num`, `%` ve `if` / `else` |
| [`examples/star_triangle.bibo`](examples/star_triangle.bibo) | İç içe döngüler ve metin oluşturma |
| [`examples/sum_1_to_10.bibo`](examples/sum_1_to_10.bibo) | Toplayıcı deseni, 1'den 10'a toplam |
| [`examples/fizzbuzz.bibo`](examples/fizzbuzz.bibo) | Klasik FizzBuzz ve `else if` zinciri |

```bash
python -m bibo examples/fizzbuzz.bibo
```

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
│   ├── interpreter.py   # AST -> çalışan program, hazır fonksiyonlar
│   ├── repl.py          # etkileşimli kabuk
│   └── errors.py        # hata sınıfları ve güzel hata çıktısı
├── examples/            # örnek Bibo programları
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
2. **Parser** (`parser.py`) bu parçaları dilin gramerine göre bir ağaca (AST) dizer. Ağaç anlamı taşır: "şu değeri şu değişkene ata", "koşul doğru oldukça şu bloğu tekrarla".
3. **Interpreter** (`interpreter.py`) ağacı gezer ve her düğümün ne yapacağına bakar: `print(...)` ekrana yazar, `while` koşul `true` oldukça gövdeyi tekrar çalıştırır, `+` iki sayıyı toplar ya da iki metni birleştirir.
4. Herhangi bir aşamada bir sorun çıkarsa `errors.py` bunu dosya, satır, sütun ve tam karakteri gösteren bir `^` işaretçisiyle düz İngilizce anlatır. (Dilin global kullanıcı kitlesi hedeflendiği için hata mesajları İngilizcedir.)

## Yol Haritası

| Sürüm | Hedef | Durum |
|---|---|---|
| **v0.1.0** | Çekirdek dil: değişkenler, ifadeler, `if` / `else if` / `else`, `while`, hazır fonksiyonlar, REPL, testler, dokümanlar | ✅ Tamamlandı |
| **v0.2.0** | Fonksiyonlar ve akış kontrolü: `fn ad(a, b) { ... return ... }`, yerel kapsamlar, özyineleme, `break`, `continue` | 🔜 Sırada |
| **v0.3.0** | Listeler ve döngüler: `[1, 2, 3]`, indeksleme, `for x in list { ... }`, liste fonksiyonları, metin indeksleme | Planlandı |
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
