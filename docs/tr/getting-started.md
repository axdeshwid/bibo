# Bibo'ya Başlangıç: sıfırdan ilk programa

Bibo kendi söz dizimi, derleyicisi, sanal makinesi ve standart kütüphanesi olan bir programlama dilidir.

Bu rehber hiç kod yazmamış biri için hazırlandı. Sonunda Bibo'yu kendi bilgisayarında açıp, kendi programını yazıp çalıştırıyor olacaksın. 10-15 dakika sürer. Takıldığın yer olursa en alttaki "Sık takıldığın yerler" bölümüne bak.

> Not: Bibo'nun kodu, dosya adları ve komutları İngilizcedir; Türkçe sadece bu rehber gibi anlatım dosyalarındadır.

## En kısa cevap

- Bibo, indirdiğin ya da klonladığın Bibo klasöründe duruyor. Aşağıdaki komutları hep o klasörün içinde çalıştıracaksın.
- Bibo'yu ayrıca kurman gerekmiyor. Python 3.10 veya üzeri kuruluysa Bibo onunla çalışıyor.
- Üç şey yapacaksın: **klasörde terminal açmak**, **`.bibo` dosyasına kod yazmak**, **`.\bibo.cmd run dosya.bibo` (ya da kurduysan `bibo run dosya.bibo`) komutuyla çalıştırmak**.
- İstersen `BiboSetup.exe` kurulum dosyasıyla Bibo'yu Windows'a kurabilirsin: `bibo` komutu her terminalde çalışır, Başlat menüsüne kısayol gelir ve VS Code kuruluysa Bibo eklentisi VS Code'a eklenir (renklendirme ve oynat düğmesi). Bu adım isteğe bağlı; kurmadan da çalışır (9. bölümün sonunda anlatılıyor).

## 1. Terminali Bibo klasöründe aç

Terminal, komut yazdığın siyah penceredir. Üç yoldan birini seç:

- **En kolayı:** Bu klasördeki `bibo.cmd` dosyasına çift tıkla. Doğrudan Bibo'nun etkileşimli kabuğu (REPL) açılır. Kapatmak için pencereyi kapat ya da Ctrl+Z yazıp Enter'a bas.
- **PowerShell ile:** Bibo klasörünü Dosya Gezgini'nde aç. Üstteki adres çubuğuna tıkla, `powershell` yaz ve Enter'a bas. Terminal o klasörde açılır.
- **VS Code ile:** Bibo klasörünü VS Code'da aç (VS Code kuruluysa). Üst menüden Terminal → New Terminal de.

Doğru yerde olduğunu anlamak için terminale `dir` yazıp Enter'a bas. Listede `bibo`, `examples`, `first_program.bibo`, `bibo.cmd` gibi isimleri görüyorsan tamam.

Sonra `python --version` yaz. `Python 3.11.6` gibi bir şey yazmalı. "tanınmıyor" derse, bu rehberdeki komutlarda `python` yerine `py` yaz.

## 2. İlk programı çalıştır (30 saniye)

Terminale şunu yaz ve Enter'a bas:

```powershell
.\bibo.cmd run examples\hello.bibo
```

Şunu görmelisin:

```text
Hello, Bibo!
I'm Axdesh and I'm building this language in the open.
```

Tebrikler, ilk Bibo programını çalıştırdın. Bu komut şu anlama geliyor: "Bibo'yu çalıştır ve `examples\hello.bibo` dosyasını koştur." Bundan sonra hep bu kalıbı kullanacaksın: `.\bibo.cmd run <dosya>`. `bibo.cmd` yerine `python -m bibo run <dosya>` da yazabilirsin; Bibo'yu `BiboSetup.exe` ile kurduysan komut kısaca `bibo run <dosya>` olur.

`bibo.cmd` her klasörden çalışır; başka bir klasördeyken programın tam yolunu verirsin: `C:\Bibo\bibo.cmd run C:\Bibo\examples\hello.bibo` (Bibo `C:\Bibo` klasöründeyse). Bibo'yu `BiboSetup.exe` ile kurduysan aynı komut `bibo run examples\hello.bibo` olur. Web örnekleri için `run` yerine `serve` yazabilirsin: `.\bibo.cmd serve examples\web\notes_site.bibo 8080`. Testleri çalıştırmak için `.\bibo.cmd test` yeterlidir.

## 3. Kendi programını değiştir ve çalıştır

Klasörde `first_program.bibo` adında hazır bir dosya var. Açmak için:

- **VS Code ile:** Terminale `code first_program.bibo` yaz, ya da dosyaya sağ tık → "Open with Code".
- **Notepad ile:** Dosyaya sağ tık → Aç → Notepad (ya da "Birlikte aç" → Not Defteri).

Dosyanın içi şöyle:

```bibo
// first_program.bibo
print("Hello! This is my first Bibo program.")

name = "Axdesh"
print("Hello,", name + "!")

age = 18

if age >= 18 {
    print("18 or older")
} else {
    print("Under 18")
}

for number in range(1, 6) {
    print(number, "times Bibo")
}
```

`name = "Axdesh"` satırındaki adı kendi adınla değiştir, `age = 18` değerini `15` yap, başka şeyler de yaz (metinlerin içine Türkçe yazabilirsin). Kaydet (Ctrl+S) ve terminalde çalıştır:

```powershell
.\bibo.cmd run first_program.bibo
```

Beklenen çıktı:

```text
Hello! This is my first Bibo program.
Hello, Axdesh!
18 or older
1 times Bibo
2 times Bibo
3 times Bibo
4 times Bibo
5 times Bibo
```

Dosyayı değiştirip tekrar çalıştırdığında çıktının da değiştiğini göreceksin.

### VS Code'da oynat düğmesi

VS Code'da Bibo eklentisi kuruluysa (BiboSetup.exe VS Code'u bulursa otomatik kurar, bkz. 9. bölümün sonu) `.bibo` dosyaları Gezgin'de Bibo `[B]` ikonuyla görünür, renklenir ve düzenleyici başlığında bir oynat düğmesi çıkar. Bu düğme dosyayı kaydedip yeni bir terminalde çalıştırır. Yani `first_program.bibo` dosyasını değiştirdikten sonra terminale komut yazmak yerine oynat düğmesine basabilirsin (`input()` kullanan programlarda cevabı yine terminale yazarsın). Komut paletinden (Ctrl+Shift+P) **Bibo: Open Bibo REPL** ile etkileşimli kabuğu da açabilirsin.

Code Runner eklentisi de kuruluysa **Run Code** düğmesi de `.bibo` dosyalarını çalıştırır: bir `.bibo` dosyası açtığında Bibo eklentisi, kullanıcı ayarlarındaki `code-runner.executorMapByFileExtension` ayarına `".bibo": "bibo"` girdisini kendisi ekler (sen daha önce kendi `.bibo` girdini yazmadıysan). Code Runner komutu varsayılan olarak Output panelinde çalıştırdığı için `input()` orada çalışmaz; girdi okuyan programlarda Bibo'nun oynat düğmesini kullan ya da Code Runner ayarlarında `code-runner.runInTerminal` seçeneğini aç.

Bibo'nun kendisi hiç kurulu değilse (örneğin yalnızca eklentiyi kurduysan) oynat düğmesi ve **Bibo: Open Bibo REPL** komutu, indirme bağlantısını gösteren bir uyarı ve **Open download page** düğmesi çıkarır. `BiboSetup.exe` dosyasını kurup tekrar dene.

## 4. Yeni bir dosya nasıl oluşturulur?

En kolay yol: `first_program.bibo` dosyasını kopyala (Ctrl+C, Ctrl+V), kopyanın adını `deneme.bibo` yap ve içini değiştir.

VS Code ile sıfırdan: File → New File → kodu yaz → Ctrl+S → `deneme.bibo` adıyla kaydet.

Notepad ile: dosyayı kaydederken "Kayıt türü" olarak **Tüm Dosyalar** seç ve adını `deneme.bibo` yaz. Dosya `deneme.bibo.txt` olarak kaydolmasın. (Gezgin'de Görünüm → Dosya adı uzantıları seçeneğini açarsan uzantıları görürsün.)

Kural basit: dosya adı `.bibo` ile biter. Çalıştırmak için:

```powershell
.\bibo.cmd run deneme.bibo
```

## 5. İnteraktif mod (REPL): dosya oluşturmadan deneme

Dosya adı vermeden çalıştırırsan (ya da açıkça `bibo repl` / `.\bibo.cmd repl` yazarsan) Bibo seninle sohbet eder gibi çalışır. REPL içinde `:help` komutları, `:vars` bu oturumda tanımladığın değişken ve fonksiyonları gösterir; `:quit` (ya da `:exit`) çıkar. Python'un `readline` modülü varsa Tab tuşu anahtar kelimeleri, yerleşikleri ve oturum adlarını tamamlar.

```powershell
.\bibo.cmd
```

`bibo>` yazısını görünce bir şeyler yazıp Enter'a bas:

```text
bibo> 2 + 2
4
bibo> print("Merhaba!")
Merhaba!
bibo> isim = "Axdesh"
bibo> "Merhaba " + isim
"Merhaba Axdesh"
bibo> for sayi in range(1, 4) {
  ...     print(sayi)
  ... }
1
2
3
bibo> 1 +
  ... 2 * 3
7
bibo> yas = 18 # yorum
bibo> if yas > 17 { print("Yetişkin") } else { print("Genç") }
Yetişkin
bibo> import math
bibo> math.floor(2.9)
2
```

Bir satırı işlemle (`+`, `=`, `and` gibi) bitirirsen ya da bir parantez kapanmamışsa REPL `... ` diye devam satırı ister. Küçük denemeler yapmak için en pratik yol budur. REPL'de `import math` gibi modül komutları da çalışır; `import math` satırı bir şey yazdırmaz, sonraki satırda `math.floor(2.9)` gibi üyeleri kullanırsın. Çıkmak için Ctrl+Z yazıp Enter'a bas (ya da Ctrl+D). Yarım kalan bir şeyi iptal etmek için Ctrl+C.

## 6. Dilin tamamı: kopya kâğıdı

Bibo'nun bütün kuralları aşağıda. Hepsini REPL'e yapıştırıp deneyebilirsin. `#` ya da `//` sonrası yorumdur, çalışmaz. Girinti önemli değildir; bloklar `{ }` ile yazılır.

### Yazdırma

```bibo
print("Merhaba")            // Merhaba
print("Yaş:", 18)           // Yaş: 18
```

### Değişken

```bibo
isim = "Axdesh"
yas = 18
print(isim, yas)            // Axdesh 18
```

### Sayılar ve işlemler

```bibo
print(2 + 3 * 4)            // 14
print(10 / 4)               // 2.5
print(10 % 3)               // 1
print(2 * 3 == 6)           // true
```

### Metinler

```bibo
print("Bi" + "bo")          # Bibo
print("merhaba"[0])         # m
print("merhaba"[-1])        # a
print(len("merhaba"))       # 7
print("ab" * 3)             # ababab
print("Yas: " + 18)         # Yas: 18
```

### Karşılaştırma ve mantık

```bibo
print(5 > 3, 5 == 5, 5 != 5)        # true true false
print(true and false, not false)    # false true
print(true or false)                # true
print(0 or "yedek")                 # yedek
```

### if / elif / else

```bibo
yas = 20
if yas >= 18 {
    print("Yetişkin")
} else {
    print("Genç")
}

nota = 75
if nota >= 90 {
    print("A")
} elif nota >= 70 {
    print("B")
} else {
    print("C")
}
```

Koşul olarak her değeri yazabilirsin. `false`, `null`, `0`, `""` ve `[]` yanlış sayılır; diğerleri doğru. Yani boş olmayan bir listeyi `if liste { ... }` diye kontrol edebilirsin. Bir satırı işlemle bitirip alt satırdan devam edebilirsin:

```bibo
toplam = 1 +
    2 * 3
print(toplam)               # 7
```

### while döngüsü

```bibo
sayi = 1
while sayi <= 3 {
    print(sayi)
    sayi = sayi + 1
}
```

### Listeler ve for döngüsü

```bibo
meyveler = ["elma", "armut", "kiraz"]
print(meyveler[0], meyveler[-1])   // elma kiraz

append(meyveler, "muz")            # sona ekle
print(len(meyveler))               # 4

for meyve in meyveler {
    print(meyve)
}

print(pop(meyveler))               # muz (çıkarır ve döndürür)
print(meyveler)                    # ["elma", "armut", "kiraz"]
print([0] * 3)                     # [0, 0, 0]
```

### Fonksiyon

```bibo
fn kare(x) {
    return x * x
}

print(kare(6))              # 36
```

Bir fonksiyonun içinde bir değişkene değer verirsen o değişken o çağrı boyunca yereldir. Değerini vermeden önce okumaya çalışırsan `Variable 'x' is not defined yet` hatası alırsın; önce ata, sonra oku.

### Klavyeden girdi alma

```bibo
isim = input("Adın ne? ")
print("Merhaba, " + isim)
```

### Modüller ve standart kütüphane

Bibo’nun [standart kütüphanesinde](stdlib.md) 20 modül var. Aşağıda `math`, `text`, `lists` ve `random` ile başlayalım. `import` ile yüklediğin bir modülün işlevlerine `modül.üye` ile erişirsin.

```bibo
import math
import text as t
from lists import sort

print(math.sqrt(144))        # 12
print(math.factorial(5))     # 120
print(t.upper("bibo"))       # BIBO
print(sort([3, 1, 2]))       # [1, 2, 3]
```

| Modül | İçinde ne var? |
|---|---|
| `math` | `pi`, `e`, `abs`, `min`, `max`, `floor`, `ceil`, `round`, `sqrt`, `power`, `gcd`, `factorial`, `clamp` |
| `text` | `upper`, `lower`, `capitalize`, `trim`, `trim_left`, `trim_right`, `starts_with`, `ends_with`, `contains`, `index_of`, `replace`, `split`, `words`, `join`, `reverse` |
| `lists` | `sum`, `min`, `max`, `contains`, `index_of`, `reverse`, `slice`, `sort`, `unique` |
| `random` | `seed`, `random`, `randint`, `choice`, `shuffle` |

```bibo
import random
random.seed(99)
print(random.randint(1, 6))    # 4 (aynı seed her zaman aynı sonucu verir)
```

Kendi modülünü de yazabilirsin: `kendi.bibo` dosyasına fonksiyonları yaz, aynı klasördeki başka bir programda `import kendi` deyip `kendi.fonk(...)` diye çağır. `_` ile başlayan isimler modülün özelidir, dışarıdan okunamaz. Kendi yazdığın modülün de `_` ile başlamayan her ismi dışarı açıktır. Ayrıntılar: `README.tr.md` → "Modüller ve standart kütüphane".

Bir de `error("mesaj")` hazır fonksiyonu var; programı o mesajla durdurur: `if yas < 0 { error("Yaş negatif olamaz.") }`.

### Bilmen gereken 4 kural

1. Bloklar `{` ile açılır, `}` ile kapanır. Girinti sadece güzellik içindir.
2. Her komut kendi satırında durur (ya da aralarına `;` konur). Bir satırı işlemle (`+`, `=`, `and` gibi) bitirirsen sonraki satırdan devam eder; `( )` ve `[ ]` içinde satır sonları hiç önemli değildir.
3. Karşılaştırma `==` ile yapılır; tek `=` değer vermek içindir.
4. Koşullar her değeri kabul eder: `false`, `null`, `0`, `""` ve `[]` yanlış, diğerleri doğrudur. Sayıyı `true`/`false` sanma; karşılaştırma yaz: `if yas >= 18`.

Anahtar kelimeler İngilizcedir, hata mesajları da İngilizcedir; çünkü dil dünya çapında kullanılsın diye böyle tasarlandı. Değişken adlarında Türkçe karakter kullanabilirsin: `sayi` yerine `sayı` da olur.

Daha fazlası için: [`dil-rehberi.md`](dil-rehberi.md) ve `examples/` klasörü.

### v0.6.0 ile gelenler (kısa bakış)

Bibo artık daha fazlasını yapabiliyor. Ayrıntılar `README.tr.md` dosyasında; burada en sık kullanacakların var.

**Map'ler (anahtar -> değer):**

```bibo
user = {"name": "Sam", "age": 18}
print(user["name"])          # Sam
user["age"] = 19
print("age" in user)         # true
for key in user {
    print(key, user[key])
}
```

**Dilimleme:** `items[1:3]`, `items[:2]`, `items[2:]`; metinlerde de `"bibo"[1:3]` -> `"ib"`. Adım (`items[::2]`) henüz yok.

**Yeni işlemler:** `total += 1`, `2 in [1, 2, 3]`, `"bi" in "bibo"`, `2 ** 10`, `0 <= x < 10`.

**Hata yakalama:**

```bibo
try {
    print(10 / 0)
} catch err {
    print("Error:", err)     # Error: Division by zero is not allowed.
}
```

**f-string ve üç tırnaklı metin:**

```bibo
name = "Sam"
print(f"Hello, {name}!")     # Hello, Sam!
message = """line one
line two"""
```

**Varsayılan parametre ve liste ayırma:**

```bibo
fn greet(name, greeting = "Hello") {
    return greeting + ", " + name
}
print(greet("Sam"))          # Hello, Sam

import lists
fn min_max(items) {
    return [lists.min(items), lists.max(items)]
}
low, high = min_max([4, 9, 2])
print(low, high)             # 2 9
```

**Dosyalar:** `import files` ile `files.write("notes.txt", "hello\n")`, `files.read("notes.txt")`, `files.append(...)`, `files.exists(...)`, `files.is_file(...)` ve `files.is_dir(...)`.

**Komut satırı:** `.\bibo.cmd run say.bibo Sam 18` çalıştırınca programda `args` listesi `["Sam", "18"]` olur. `is_number("3.5")` -> `true`; `exit(1)` programı 1 koduyla durdurur.

**Hız:** `for n in range(10000000)` artık önce listeyi oluşturmaz.

### v0.7.0 ile gelenler (hız)

v0.7.0 yeni bir dil özelliği eklemez; programlarını hızlandırır. Varsayılan olarak AST'yi Python kaynağına çeviren hızlı arka uç kullanılır; eski bytecode VM `--vm` ile çalışmaya devam eder. Ne üretildiğini görmek için:

```powershell
.\bibo.cmd run --emit-python examples/hello.bibo
.\bibo.cmd run --vm examples/hello.bibo
```

Benchmark'ta `fib(25)` yaklaşık 7,6 kat, 200.000 turluk döngü 5,8 kat hızlandı; başlangıç da kısaldı. Ayrıntılı sayılar `README.tr.md` ve `tools/benchmarks/README.md` dosyalarında.

### v0.8.0 ve v0.9.0 ile gelenler (web)

Bibo artık eksiksiz bir küçük web araç setine sahip: rota map'leri, `{name}` ve `{path...}` rotaları, `web.mount` grupları, `web.static` ile statik dosyalar, kalıtımlı/döngülü/filtreli şablonlar, çerezler, imzalı oturumlar, flash mesajları, `before`/`after` ara katmanları, özel 404/500 sayfaları, dosya yükleme, istek günlüğü ve `sqlite` veritabanı modülü. Sınıf ve dekoratör yok; rotalar bir map, handler'lar sıradan fonksiyonlar.

En iyi örnek tam bir not defteri sitesi:

```powershell
.\bibo.cmd serve examples/web/notes_site.bibo 8080
```

Tarayıcıda `http://127.0.0.1:8080/` adresini aç. Şablonlar, statik CSS/JS, SQLite, oturumlar, flash mesajları, arama, düzenleme/silme, JSON API ve özel 404 sayfası çalışır. Daha küçük örnekler `examples/web/hello_site.bibo` ve `examples/web/guestbook.bibo`; ayrıntılı rehber [`docs/tr/web.md`](web.md). Python ile hız ve kolaylık karşılaştırması [`docs/tr/karsilastirma.md`](karsilastirma.md) sayfasında.

En küçük uygulama hâlâ şöyle:

```bibo
import web

fn home(req) {
    name = web.input(req, "name", "world")
    body = web.render("<h1>Merhaba, {{ name }}!</h1>", {"name": name})
    return web.html(web.page("Ana Sayfa", body))
}

app = web.app({"GET /": home})
web.serve(app, 8080)
```

## 7. Sık takıldığın yerler ve çözümleri

| Ne görüyorsun? | Sebebi | Çözümü |
|---|---|---|
| `'python' is not recognized` / "tanınmıyor" | Python bu isimle bulunamıyor | `python` yerine `py` yaz: `py -m bibo first_program.bibo` |
| `Error: file not found: deneme.bibo` | Dosya o klasörde değil ya da adı farklı | `dir` yazıp dosya adına bak. Notepad `.txt` eklemiş olabilir: `deneme.bibo.txt` olduysa adını `deneme.bibo` yap |
| `SyntaxError ... expected '}'` ya da `never closed` | Bir blok kapanmamış | Her `{` için bir `}` olmalı. Hata mesajındaki satır numarasına bak |
| `SyntaxError: Expected end of statement ...` | Aynı satırda iki komut var | Her komutu alt satıra yaz |
| `SyntaxError: Single '=' is for assignment...` | Karşılaştırmada `=` kullanılmış | Karşılaştırma için `==` yaz |
| `RuntimeError: Variable 'x' is not defined` | Değişken tanımlanmadan kullanılmış | Önce `x = ...` diye tanımla |
| `RuntimeError: Variable 'x' is not defined yet` | Fonksiyon içinde `x`'e atamadan önce okunmuş | Önce değerini ver: `x = ...` |
| `RuntimeError: '+' cannot combine a list and a number...` | `+` bu iki türle çalışmıyor | İki sayı, iki liste ya da en az bir tarafı metin olan bir birleşim kullan |
| `RuntimeError: '*' cannot repeat a value 1.5 times...` | Metin ya da liste ondalıklı sayıyla tekrarlanmış | Tam sayı kullan: `"ab" * 2`, `[0] * 3` |
| `RuntimeError: List index 3 is out of range...` | Liste sınırı aşılmış | Liste 0'dan başlar; 3 elemanlı listenin indeksleri 0, 1, 2'dir |
| `RuntimeError: Module 'nope' was not found...` | `nope` adında bir modül yok | Adı kontrol et ya da aynı klasöre `nope.bibo` koy. Hazır modüller: `lists`, `math`, `random`, `text` |
| `RuntimeError: Module 'math' has no member 'nope'...` | Modülde o isimde bir üye yok | Üye adını kontrol et; hata mesajı kullanılabilir isimleri sıralar. `_` ile başlayan isimler özeldir |
| `RuntimeError: math.sqrt needs a number that is 0 or more, but got -1.` | `sqrt` negatif sayı kabul etmez | 0 ya da daha büyük bir sayı ver. Hata, modülün dosyasını ve satırını (`bibo\lib\math.bibo`) gösterir |
| `RuntimeError: math.sqrt needs a number, but got string.` | Standart kütüphane fonksiyonuna yanlış türde değer verilmiş | Fonksiyonun istediği türden değer ver (burada sayı) |
| `RuntimeError: stop` (kendi mesajın) | `error("stop")` çağrılmış | Bu bilerek yapılan bir durdurma; mesajı ve satırı kontrol et |
| `SyntaxError: You can only assign to a variable, a list element or a map entry.` | Modül üyesine değer verilmiş (`math.pi = 3`) | Modül üyeleri değiştirilemez; kendi değişkenini kullan |
| REPL'de `...` çıkıyor, komut çalışmıyor | Kapanmamış `(`, `[`, `{` var ya da satır işlemle bitmiş | Devamını yaz; iptal etmek için Ctrl+C |
| Notepad'de yazdığım Türkçe karakterler bozuk | Dosya yanlış kodlamayla kaydedilmiş | Notepad'de Kaydet → Kodlama: UTF-8. VS Code zaten UTF-8 kaydeder |
| VS Code'da Code Runner "Code language not supported or defined." diyor | Code Runner'ın `.bibo` için çalıştırıcısı yok | `.bibo` dosyasını açınca Bibo eklentisi ayarı kendisi ekler; VS Code'u yeniden yükle (ya da **Developer: Reload Window**). Yine olmazsa Bibo'nun oynat düğmesini kullan |
| Bibo'nun oynat düğmesi "Bibo is not installed..." uyarısı veriyor | Bibo bu bilgisayarda kurulu değil (yalnızca VS Code eklentisi var) | Uyarıdaki **Open download page** düğmesine bas ya da `BiboSetup.exe` dosyasını indirip kur; sonra tekrar dene |
| VS Code'da `.bibo` dosyası renklenmiyor, oynat düğmesi yok | Eklenti kurulu değil ya da VS Code yeniden yüklenmemiş | VS Code'u kapatıp aç (ya da **Developer: Reload Window**). Olmazsa `code --list-extensions` çıktısında `axdeshwid.bibo` var mı bak; yoksa 9. bölümün sonundaki gibi kur |

Hata mesajının tamamını oku: içinde dosya adı, satır (`line`) ve sütun (`column`) numarası, sorunlu satır ve tam karakteri gösteren bir `^` işareti vardır. Hata içe aktarılan bir modülün içindeyse dosya adı olarak modülün dosyası görünür (örneğin `...\bibo\lib\math.bibo`).

## 8. Klasörde ne var?

```text
Bibo/
├── bibo/                # dilin motoru
│   ├── launcher.py      # bibo.cmd'nin kullandığı hızlı launcher (python -S, runpy yok)
│   ├── *.py             # lexer, parser, derleyici, bytecode, VM, hızlı arka uç, web/sqlite yardımcıları, REPL
│   └── lib/             # Bibo ile yazılmış standart kütüphane (20 modül)
├── docs/
│   ├── web.md           # web modülü rehberi (İngilizce)
│   ├── website.md       # Bibo ile üretilen site ve yeni sürüm ekleme (İngilizce)
│   ├── examples.md      # her örnek, kodu ve çıktısıyla (İngilizce)
│   ├── comparisons.md   # hız ve kolaylık karşılaştırma merkezi (İngilizce)
│   ├── comparisons/     # çalıştırılabilir Bibo ve Python karşılaştırma uygulamaları + ease.md
│   ├── website/         # Bibo'nun kendisiyle üretilen proje sitesi (site.bibo, templates/, assets/, previews/)
│   ├── github/          # repo ayarları, sürüm notları ve gönderi taslakları (İngilizce)
│   └── tr/              # Türkçe anlatımlar (başlangıç, test, örnekler, web, karşılaştırma)
├── examples/            # hazır örnek programlar (examples/web/ web uygulamaları)
├── tests/               # otomatik testler (1324 test): test_bibo.py, test_v06.py - test_v12.py, test_v23.py - test_v29.py, test_v210.py, test_docs.py, test_ide.py, test_repl_tools.py, test_website.py
├── tools/
│   ├── benchmarks/      # hız karşılaştırmaları, programlar ve JSON sonuçları
│   ├── installer/       # BiboSetup.cs (Windows kurulum kaynağı)
│   ├── vscode/          # VS Code eklentisinin kaynağı
│   ├── self_check.py    # tek komutla kontrol aracı
│   ├── profile_bibo.py  # iki arka uç için aşama süreleri ve cProfile
│   ├── build_vscode_extension.py # dist/bibo-0.8.1.vsix dosyasını üretir
│   ├── build_installer.py # dist/BiboSetup.exe dosyasını (ve vsix'i) üretir
│   └── test_vscode_extension.js # eklenti kontrolleri (Node.js)
├── first_program.bibo   # yeni başlayanlar için ilk program
├── bibo.cmd             # Windows başlatıcı (her klasörden çalışır)
├── pyproject.toml       # pip paketleme ve bibo komutu
├── CHANGELOG.md         # sürümlerde nelerin değiştiği
├── README.md            # İngilizce dokümantasyon
├── README.tr.md         # bu dosya (Türkçe)
├── LICENSE              # MIT
└── .github/
    └── workflows/
        ├── ci.yml       # GitHub Actions: testler ve eklenti kontrolleri
        └── pages.yml    # siteyi Bibo ile derler ve GitHub Pages'e gönderir
```

## 9. Sıradaki adımlar

1. `first_program.bibo` ile oyna: değerleri değiştir, yeni `print` satırları ekle, çalıştır.
2. `examples/` içindeki örnekleri çalıştır ve değiştir:
   - `.\bibo.cmd run examples\modules.bibo`
   - `.\bibo.cmd run examples\word_stats.bibo`
   - `.\bibo.cmd run examples\guess_number.bibo`
   - `.\bibo.cmd run examples\fizzbuzz.bibo`
   - `.\bibo.cmd run examples\lists.bibo`
   - `.\bibo.cmd run examples\flexible_syntax.bibo`
   - `.\bibo.cmd run examples\repeat_and_join.bibo`
   - `.\bibo.cmd run examples\todo_list.bibo`
   - `.\bibo.cmd run examples\closures.bibo`
   Bütün örneklerin kodu ve gerçek çıktısı: [`docs/tr/examples.md`](examples.md).
3. `docs\tr\testing-guide.md` içindeki 13 alıştırmayı çöz.
4. Dilin tamamı için [`dil-rehberi.md`](dil-rehberi.md) ve "Modüller ve standart kütüphane" bölümü.
5. Çevrimdışı kılavuz, terminal araması, statik dışa aktarma ve Python API belgeleri: [`cevrimdisi-kilavuz.md`](cevrimdisi-kilavuz.md) (`bibo docs`, `bibo docs api`). Tkinter editör, kabuk, çalıştırma ve debugger için: [`ide.md`](ide.md) (`bibo ide`). Komut satırı debugger ve profiler: [`hata-ayiklama-profiler.md`](hata-ayiklama-profiler.md).
6. Bir şeyin bozulmadığından emin olmak için: `python tools\self_check.py`.
7. GitHub'daki deponu güncellemek için (istediğinde):

```powershell
git add -A
git commit -m "Add my first program"
git push
```

`git push` giriş isterse tarayıcıda GitHub hesabınla giriş yapman yeterli.

### İstersen: Bibo'yu Windows'a kur

Kurulum dosyasını kendin oluşturmak için:

```powershell
python tools\build_installer.py
```

`dist\BiboSetup.exe` ve `dist\bibo-0.8.1.vsix` oluşur. `BiboSetup.exe` dosyasına çift tıkla; Python kurulumuna benzeyen sihirbaz açılır: ilk sayfada **Install Now** ile varsayılan ayarlarla kur ya da **Customize installation** ile **Optional Features** (VS Code bulunduysa "Bibo extension for VS Code" işaretli gelir) ve **Advanced Options** (PATH, Başlat menüsü kısayolu, kurulum klasörü) sayfalarından seçim yap. Kurulum Python 3.10 veya üzerinin kurulu olup olmadığını kontrol eder ve Bibo'yu `%LOCALAPPDATA%\Programs\Bibo` klasörüne kurar; son sayfada **Setup was successful** görünür. Sonra **yeni** bir terminal açıp `bibo --version` ve `bibo examples\hello.bibo` yazabilirsin. VS Code'u açıksa yeniden başlat (ya da **Developer: Reload Window**); `.bibo` dosyaları Gezgin'de Bibo `[B]` ikonuyla görünür, renklenir ve oynat düğmesiyle çalışır. Code Runner da kuruluysa **Run Code** düğmesi de `.bibo` dosyalarını çalıştırır. Aynı dosyalar GitHub sürümlerinde de var. Kaldırmak için Windows Ayarlar → Yüklü uygulamalar → Bibo Language 2.12.2 → Kaldır yolunu kullanabilirsin; kaldırıcı eklentiyi de siler.

Eklentiyi elle kurmak istersen (örneğin VS Code'u sonradan kurduysan):

```powershell
python tools\build_vscode_extension.py
code --install-extension dist\bibo-0.8.1.vsix
```

VS Code içinde **Extensions: Install from VSIX...** komutuyla `dist\bibo-0.8.1.vsix` dosyasını seçmek de olur. Kaldırmak için `code --uninstall-extension axdeshwid.bibo` yeterlidir. GitHub'dan indirdiğin sürümü kurduysan derlemen gerekmez; `BiboSetup.exe` VS Code'u bulamadıysa sürümün ekindeki `bibo-0.8.1.vsix` dosyasını `code --install-extension bibo-0.8.1.vsix` ile kurabilirsin.
