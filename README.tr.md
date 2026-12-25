# Bibo

[![CI](https://github.com/axdeshwid/bibo/actions/workflows/ci.yml/badge.svg)](https://github.com/axdeshwid/bibo/actions/workflows/ci.yml)

[English](README.md) | **Türkçe**

> **Bibo'yu ilk kez kullanacaksan:** sıfırdan adım adım anlatan [docs/tr/getting-started.md](docs/tr/getting-started.md) rehberinden başla (Türkçe). İçinde hazır bir `first_program.bibo` dosyası ve çift tıklamalık `bibo.cmd` başlatıcısı da var.

Bibo, Python ile sıfırdan yazdığım küçük bir programlama dili. Bir dilin nasıl çalıştığını öğrenmek için başladım ve her sürümde biraz daha büyütüyorum.

Uygulama, harici bağımlılık olmadan Python 3.10+ ile yazılmış yaklaşık 3.300 satır: lexer, parser, bytecode derleyici, yığın sanal makinesi, REPL ve modül yükleyici. Standart kütüphane `bibo/lib/` içinde Bibo ile yazılmış dört modülden (`math`, `text`, `lists`, `random`) ve yaklaşık 720 satırdan oluşuyor; test sayısı 390. `vscode/` klasöründeki VS Code eklentisinin de Node.js ile çalışan 11 kontrolü var.

**Güncel sürüm: v0.5.2** (Code Runner desteği ve Bibo eksikse indirme uyarısı getiren VS Code eklentisi 0.2.0; v0.5.0'daki modüller, standart kütüphane ve kurulum dosyası da dahil). Sürümlerde ne değiştiğini [CHANGELOG.md](CHANGELOG.md) dosyasında bulabilirsin.

## Bu proje hakkında

Bibo'yu dillerin nasıl yapıldığını öğrenmek için geliştiriyorum; bu yüzden kodu baştan sona okunabilecek kadar küçük tutuyorum. Bazı tercihler bu hedeften geliyor:

- Uygulama on bir küçük Python dosyasından oluşuyor; sade kod var, parser üreteci yok.
- Standart kütüphane Bibo'nun kendisiyle (`bibo/lib/`) yazıldı; programlarınla aynı derleyici ve sanal makinede çalışır, aynı zamanda okuma malzemesi olur.
- Bloklar yalnızca `{ }` ile yazılır, girinti önemli değildir. Bir satır işlemden sonra ya da `( )` / `[ ]` içinde alt satıra devam edebilir.
- Bibo küçük konularda Python'dan daha rahattır: her değer koşul olabilir (`0`, `""`, `[]` ve `null` yanlış sayılır), `+` metinle sayıyı birleştirir, `*` metni ve listeyi tekrarlar.
- Hatalar dosyayı, satırı, sütunu, ilgili kaynak satırını ve tam karakteri gösterir. Hata içe aktarılan bir modülün içindeyse gösterilen dosya o modülün dosyasıdır.
- Her sürümde testler, örnekler ve bir benchmark var; dokümanlardaki sayılar gerçekten ölçülen sayılar.

Bibo hâlâ CPython'dan yavaş (aşağıdaki benchmark'larda yaklaşık 9 ile 19 kat) ve yeni bir programlama yaklaşımı getirmiyor. Bugün hız ya da geniş bir ekosistem gerekiyorsa Python, JavaScript veya Rust daha iyi birer araç. Bibo öğrenmek, küçük script'ler yazmak ve bir derleyici ile sanal makinenin nasıl çalıştığını merak edenler için.

## v0.5.2'de neler var?

- VS Code eklentisinde Code Runner desteği: Code Runner kuruluysa ve bir `.bibo` dosyası açıldığında eklenti, kullanıcı ayarlarındaki `code-runner.executorMapByFileExtension` ayarına `".bibo": "bibo"` girdisini ekler (kullanıcı daha önce kendi `.bibo` girdisini yazmadıysa); böylece Code Runner'ın **Run Code** düğmesi de Bibo dosyalarını çalıştırır. Code Runner'ın diğer varsayılanları değişmez
- Bibo hiç kurulu değilse indirme bağlantısı gösteren uyarı: Bibo'nun oynat düğmesi ve **Bibo: Open Bibo REPL** komutu, `BiboSetup.exe` indirme adresini yazar ve **Open download page** düğmesi sunar
- `vscode/` klasöründeki `axdeshwid.bibo` 0.2.0 VS Code eklentisi: `.bibo` dosyaları için sözdizimi renklendirme ve düzenleyici başlığındaki oynat düğmesiyle dosyayı kaydedip terminalde çalıştırma
- VS Code komut paletinde **Bibo: Open Bibo REPL** komutu ve başlatıcı seçmek için `bibo.executable` ayarı
- `BiboSetup.exe` VS Code'u (stable ya da Insiders) bulursa eklentiyi otomatik kurar; kurulum penceresinde onay kutusu ve atlamak için `/NOVSCODE` seçeneği var. Kaldırıcı eklentiyi de kaldırır
- `bibo-0.2.0.vsix` sürüme ekleniyor (`python tools/build_vscode_extension.py` ile `dist/` içine derlenir) ve elle `code --install-extension bibo-0.2.0.vsix` komutuyla ya da VS Code'da **Extensions: Install from VSIX...** ile kurulabilir
- Modüller: `import math`, `import text as t`, `import lists, random`, `from math import sqrt, pi as circle` ve `modül.üye` erişimi
- `bibo/lib/` içinde Bibo ile yazılmış standart kütüphane: `math`, `text`, `lists` ve `random`
- Modül kuralları: bir modül program başına bir kez çalışır, kendi genel isimlerini tutar ve `_` ile başlamayan her ismi dışarı açar. Önce standart kütüphaneye, sonra programın klasörüne bakılır
- `error("mesaj")` programı okunaklı bir mesajla durdurur; bir modülün içindeki hata o modülün dosyasını ve satırını gösterir
- Çağrı sonucunu doğrudan çağırma: `make_adder(5)(3)`
- Windows kurulum dosyası `BiboSetup.exe` (Başlat menüsü kısayolu, PATH'e eklenen `bibo` komutu, Windows Ayarlar'dan kaldırma) ve `bibo` komutu için `pip install .`
- Proje klasöründeki `bibo.cmd` artık her klasörden çalışıyor ve Python'u `py -3` ya da `python` ile buluyor
- Değişkenler; `#` ya da `//` ile yorumlar; sayılar, metinler, mantıksal değerler (`true`, `false`, `True`, `False`) ve boş değer (`null`, `None`)
- Listeler: `[1, 2, 3]`, indeksleme (`items[0]`, `items[-1]`), indekse atama (`items[0] = 5`) ve listeleri birleştiren `+`
- Metinlerde indeksleme (`"hello"[0]`), kaçış dizileri ve tekrar (`"ab" * 3`)
- İşlemler: `+ - * / %`, karşılaştırmalar (`== != < <= > >=`), `and`, `or`, `not`
- Doğruluk değeri: `if`, `while`, `and`, `or` ve `not` her değeri kabul eder; `0`, `0.0`, `""`, `[]`, `false` ve `null` yanlıştır
- `+` bir taraf metinse değerleri metin olarak birleştirir; `*` metin ve listeyi iki taraftan birindeki tam sayıyla tekrarlar
- `{ ... }` bloklarıyla `if`, `elif`, `else if`, `else`; girinti serbest, ifadeler işlemden sonra ya da parantez içinde satırlara bölünebilir
- `break` ve `continue` destekli `while` döngüleri ve `for x in liste { ... }` döngüleri (listeler ve metinler)
- Fonksiyonlar: `fn ad(a, b) { ... return ... }`, değer olarak kullanılabilen fonksiyonlar, 1.000 çağrıya kadar özyineleme, closure'lar, yerel kapsamlar
- Bytecode derleyici ve sık kullanılan kalıpları birleştiren komutlara sahip yığın sanal makinesi
- Hazır fonksiyonlar: `print`, `input`, `len`, `type`, `str`, `num`, `append`, `pop`, `range`, `error`
- Satır sonundaki işlem ya da anahtar kelimeden sonra devam eden ve `import` kabul eden etkileşimli kabuk (REPL)
- Dosya, satır, sütun ve `^` işaretçisi gösteren hata mesajları

## Hızlı Başlangıç

Python 3.10 veya üzeri gerekir.

### Windows'ta: kurulum dosyası

[En son sürümden](https://github.com/axdeshwid/bibo/releases/latest) `BiboSetup.exe` dosyasını indir ve çift tıkla. Kurulum şunları yapar:

- Python 3.10 veya üzerinin kurulu olup olmadığını kontrol eder (`py -3` ya da `python`); yoksa python.org'u açan bir düğme gösterir;
- Bibo'yu standart kütüphane, örnekler, Türkçe rehberler ve bu README ile birlikte `%LOCALAPPDATA%\Programs\Bibo` klasörüne çıkarır;
- Bu klasörü kullanıcı PATH'ine ekler, böylece yeni bir terminalde `bibo` komutu çalışır;
- Başlat menüsüne "Bibo" kısayolu koyar ve Windows Ayarlar → Uygulamalar listesine kaldırıcıyı kaydeder;
- VS Code kuruluysa (stable ya da Insiders) Bibo eklentisini VS Code'a kurar; böylece `.bibo` dosyaları renklenir ve oynat düğmesiyle çalışır.

Kurduktan sonra **yeni** bir terminal aç ve şunları çalıştır:

```powershell
bibo --version
bibo examples\hello.bibo
bibo
```

Kurulum ayrıca `/S` (sessiz), `/D=<klasör>` (başka bir klasöre kur), `/NOPATH`, `/NOSTARTMENU`, `/NOREG` ve `/NOVSCODE` (PATH, kısayol, kayıt defteri ya da VS Code eklentisini atla) seçeneklerini kabul eder. Sessizce kaldırmak için `"%LOCALAPPDATA%\Programs\Bibo\uninstall.exe" /UNINSTALL /S` komutunu çalıştır. Sessiz kurulum başarısız olursa `%TEMP%\BiboSetup-error.log` dosyasına hata yazar ve 1 koduyla çıkar.

### VS Code'da

Kurulum VS Code'u bulursa Bibo eklentisini kurar. VS Code'u yeniden aç (zaten açıksa **Developer: Reload Window** komutunu çalıştır), sonra herhangi bir `.bibo` dosyasını aç. Dosya renklenir ve düzenleyici başlığında bir oynat düğmesi çıkar; bu düğme dosyayı kaydedip terminalde çalıştırır, yani `input()` kullanan programlar da çalışır. Komut paletinden **Bibo: Open Bibo REPL** komutuyla etkileşimli kabuğu açabilirsin.

Code Runner da kuruluysa **Run Code** düğmesi artık `.bibo` dosyalarıyla da çalışır. Bir `.bibo` dosyası açıldığında Bibo eklentisi, kullanıcı ayarlarındaki `code-runner.executorMapByFileExtension` ayarına `".bibo": "bibo"` girdisini ekler; kullanıcı, çalışma alanı ya da klasör ayarlarında `.bibo` girdisini zaten yazdıysa dokunmaz. Code Runner'ın diğer varsayılanları olduğu gibi kalır. Code Runner komutu varsayılan olarak Output panelinde çalıştırdığı için `input()` orada çalışmaz; girdi okuyan programlar için `code-runner.runInTerminal` ayarını `true` yap ya da her zaman terminal açan Bibo'nun oynat düğmesini kullan.

Bibo'nun kendisi hiç kurulu değilse (örneğin yalnızca eklentiyi kurduysan) Bibo'nun oynat düğmesi ve **Bibo: Open Bibo REPL** komutu, indirme bağlantısını gösteren bir uyarı ve **Open download page** düğmesi çıkarır.

Kurulum VS Code'u bulamadıysa ya da eklentiyi atladıysan [en son sürümden](https://github.com/axdeshwid/bibo/releases/latest) `bibo-0.2.0.vsix` dosyasını indir ve şu komutla kur:

```bash
code --install-extension bibo-0.2.0.vsix
```

VS Code içinde **Extensions: Install from VSIX...** komutuyla indirdiğin dosyayı seçmek de olur. Eklentiyi kaldırmak için `code --uninstall-extension axdeshwid.bibo` yazabilirsin.

Kaynak klasöründen kendin derlemek istersen:

```bash
python tools/build_vscode_extension.py
code --install-extension dist/bibo-0.2.0.vsix
```

### Kaynak klasöründen

```bash
git clone https://github.com/axdeshwid/bibo.git
cd bibo

# Bir programı çalıştır
python -m bibo examples/hello.bibo

# Etkileşimli kabuğu aç
python -m bibo

# Aynısını Windows başlatıcısıyla yap (her klasörden çalışır)
bibo.cmd examples\hello.bibo

# Testleri çalıştır
python -m unittest

# CPython ile hızı karşılaştır
python benchmarks/run_benchmarks.py
```

Windows'ta `python` komutu tanınmıyorsa `py -m bibo ...` deneyebilirsin. Kaynak klasörde `bibo.cmd` senin yerine `bibo` paketini çağırır; yani hiçbir şey kurmadan `bibo.cmd examples\hello.bibo` çalışır.

### pip ile

```bash
pip install .
bibo --version
bibo examples/hello.bibo
```

Bu komut, bu depoyu klonladığın klasörden `bibo-lang` paketini, standart kütüphane dosyalarını ve `bibo` komutunu kurar. Kaldırmak için `pip uninstall bibo-lang` yaz. Paket PyPI'da yayınlanmadı.

### Kurulum dosyasını kendin oluşturmak

```bash
python tools/build_installer.py
```

Bu komut .NET Framework 4.x ile gelen C# derleyicisini (`csc.exe`, Windows'ta) kullanır. `tools/build_vscode_extension.py` ile `dist/bibo-0.2.0.vsix` dosyasını yeniden üretir, `dist/BiboSetup.exe` dosyasını oluşturur ve ikisini de kurulumun içine gömer. Dışarıdan hiçbir şey indirmez.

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

Dosyayı `hello.bibo` adıyla kaydet ve `bibo hello.bibo` (ya da kaynak klasörde `python -m bibo hello.bibo`) ile çalıştır.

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
| Modül | `import math`, ardından `math` | `"module"` |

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
| 1 | `( ... )`, `ad(...)`, `deger[indeks]`, `modül.üye` | parantez, fonksiyon çağrısı, indeksleme, üye erişimi |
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

### Modüller ve standart kütüphane

Modül, kendi genel isimlerine sahip bir `.bibo` dosyasıdır. `import` ile yüklenir:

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

- `import ad` bir modülü yükler ve `ad` değişkenine bağlar.
- `import ad as takma` başka bir isim kullanır. `import a, b` tek satırda birkaç modül yükler.
- `from ad import üye` tek bir açık üyeyi değişkene kopyalar. `from ad import üye as takma` ismini değiştirir. `from ad import *` desteklenmiyor.
- `modül.üye` bir üyeyi okur; bu bir fonksiyon ya da `math.pi` gibi bir değer olabilir. Yalnızca modüllerin üyeleri vardır: sayı üzerinde `x.y` çalışma zamanı hatası verir. Üyeye atama yapmak (`math.pi = 3`) sözdizimi hatasıdır.
- Modül bir değerdir ve türü `"module"`dür. `print(math)` ekrana `<module math>` yazar. Aynı modülü tekrar içe aktarmak aynı modülü döndürür ve dosya ikinci kez çalışmaz; böylece modülün içindeki isimler ve listeler değerlerini korur.
- `_` ile başlayan isimler özeldir. `text._lowercase` ve `from text import _lowercase` hata verir. Bu kural standart kütüphane için de geçerlidir.
- Bibo önce standart kütüphaneye (`bibo/lib/`), sonra çalıştırdığın programın klasöründe `ad.bibo` dosyasına bakar. Standart kütüphane isimleri (`lists`, `math`, `random`, `text`) ayrılmıştır; bu yüzden klasördeki bir `math.bibo` gerçek `math` modülünün yerini alamaz. Bir modül bulunamazsa hata mesajı standart kütüphane isimlerini sıralar.
- Modüller başka modülleri içe aktarabilir. Döngüsel içe aktarma yasaktır: `a`, `b`'yi içe aktarırken `b` de `a`'yı içe aktarırsa program `Circular import: a -> b -> a.` mesajıyla durur.
- Bir fonksiyonun içindeki `import`, diğer atamalar gibi o fonksiyon çağrısına özeldir. İsim dışarıda görünmez; `import` satırından önce okumak `Variable '...' is not defined yet.` hatası verir.
- Bir modülün içindeki kod hata verirse hata mesajı o modülün kendi dosyasını, satırını ve kaynak satırını gösterir.
- Modül isimleri düz isimlerdir: henüz paket ya da `import a.b` gibi noktalı isimler yoktur.

Standart kütüphanede dört modül var:

| Modül | İçindekiler |
|---|---|
| `math` | `pi`, `e`, `abs`, `min`, `max`, `floor`, `ceil`, `round`, `sqrt`, `power`, `gcd`, `factorial`, `clamp` |
| `text` | `upper`, `lower`, `capitalize`, `trim_left`, `trim_right`, `trim`, `starts_with`, `ends_with`, `contains`, `index_of`, `replace`, `split`, `words`, `join`, `reverse` |
| `lists` | `sum`, `min`, `max`, `contains`, `index_of`, `reverse`, `slice`, `sort`, `unique` |
| `random` | `seed`, `random`, `randint`, `choice`, `shuffle` |

#### math

| Üye | Görevi |
|---|---|
| `pi`, `e` | Sabitler: 3.141592653589793 ve 2.718281828459045 |
| `abs(x)` | Mutlak değer |
| `min(a, b)`, `max(a, b)` | İki sayıdan ya da iki metinden küçük veya büyük olanı |
| `floor(x)`, `ceil(x)` | Aşağı ya da yukarı tam sayıya yuvarlar |
| `round(x)` | En yakın tam sayı; yarım kalanlar sıfırdan uzağa gider (`2.5` -> `3`, `-2.5` -> `-3`) |
| `sqrt(x)` | 0 ya da daha büyük bir sayının karekökü |
| `power(base, exp)` | `base` üssü tam sayı `exp`; negatif üs `1 / ...` verir |
| `gcd(a, b)` | İki tam sayının en büyük ortak böleni |
| `factorial(n)` | 0 ya da daha büyük tam sayı `n` için `n!` (`factorial(0)` = 1) |
| `clamp(x, low, high)` | `x` değerini `low` ile `high` aralığında tutar |

```bibo
import math
print(math.sqrt(2))          # 1.414213562373095
print(math.round(2.5))       # 3
print(math.factorial(5))     # 120
print(math.clamp(15, 0, 10)) # 10
```

#### text

Tüm fonksiyonlar (aksi yazmadıkça) metin alır ve metni (ya da listeyi) değiştirmeden yeni bir metin (ya da liste) döndürür.

| Fonksiyon | Görevi |
|---|---|
| `upper(s)`, `lower(s)` | ASCII harfleri (`a-z`, `A-Z`) değiştirir; diğer karakterler olduğu gibi kalır |
| `capitalize(s)` | İlk harfi büyük yapar, gerisi olduğu gibi kalır |
| `trim_left(s)`, `trim_right(s)`, `trim(s)` | Boşluk, sekme ve satır sonlarını soldan, sağdan ya da iki taraftan siler |
| `starts_with(s, önek)`, `ends_with(s, sonek)`, `contains(s, parça)` | `true` ya da `false` |
| `index_of(s, parça)` | `parça`nın `s` içindeki ilk konumu, yoksa `-1` |
| `replace(s, eski, yeni)` | Her `eski`yi `yeni` ile değiştirir; `eski` boş olamaz |
| `split(s, ayırıcı)` | Ayırıcılar arasındaki parçaların listesi: `split("a,b,c", ",")` -> `["a", "b", "c"]`; ayırıcı boş olamaz |
| `words(s)` | Boşluk, sekme ve satır sonlarından bölünmüş kelimelerin listesi; boş parçalar atlanır |
| `join(liste, ayırıcı)` | Liste elemanlarını aralarına ayırıcı koyarak birleştirir: `join(["a", "b"], "-")` -> `"a-b"` |
| `reverse(s)` | Metnin tersten yazılışı |

```bibo
import text
print(text.upper("Bibo"))                # BIBO
print(text.trim("  hi  "))               # hi
print(text.split("a,b,c", ","))          # ["a", "b", "c"]
print(text.join(["a", "b", "c"], " | ")) # a | b | c
```

#### lists

| Fonksiyon | Görevi |
|---|---|
| `sum(liste)` | Tüm elemanları toplar; boş liste `0` verir |
| `min(liste)`, `max(liste)` | En küçük ya da en büyük eleman; boş liste hata verir |
| `contains(liste, deger)` | `deger` listede varsa `true` |
| `index_of(liste, deger)` | İlk `deger`in konumu, listede yoksa `-1` |
| `reverse(liste)` | Elemanları ters sırada olan yeni bir liste |
| `slice(liste, bas, son)` | `bas`tan başlayıp `son`a kadar (son dahil değil) yeni bir liste; negatif konumlar sondan sayar |
| `sort(liste)` | Küçükten büyüğe sıralı yeni bir liste; asıl liste değişmez. Tüm elemanlar sayı ya da tümü metin olmalı |
| `unique(liste)` | Her değerden bir kez, ilk görüldüğü sırayla yeni bir liste |

```bibo
import lists
numbers = [7, 2, 9, 2, 4]
print(lists.sum(numbers))          # 24
print(lists.sort(numbers))         # [2, 2, 4, 7, 9]
print(lists.unique(numbers))       # [7, 2, 9, 4]
print(lists.slice(numbers, 1, 3))  # [2, 9]
print(lists.slice(numbers, -2, len(numbers)))  # [2, 4]
print(numbers)                     # [7, 2, 9, 2, 4]
```

#### random

`random`, oyunlar ve testler için küçük bir sözde rastgele sayı üreticisidir. Program her çalıştığında aynı sabit durumdan başlar; `seed(n)` bu durumu yeniden kurar, yani aynı tam sayıyla `seed` çağırmak aynı diziyi verir. Bu sayılar şifreler ya da gerçek rastgelelik gerektiren şeyler için güvenli değildir.

| Fonksiyon | Görevi |
|---|---|
| `seed(n)` | Üreticiyi tam sayı `n` ile baştan başlatır |
| `random()` | 0'dan başlayıp 1'den küçük bir sayı |
| `randint(low, high)` | `low` ile `high` arasında, iki uç dahil, tam sayı |
| `choice(liste)` | Listedeki bir elemanı şansla seçer; boş liste hata verir |
| `shuffle(liste)` | Listeyi yerinde karıştırır ve döndürür |

```bibo
import random
random.seed(99)
print(random.randint(1, 6))                     # 4
print(random.choice(["math", "text", "lists"])) # lists
```

Standart kütüphane argümanlarını kontrol eder ve hataları sade bir dille anlatmak için `error()` hazır fonksiyonunu kullanır: `math.sqrt("x")` çağrısı `math.sqrt needs a number, but got string.` mesajını verir.

### Hazır fonksiyonlar

| Fonksiyon | Görevi | Örnek |
|---|---|---|
| `print(...)` | Değerleri aralarında boşlukla yazdırır, sonra satır sonuna geçer | `print("x =", 5)` |
| `input(prompt?)` | Kullanıcıdan bir satır okur, metin olarak döndürür | `name = input("Name: ")` |
| `len(metin_veya_liste)` | Metnin karakter sayısı ya da listenin eleman sayısı | `len("Bibo")` -> `4`, `len([1, 2])` -> `2` |
| `type(value)` | Tür adı: `"number"`, `"string"`, `"bool"`, `"null"`, `"list"`, `"function"`, `"module"` | `type(3)` -> `"number"` |
| `str(value)` | Değeri metne çevirir | `str(42)` -> `"42"` |
| `num(value)` | Metni (ya da sayıyı) sayıya çevirir | `num("3.14")` -> `3.14` |
| `append(liste, deger)` | Listenin sonuna değer ekler (listeyi değiştirir) | `append(items, 4)` |
| `pop(liste)` | Listenin son elemanını çıkarır ve döndürür | `last = pop(items)` |
| `range(stop)` / `range(start, stop)` / `range(start, stop, step)` | Döngüler için sayı listesi döndürür | `range(1, 4)` -> `[1, 2, 3]` |
| `error(mesaj)` | Programı durdurur ve `mesaj`ı çalışma zamanı hatası olarak gösterir | `error("Not allowed")` |

`error(mesaj)` standart kütüphanenin hatalı argümanları bildirme şeklidir. Kendi fonksiyonlarında da çağırabilirsin; örneğin `if age < 0 { error("Age cannot be negative.") }` programı bu cümleyle, dosya, satır ve `^` işaretçisiyle durdurur.

### Etkileşimli kabuk (REPL)

`bibo` komutunu (ya da kaynak klasörde `python -m bibo` komutunu) argümansız çalıştırınca REPL açılır. Yazdığın her satırı hemen çalıştırır ve ifadelerin sonucunu ekrana yazar:

```text
Bibo 0.5.2 - interactive shell
Press Ctrl+D (on Windows: Ctrl+Z, then Enter) to exit.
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

```text
RuntimeError: Module 'nope' was not found. Use a standard library module (lists, math, random, text) or put nope.bibo in the program folder. (example.bibo, line 1, column 1)
  1 | import nope
    | ^
```

Hata içe aktarılan bir modülün içinde olursa dosya, satır ve kaynak satırı o modüle ait olur:

```text
RuntimeError: math.sqrt needs a number that is 0 or more, but got -1. (...\bibo\lib\math.bibo, line 90, column 9)
  90 |         error("math.sqrt needs a number that is 0 or more, but got " + x + ".")
     |         ^
```

Hata mesajları dilin hedef kitlesi uluslararası olduğu için İngilizcedir.

### Bilinen sınırlar (v0.5.2)

- Editör desteği şimdilik yalnızca VS Code eklentisiyle var; diğer editörlerde `.bibo` dosyaları düz metin görünür.
- Henüz sözlük (map), küme ya da demet (tuple) yok.
- Liste dilimleme sözdizimi (`items[1:3]`) ve metotlar yok. Standart kütüphanedeki `lists.slice` fonksiyonunu ya da `append`, `pop`, `len` ve `range` hazır fonksiyonlarını kullan.
- `range` gerçek bir liste döndürür; çok büyük aralıklar bellek kullanır.
- Varsayılan parametre, anahtar kelimeli argüman ya da isimsiz fonksiyon yok.
- `global` veya `nonlocal` yok: bir fonksiyon dıştaki değişkene atama yapamaz. Yeni değeri `return` ile döndür. Fonksiyon içinde atanan bir isim tüm çağrı boyunca yereldir; bu yüzden yerel değişkeni atadıktan sonra oku.
- Paket, noktalı modül adı (`import a.b`) ya da `from x import *` yok. Döngüsel içe aktarma yasak.
- Standart kütüphane isimleri (`lists`, `math`, `random`, `text`) ayrılmıştır; aynı adlı bir yerel dosya bunların yerini alamaz.
- İçe aktarılan modül dosyaları yalnızca standart kütüphanede ve çalışan programın klasöründe aranır.
- Metinler birden fazla satıra yayılamaz.
- Atama bir deyimdir: `x = y = 1` çalışmaz ve `=` ifade içinde kullanılamaz.
- Sayılarda ondalık ayırıcı noktadır: `3,14` değil `3.14`.
- Özyineleme 1.000 iç içe çağrıyla sınırlıdır.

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
| [`examples/modules.bibo`](examples/modules.bibo) | `math`, `text`, `lists` ve `random` standart kütüphane modüllerini kullanma |
| [`examples/word_stats.bibo`](examples/word_stats.bibo) | `text` ile kelime sayma, en uzun kelimeyi bulma ve metni ters çevirme |
| [`examples/guess_number.bibo`](examples/guess_number.bibo) | `random`, `input` ve `while` ile sayı tahmin oyunu |

```bash
bibo examples/lists.bibo
```

## Performans

[`benchmarks/run_benchmarks.py`](benchmarks/run_benchmarks.py) aynı iki programı Bibo ve CPython ile çalıştırır. Aşağıdaki sonuçlar Windows'ta Python 3.11.6 ile alındı (3 çalıştırmanın en iyisi, süreç başlangıcı dahil):

| Benchmark | Bibo v0.4.0 | Bibo v0.5.0 | CPython 3.11 | Oran (v0.5.0) |
|---|---|---|---|---|
| Özyinelemeli `fib(25)` (242.785 çağrı) | 1,405 sn | 1,431 sn | 0,075 sn | ~19 kat yavaş |
| `while` döngüsü, 200.000 tur | 0,768 sn | 0,758 sn | 0,086 sn | ~9 kat yavaş |

v0.5.0, v0.4.0 ile aynı bytecode derleyicisini ve yığın sanal makinesini kullanıyor; ölçülen süreler hemen hemen aynı. v0.5.1 ve v0.5.2 derleyiciyi, sanal makineyi ve standart kütüphaneyi değiştirmiyor; bu yüzden v0.5.0 süreleri hâlâ geçerli. Derleyici sık kullanılan komut kalıplarını (`total = total + i`, `i = i + 1` gibi) tek birleşik komuta çevirir; fonksiyon çağrıları Python özyinelemesi yerine açık bir çağrı yığını kullanır.

Her Bibo komutu hâlâ Python koduyla çalıştırılır; CPython ise C ile derlenmiş bytecode çalıştırır. Bu yüzden saf hesaplamada Bibo hâlâ daha yavaş. [`benchmarks/README.md`](benchmarks/README.md) içindeki sayılar derleyici, sanal makine ya da standart kütüphane değiştiğinde yeniden ölçülür.

Bibo öğrenmek ve zamanının çoğunu girdi bekleyerek geçiren küçük script'ler için yeterli. Ağır sayısal hesaplar için henüz uygun değil.

## Proje Yapısı

```text
Bibo/
├── bibo/
│   ├── __init__.py      # paket giriş noktası, run() kolaylığı ve sürüm
│   ├── __main__.py      # komut satırı: bibo / python -m bibo
│   ├── tokens.py        # token türleri
│   ├── lexer.py         # kaynak kod -> token'lar
│   ├── ast_nodes.py     # AST düğüm sınıfları
│   ├── parser.py        # token'lar -> AST
│   ├── bytecode.py      # komut kodları ve Code nesneleri
│   ├── compiler.py      # AST -> bytecode, yerel yuvalar, peephole iyileştirici
│   ├── vm.py            # yığın sanal makinesi, değerler, modüller, hazır fonksiyonlar
│   ├── repl.py          # etkileşimli kabuk
│   ├── errors.py        # hata sınıfları ve hata biçimlendirme
│   └── lib/             # Bibo ile yazılmış standart kütüphane
│       ├── math.bibo
│       ├── text.bibo
│       ├── lists.bibo
│       └── random.bibo
├── installer/
│   └── BiboSetup.cs     # Windows kurulum kaynağı (C#, .NET Framework 4)
├── vscode/              # VS Code eklentisi (dil, renklendirme, çalıştırma düğmesi, Code Runner kurulumu)
│   ├── package.json
│   ├── extension.js
│   ├── language-configuration.json
│   ├── syntaxes/bibo.tmLanguage.json
│   └── media/           # oynat düğmesi simgeleri
├── examples/            # örnek Bibo programları
├── benchmarks/          # CPython ile hız karşılaştırmaları
├── tests/               # otomatik testler (unittest)
├── tools/
│   ├── self_check.py    # tek komutla kontrol aracı
│   ├── build_vscode_extension.py # dist/bibo-0.2.0.vsix dosyasını üretir
│   ├── build_installer.py # dist/BiboSetup.exe dosyasını (ve vsix'i) üretir
│   └── test_vscode_extension.js # eklenti yardımcıları için kontroller (Node.js)
├── docs/
│   ├── github/          # repo ayarları, sürüm notları ve gönderi taslakları (İngilizce)
│   └── tr/              # Türkçe anlatımlar (başlangıç, test, paylaşım rehberi)
├── first_program.bibo   # yeni başlayanlar için ilk program
├── bibo.cmd             # Windows başlatıcı (her klasörden çalışır)
├── pyproject.toml       # pip paketleme ve bibo komutu
├── CHANGELOG.md         # sürümlerde nelerin değiştiği
├── README.md            # İngilizce dokümantasyon
├── README.tr.md         # bu dosya (Türkçe)
├── .github/
│   └── workflows/ci.yml # GitHub Actions: testler ve eklenti kontrolleri
├── LICENSE              # MIT
└── .gitignore           # derleme çıktılarını, dist/ dahil, yok sayar
```

## Bibo nasıl çalışır?

Kaynak kod şu aşamalardan geçer:

```text
dosya.bibo -> [Lexer] -> token'lar -> [Parser] -> AST -> [Compiler] -> bytecode -> [VM] -> çıktı
```

1. Lexer (`lexer.py`) metni token'lara böler: sayılar, metinler, isimler, işleçler, anahtar kelimeler ve satır sonları. `age = 18` → `IDENT("age")`, `OP("=")`, `NUMBER(18)`, `NEWLINE`. `#` ve `//` işaretlerini yorum sayar; `( )` ve `[ ]` içindeki satır sonlarını atlar.
2. Parser (`parser.py`) token'lardan bir ağaç (AST) kurar; dilin grameri dosyanın en başında yazılı. Her düğüm bir işi temsil eder: değer atamak, fonksiyon tanımlamak, döngü çalıştırmak, modül içe aktarmak ya da `.` ile üye okumak gibi.
3. Derleyici (`compiler.py`) AST'yi `Code` nesnelerine (`bytecode.py`) çevirir: her komut için `(opcode, argüman)` çiftlerinden oluşan düz bir liste ve her komutun kaynak satırı ile sütunu. Hangi isimlerin bir fonksiyonda yerel olduğuna derleme sırasında karar verir, yerellere yuva numarası verir ve closure'lar için dıştaki yerelleri hücrelerde saklar. Bir peephole (göz dikizleme) adımı, `total = total + i` gibi sık kalıpları birleşik komutlarla değiştirir. `import` ve `from ... import` içe aktarma komutlarına, `ad.üye` ise üye okuma komutuna derlenir.
4. VM (`vm.py`) bytecode'u bir operand yığınıyla çalıştırır. Her komut için bir Python fonksiyonu vardır; Bibo'nun çağrı yığınını bir Python listesinde tutar (böylece Bibo özyinelemesi Python özyinelemesini kullanmaz) ve Bibo listeleri için sıradan Python listelerini kullanır. Listeler referansla paylaşılır; `append` ve indeks ataması aynı liste nesnesini değiştirir. `print`, `len`, `range` ve `error` gibi hazır fonksiyonlar da aynı dosyadadır.
5. Modüller VM tarafından ilk `import` sırasında yüklenir. VM önce `bibo/lib/` klasörüne, sonra program dosyasının yanına bakar; modülü derler, kendi genel isimlerinde bir kez çalıştırır ve `Module` nesnesini VM'deki bir önbellekte tutar. Böylece ikinci `import` aynı nesneyi döndürür. Modül fonksiyonları modülün genel isimlerine bağlı kalır; `random` modülünün çağrılar arasında durumunu hatırlaması böyle olur. `bibo/lib/` içindeki standart kütüphane dosyaları Bibo ile yazılmıştır ve senin kodunla aynı VM'de çalışır.

Bir şey ters giderse lexer, parser ya da VM bir `BiboSyntaxError` veya `BiboRuntimeError` fırlatır. `errors.py` bunu dosya, satır, sütun, kaynak satırı ve hatalı karakterin altındaki bir `^` ile biçimlendirir. İçe aktarılan bir modül çalışırken oluşan hatalar o modülün dosya adını ve kaynak metnini taşır; böylece mesaj hata veren modül satırını gösterir.

## Test Etme

Proje klasöründe:

```bash
python tools/self_check.py                                 # tek komutla kontrol
python -m unittest                                         # 390 testin hepsi, ~5 saniye
python -m unittest tests.test_bibo.TestModules -v          # modül ve import testleri
python -m unittest tests.test_bibo.TestStandardLibrary -v  # standart kütüphane testleri
python -m unittest tests.test_bibo.TestBytecodeFusion -v   # birleşik bytecode komutları
python -m bibo examples/modules.bibo                       # tek bir örneği çalıştır
python -m bibo                                             # REPL'i aç
python benchmarks/run_benchmarks.py                        # CPython ile hızı karşılaştır
node tools/test_vscode_extension.js                        # VS Code eklentisi için 11 kontrol
python tools/build_vscode_extension.py                     # dist/bibo-0.2.0.vsix oluştur
python tools/build_installer.py                            # dist/BiboSetup.exe oluştur (ve vsix)
```

Testler aritmetiği, metinleri, değişkenleri, mantığı, `if` / `else if`, `while`, fonksiyonları, closure'ları, kapsamları, `break` / `continue`'yu, listeleri, indekslemeyi, `for` döngülerini, liste fonksiyonlarını, sözdizimi ve çalışma zamanı hatalarını, REPL'i, tüm örnek dosyaları, benchmark çıktılarını ve komut satırını denetler. v0.5 testleri ayrıca import ve takma adları, `from ... import`, modül önbelleği ve özel isimleri, eksik modül ve üyeleri, döngüsel importları, modül içindeki hata konumlarını, her standart kütüphane modülünü, `error()` hazır fonksiyonunu, çağrı sonucunu çağırmayı ve yeni örnekleri kapsar. VS Code eklentisinin `tools/test_vscode_extension.js` dosyasında Node.js ile çalışan 11 kontrolü vardır; başlatıcı seçimini, PATH aramasını, argüman tırnaklamasını ve Code Runner kurulumunu denetler. Code Runner kurulumu ayrıca VS Code içinde geçici bir profille test edildi (bir `.bibo` dosyası, Code Runner'ın kendi eşlemelerini silmeden `.bibo` çalıştırıcısını alıyor).

Aynı testler ve self check her `main` push'unda GitHub Actions'ta da çalışır: Ubuntu'da Python 3.10-3.14, Windows'ta Python 3.13 ile birlikte eklenti kontrolleri ve eklenti derlemesi (`.github/workflows/ci.yml`).

Türkçe anlatımlar: [`docs/tr/getting-started.md`](docs/tr/getting-started.md) (sıfırdan başlangıç) ve [`docs/tr/testing-guide.md`](docs/tr/testing-guide.md) (test etme + küçük alıştırmalar).

## Yol Haritası

| Sürüm | Hedef | Durum |
|---|---|---|
| **v0.1.0** | Çekirdek dil: değişkenler, ifadeler, `if` / `else if` / `else`, `while`, hazır fonksiyonlar, REPL, testler, dokümanlar | Bitti |
| **v0.2.0** | Fonksiyonlar ve akış kontrolü: `fn`, `return`, yerel kapsamlar, closure'lar, özyineleme, `break`, `continue` | Bitti |
| **v0.3.0** | Listeler ve döngüler: `[1, 2, 3]`, indeksleme, `for x in list { ... }`, `append`, `pop`, `range`, metin indeksleme | Bitti |
| **v0.4.0** | Esnek sözdizimi, daha rahat işlemler, bytecode derleyici ve yığın sanal makinesi | Bitti |
| **v0.5.0** | Modüller (`import`), Bibo ile yazılmış standart kütüphane (`math`, `text`, `lists`, `random`), `bibo` komutu ve Windows kurulum dosyası | Bitti |
| **v0.5.1** | VS Code eklentisi (sözdizimi renklendirme, çalıştırma düğmesi, REPL komutu); Windows kurulum dosyası eklentiyi otomatik kurar | Bitti |
| **v0.5.2** | VS Code eklentisi 0.2.0: Code Runner desteği ve Bibo eksikse indirme uyarısı | Bitti |
| **v0.6.0** | Sözlükler ve kümeler, daha fazla liste ve metin fonksiyonu, web oyun alanı | Sırada |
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
