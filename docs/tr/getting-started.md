# Bibo'ya Başlangıç: sıfırdan ilk programa

Bu rehber hiç kod yazmamış biri için hazırlandı. Sonunda Bibo'yu kendi bilgisayarında açıp, kendi programını yazıp çalıştırıyor olacaksın. 10-15 dakika sürer. Takıldığın yer olursa en alttaki "Sık takıldığın yerler" bölümüne bak.

> Not: Bibo'nun kodu, dosya adları ve komutları İngilizcedir; Türkçe sadece bu rehber gibi anlatım dosyalarındadır.

## En kısa cevap

- Bibo bilgisayarında şu klasörde duruyor: `C:\Bibo`
- Bibo'yu ayrıca kurman gerekmiyor. Python bilgisayarında zaten kurulu ve Bibo onunla çalışıyor.
- Üç şey yapacaksın: **klasörde terminal açmak**, **`.bibo` dosyasına kod yazmak**, **`python -m bibo dosya.bibo` komutuyla çalıştırmak**.

## 1. Terminali Bibo klasöründe aç

Terminal, komut yazdığın siyah penceredir. Üç yoldan birini seç:

- **En kolayı:** Bu klasördeki `bibo.cmd` dosyasına çift tıkla. Doğrudan Bibo'nun etkileşimli kabuğu (REPL) açılır. Kapatmak için pencereyi kapat ya da Ctrl+Z yazıp Enter'a bas.
- **PowerShell ile:** Masaüstündeki `Bibo` klasörünü aç. Üstteki adres çubuğuna tıkla, `powershell` yaz ve Enter'a bas. Terminal o klasörde açılır.
- **VS Code ile:** Bibo klasörünü VS Code'da aç (VS Code bilgisayarında kurulu). Üst menüden Terminal → New Terminal de.

Doğru yerde olduğunu anlamak için terminale `dir` yazıp Enter'a bas. Listede `bibo`, `examples`, `first_program.bibo`, `bibo.cmd` gibi isimleri görüyorsan tamam.

Sonra `python --version` yaz. `Python 3.11.6` gibi bir şey yazmalı. "tanınmıyor" derse, bu rehberdeki komutlarda `python` yerine `py` yaz.

## 2. İlk programı çalıştır (30 saniye)

Terminale şunu yaz ve Enter'a bas:

```powershell
python -m bibo examples\hello.bibo
```

Şunu görmelisin:

```text
Hello, Bibo!
I'm Axdesh and I'm building this language in the open.
```

Tebrikler, ilk Bibo programını çalıştırdın. Bu komut şu anlama geliyor: "Python'u çalıştır, `bibo` paketini kullan ve `examples\hello.bibo` dosyasını çalıştır." Bundan sonra hep bu kalıbı kullanacaksın: `python -m bibo <dosya>`.

İstersen `bibo.cmd` ile de aynısını yapabilirsin: `.\bibo.cmd examples\hello.bibo`.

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
python -m bibo first_program.bibo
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

## 4. Yeni bir dosya nasıl oluşturulur?

En kolay yol: `first_program.bibo` dosyasını kopyala (Ctrl+C, Ctrl+V), kopyanın adını `deneme.bibo` yap ve içini değiştir.

VS Code ile sıfırdan: File → New File → kodu yaz → Ctrl+S → `deneme.bibo` adıyla kaydet.

Notepad ile: dosyayı kaydederken "Kayıt türü" olarak **Tüm Dosyalar** seç ve adını `deneme.bibo` yaz. Dosya `deneme.bibo.txt` olarak kaydolmasın. (Gezgin'de Görünüm → Dosya adı uzantıları seçeneğini açarsan uzantıları görürsün.)

Kural basit: dosya adı `.bibo` ile biter. Çalıştırmak için:

```powershell
python -m bibo deneme.bibo
```

## 5. İnteraktif mod (REPL): dosya oluşturmadan deneme

Dosya adı vermeden çalıştırırsan Bibo seninle sohbet eder gibi çalışır:

```powershell
python -m bibo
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
```

Küçük denemeler yapmak için en pratik yol budur. Çıkmak için Ctrl+Z yazıp Enter'a bas (ya da Ctrl+D). Yarım kalan bir şeyi iptal etmek için Ctrl+C.

## 6. Dilin tamamı: kopya kâğıdı

Bibo'nun bütün kuralları aşağıda. Hepsini REPL'e yapıştırıp deneyebilirsin. `//` sonrası yorumdur, çalışmaz.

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
print("Bi" + "bo")          // Bibo
print("merhaba"[0])         // m
print("merhaba"[-1])        // a
print(len("merhaba"))       // 7
```

### Karşılaştırma ve mantık

```bibo
print(5 > 3, 5 == 5, 5 != 5)        // true true false
print(true and false, not false)    // false true
print(true or false)                // true
```

### if / else

```bibo
yas = 20
if yas >= 18 {
    print("Yetişkin")
} else {
    print("Genç")
}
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

append(meyveler, "muz")            // sona ekle
print(len(meyveler))               // 4

for meyve in meyveler {
    print(meyve)
}

print(pop(meyveler))               // muz (çıkarır ve döndürür)
print(meyveler)                    // ["elma", "armut", "kiraz"]
```

### Fonksiyon

```bibo
fn kare(x) {
    return x * x
}

print(kare(6))              // 36
```

### Klavyeden girdi alma

```bibo
isim = input("Adın ne? ")
print("Merhaba, " + isim)
```

### Bilmen gereken 4 kural

1. Bloklar `{` ile açılır, `}` ile kapanır. Girinti sadece güzellik içindir.
2. Her komut kendi satırında durur (ya da aralarına `;` konur).
3. Karşılaştırma `==` ile yapılır; tek `=` değer vermek içindir.
4. Koşullar `true` ya da `false` olmalıdır. `if yas` değil, `if yas >= 18` yaz.

Anahtar kelimeler İngilizcedir, hata mesajları da İngilizcedir; çünkü dil dünya çapında kullanılsın diye böyle tasarlandı. Değişken adlarında Türkçe karakter kullanabilirsin: `sayi` yerine `sayı` da olur.

Daha fazlası için: `README.tr.md` → "Dil Kılavuzu" ve `examples/` klasörü.

## 7. Sık takıldığın yerler ve çözümleri

| Ne görüyorsun? | Sebebi | Çözümü |
|---|---|---|
| `'python' is not recognized` / "tanınmıyor" | Python bu isimle bulunamıyor | `python` yerine `py` yaz: `py -m bibo first_program.bibo` |
| `Error: file not found: deneme.bibo` | Dosya o klasörde değil ya da adı farklı | `dir` yazıp dosya adına bak. Notepad `.txt` eklemiş olabilir: `deneme.bibo.txt` olduysa adını `deneme.bibo` yap |
| `SyntaxError ... expected '}'` ya da `never closed` | Bir blok kapanmamış | Her `{` için bir `}` olmalı. Hata mesajındaki satır numarasına bak |
| `SyntaxError: Expected end of statement ...` | Aynı satırda iki komut var | Her komutu alt satıra yaz |
| `SyntaxError: Single '=' is for assignment...` | Karşılaştırmada `=` kullanılmış | Karşılaştırma için `==` yaz |
| `RuntimeError: Variable 'x' is not defined` | Değişken tanımlanmadan kullanılmış | Önce `x = ...` diye tanımla |
| `RuntimeError: '+' needs two numbers...` | Metin ile sayı toplanmaya çalışılmış | `str(5)` ya da `num("5")` ile türe çevir |
| `RuntimeError: List index 3 is out of range...` | Liste sınırı aşılmış | Liste 0'dan başlar; 3 elemanlı listenin indeksleri 0, 1, 2'dir |
| REPL'de `...` çıkıyor, komut çalışmıyor | Kapanmamış `(`, `[` ya da `{` var | Devamını yaz; iptal etmek için Ctrl+C |
| Notepad'de yazdığım Türkçe karakterler bozuk | Dosya yanlış kodlamayla kaydedilmiş | Notepad'de Kaydet → Kodlama: UTF-8. VS Code zaten UTF-8 kaydeder |

Hata mesajının tamamını oku: içinde dosya adı, satır (`line`) ve sütun (`column`) numarası, sorunlu satır ve tam karakteri gösteren bir `^` işareti vardır.

## 8. Klasörde ne var?

```text
Bibo/
├── first_program.bibo       ← ilk kendi programın (düzenle ve çalıştır)
├── bibo.cmd                 ← çift tıkla: Bibo kabuğu açılır
├── examples/                ← hazır örnek programlar
├── docs/
│   └── tr/                  ← Türkçe anlatımlar
│       ├── getting-started.md   ← bu rehber
│       ├── testing-guide.md     ← test etme rehberi + 6 alıştırma
│       ├── github-posting.md    ← GitHub paylaşımları için yazım rehberi
│       └── announcement.md      ← ilk duyuru taslağı (Türkçe)
├── README.tr.md             ← dilin tam dokümantasyonu (Türkçe)
├── README.md                ← İngilizce dokümantasyon
├── bibo/                    ← dilin motoru (lexer, parser, interpreter)
├── tests/                   ← otomatik testler (291 test)
├── tools/
│   └── self_check.py        ← tek komutla kontrol aracı
└── benchmarks/              ← hız karşılaştırmaları
```

## 9. Sıradaki adımlar

1. `first_program.bibo` ile oyna: değerleri değiştir, yeni `print` satırları ekle, çalıştır.
2. `examples/` içindeki örnekleri çalıştır ve değiştir:
   - `python -m bibo examples\fizzbuzz.bibo`
   - `python -m bibo examples\lists.bibo`
   - `python -m bibo examples\todo_list.bibo`
   - `python -m bibo examples\closures.bibo`
3. `docs\tr\testing-guide.md` içindeki 6 alıştırmayı çöz.
4. Dilin tamamı için `README.tr.md` → "Dil Kılavuzu".
5. Bir şeyin bozulmadığından emin olmak için: `python tools\self_check.py`.
6. GitHub'daki deponu güncellemek için (istediğinde):

```powershell
git add -A
git commit -m "Add my first program"
git push
```

`git push` giriş isterse tarayıcıda GitHub hesabınla giriş yapman yeterli.
