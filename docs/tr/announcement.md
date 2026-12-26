# Sürüm duyurusu: v1.0.0 (Türkçe)

GitHub Discussions -> Announcements kategorisine yapıştırabilirsin. İngilizcesi: [docs/github/announcement.md](../github/announcement.md)

**Başlık:** Bibo v1.0.0 çıktı: ilk kararlı sürüm, daha hızlı launcher ve eksiksiz dokümanlar

---

Merhaba, ben Axdesh. Programlama dillerinin nasıl çalıştığını öğrenmek için
Python ile sıfırdan bir dil yazıyorum. Bugün Bibo **v1.0.0** ile ilk kararlı
sürümüne ulaştı.

Bibo küçük, okunabilir ve bağımlılıksız bir dil. Parser, bytecode derleyici,
referans VM, hızlı Python arka ucu, standart kütüphane, web araç seti,
şablonlar ve proje sitesi bile repoda; her özellik iki motorda test ediliyor.

1.0'da neler var:

- **Daha hızlı launcher:** `bibo/launcher.py` CLI'yi `python -S` ile çalıştırır;
  Python'un `runpy` ve `site` başlangıç yükü yoktur. `bibo.cmd` bunu kullanır
  ve kurulum dosyası PATH'e bu başlatıcıyı ekler.
- **v1.0 hız sonuçları:** launcher ile hızlı arka uç benchmark programlarını
  CPython 3.11'in 0,8-1,1 katında çalıştırıyor (başlangıç dahil) ve 0,055 sn'de
  açılıyor (CPython 0,057 sn). `python -m bibo` yedeği duruyor; `runpy`
  yüzünden başlangıcı 0,094 sn (1,6 kat) ve dokümanlar iki satırı da açıkça
  gösteriyor.
- **Eksiksiz dil:** map'ler, adımlı dilimleme, kümeler, bit düzeyi işlemler,
  `try` / `catch` / `finally`, closure'lar, varsayılan parametreler, liste
  ayırma, f-string'ler, tembel `range` döngüleri ve modüller.
- **Bibo ile yazılmış on standart kütüphane modülü:** `math`, `text`, `lists`,
  `random`, `maps`, `files`, `json`, `time`, `web` ve `sqlite`.
- **Küçük web araç seti:** rota map'leri, kalıtımlı ve kaçışlı güvenli
  şablonlar, filtreler ve `{% for %}...{% else %}`, statik dosyalar, imzalı
  oturumlar, flash mesajları, ara katmanlar, özel hata sayfaları, yüklemeler,
  413 yanıtlı gövde sınırları, CSRF yardımcıları, şifre hash'leme/denetleme,
  SQLite ve Bibo Notes örnek uygulaması.
- **Araçlar:** VS Code eklentisi 0.5.0, Windows kurulum dosyası
  `BiboSetup.exe`, Bibo'nun kendisiyle üretilen
  https://axdeshwid.github.io/bibo/ sitesi, 646 test ve sürümleri, dokümanları,
  benchmark'ları ve dosyaları doğrulayan sürüm kontrolü.

Dilden küçük bir tat:

```bibo
import json

fn guvenli_bol(a, b) {
    try {
        return a / b
    } catch err {
        return "hata: " + err
    } finally {
        print("denetlendi")
    }
}

etiketler = {"bibo", "web", "bibo", 1 << 3}
print(etiketler | {"ogrenme"})
print(guvenli_bol(10, 2))
print(json.stringify({"dilimler": "abcdef"[::2]}))
```

### Nasıl alınır?

- Windows kurulum dosyası: `BiboSetup.exe` (Python 3.10 veya üzeri gerekir) ve
  `bibo-0.5.0.vsix` VS Code eklentisi sürüm sayfasında.
- Kaynaktan: `python -S bibo/launcher.py run examples/hello.bibo` ya da yedek
  olarak `python -m bibo`.
- Her şeyi çalıştır: `bibo test` bütün 646 testi çalıştırır; site
  `bibo run docs/website/site.bibo build _site` ile yeniden üretilir.

Takip eden, dili deneyen, kodu okuyan ya da hatayı gösteren herkese teşekkürler.
1.0'a girmeyen fikirler v1 sonrası park alanında duruyor; kararlı çekirdek
kullanıma ve öğrenmeye hazır.
