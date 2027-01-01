# Bibo ve Python: hız ve kolaylık karşılaştırması

Bu sayfa Bibo ile Python arasındaki farkı hızlıca görmek için hazırlandı. İki
bölüm var: ölçülen hız ve günlük kullanım kolaylığı. Ayrıntılı kodlar için
[`comparisons/ease.md`](../comparisons/ease.md) ve
[`comparisons/`](../comparisons/) klasörüne, ham ölçümler için
[`tools/benchmarks/README.md`](../../tools/benchmarks/README.md) dosyasına bakabilirsin.

Bibo, Python'un yerini almak için yazılmadı. Python çok daha geniş bir
ekosisteme sahip, başka programlarda sıklıkla daha hızlı ve büyük programlar için daha uygun. Bibo öğrenmek, küçük
script'ler yazmak ve okunabilir web uygulamaları yapmak için sıfırdan
geliştirilen küçük bir dil. Aşağıdaki karşılaştırma iki tarafın da
eksiklerini saklamıyor.

## 1. Hız · v2.12.0

Windows x64, Python 3.11.6, 1 Ocak 2027. İki sürüm aynı bilgisayarda çalıştı. Bir ısınma turu ve başlangıç dahil beş ayrı sürecin saniye cinsinden medyanı. Sekiz başlatıcı ölçümü %0,5–10,7 uzadı. Sistem yükü ve başlatma maliyeti küçük farklara yol açabilir. Ayrı ölçülen modül komutu hızlandı. İki ısınmadan sonra her örneği 12 kez [sürümleri sırayla değiştirerek](https://github.com/axdeshwid/bibo/blob/v2.12.0/tools/benchmarks/results/v2.12.0-paired.json) çalıştırdığımızda artış %0,8–5,3 oldu.

| Program | 2.11.0 Python | 2.12.0 VM | 2.12.0 Python | CPython |
|---|---:|---:|---:|---:|
| fib(25) | 0,091 | 0,436 | 0,101 | 0,082 |
| loop 200000 | 0,081 | 1,029 | 0,088 | 0,106 |
| loop local 200000 | 0,080 | 0,973 | 0,088 | 0,080 |
| for range 200000 | 0,071 | 0,708 | 0,074 | 0,088 |
| closures 100000 | 0,089 | 0,461 | 0,089 | 0,082 |
| string build 4000 | 0,063 | 0,131 | 0,064 | 0,061 |
| map ops 50000 | 0,110 | 1,013 | 0,115 | 0,111 |
| startup | 0,062 | 0,114 | 0,067 | 0,062 |
| startup (python -m) | 0,116 | 0,138 | 0,101 | 0,060 |

Python motorunda kütüphane çağrıları. Bir ısınma ve yedi tekrarın medyanı, milisaniye. Çıktılar doğrulandı. Yerel yönlendirme ağ süresini kapsamaz.

| İşlem | 2.11.0 (ms) | 2.12.0 (ms) |
|---|---:|---:|
| `gui.listbox` · 2.000 satır | 47,333 | 25,107 |
| `game.mat4_multiply` · 500 çarpım | 27,029 | 9,777 |
| `web.handle` · 100 istek, 20 rota | 343,168 | 10,843 |
| `text.split` · 4.000 ayırıcı | 73,759 | 0,222 |

[Ham veriler](https://github.com/axdeshwid/bibo/tree/v2.12.0/tools/benchmarks/results) · [HTTP gecikmesi ve bellek](https://axdeshwid.github.io/bibo/tr/comparisons.html#libraries)

## 2. Kolaylık karşılaştırması

Aynı küçük web uygulaması (HTML sayfası, JSON selamlama, JSON yankı) Bibo ve
Python standart kütüphanesiyle:

| Konu | Bibo | Python standart kütüphanesi |
|---|---|---|
| Rota tablosu | Tek map: `"GET /api/greet": greet` | `BaseHTTPRequestHandler` sınıfı, `do_GET` / `do_POST` |
| URL parametresi | `"/users/{name}"`, sonra `req["params"]["name"]` | Yolu bölüp parçaları kendin eşleştirirsin |
| Query, form ve JSON girdisi | `web.input(req, "name", "guest")` | `parse_qs`, form ayrıştırma ve `json.loads` ayrı ayrı |
| Güvenli HTML değeri | `web.render("<h1>{{ name }}</h1>", {"name": name})` varsayılan olarak kaçırır | Her değer için `html.escape(name)` hatırlanmalı |
| JSON yanıtı | `return web.json({"ok": true})` | `json.dumps(...)`, başlıklar ve uzunluk elle |
| Yerel sunucu | `web.serve(app, 8000)` | `HTTPServer`, handler sınıfı, `serve_forever()` |
| Bağımlılık | Yok; `web` standart kütüphanede | Standart kütüphane çalışır; Flask/FastAPI `pip install` ister |
| Örnek kod boyutu | **36 satır (22 kod satırı)** | **63 satır (52 kod satırı)** |

Çalıştırılabilir dosyalar:
[`comparisons/bibo/hello_web.bibo`](../comparisons/bibo/hello_web.bibo) ve
[`comparisons/python/hello_web.py`](../comparisons/python/hello_web.py).

Bibo'nun web kodu Python çerçevelerinden bilerek farklı: handler'lar sıradan
Bibo fonksiyonları, rotalar düz bir map, sınıf ve dekoratör yok, şablonlar
değerleri varsayılan olarak HTML kaçışından geçiriyor. Bu yüzden ilk web
sayfası yeni başlayan biri için kısa ve okunabilir oluyor. v0.8.0'den sonra
yerleşik `web` araç seti küçük bir çerçeveye dönüştü: kalıtımlı, döngülü ve
filtreli şablonlar, statik dosyalar, çerezler, imzalı oturumlar, flash
mesajları, `before` / `after` ara katmanları, özel hata sayfaları, multipart
yükleme, rota grupları, joker rotalar ve istek günlüğü. v0.9.0 ayrıca bir
`sqlite` standart kütüphane modülü ve `examples/web/notes_site.bibo` içinde
tam bir örnek site ekliyor; hâlâ harici paket yok.

Diğer günlük kolaylıklar:

| İş | Bibo | Python |
|---|---|---|
| Metinle sayıyı birleştirme | `"Yaş: " + 18` | `"Yaş: " + str(18)` |
| Tam sayı bölmesi | `math.idiv(7, 2)` | `7 // 2` |
| Tanımsız isim önerisi | `Did you mean 'total'?`, satır, sütun ve `^` | İyi traceback; öneri sürüme göre değişir |
| Varsayılan güvenli şablon | `web.render` her `{{ deger }}` değerini kaçırır | `html.escape` ya da şablon motoru |

Bibo her konuda daha kolay değil. Python'un sınıfları, devasa kütüphane
ekosistemi, daha iyi araçları var ve mutlak hızda daha hızlı. Bunlara
ihtiyacın olduğunda Python kullan. Küçük, okunabilir ve tüm uygulamasını
inceleyebileceğin bir dil ile web araçları kutudan çıksın istiyorsan Bibo'ya
bakabilirsin.

## Python'un hâlâ daha iyi olduğu yerler

- **Kütüphaneler ve ekosistem:** Python'da neredeyse her iş için paket var.
  Bibo'da on standart kütüphane modülü var.
- **Hız:** v1.0 testlerinde launcher ile Bibo'nun hızlı arka ucu CPython
  süresinin 0,8-1,1 katında çalışıyor; ancak CPython başka programlarda sıklıkla
  daha hızlı ve optimize çalıştırıcılara sahip.
- **Büyük programlar:** Sınıflar, tip ipuçları, paketleme, async ve olgun
  hata ayıklayıcılar Python'u büyük kod tabanlarında daha güçlü yapar. Bibo
  küçük programlar ve öğrenme içindir.
- **Üçüncü taraf web çerçeveleri:** Flask, FastAPI ve Django Bibo'nun
  `web` modülünden çok daha yetenekli. Bibo'nun sunucusu küçük bir yerel
  geliştirme sunucusudur, üretim sunucusu değildir.

## Ayrıntılı sayfalar

- [`comparisons.md`](../comparisons.md): İngilizce özet ve tablolar.
- [`comparisons/ease.md`](../comparisons/ease.md): tam yan yana kodlar.
- [`tools/benchmarks/README.md`](../../tools/benchmarks/README.md): benchmark programları
  ve yöntem.
