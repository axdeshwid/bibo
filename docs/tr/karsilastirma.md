# Bibo ve Python: hız ve kolaylık karşılaştırması

Bu sayfa Bibo ile Python arasındaki farkı hızlıca görmek için hazırlandı. İki
bölüm var: ölçülen hız ve günlük kullanım kolaylığı. Ayrıntılı kodlar için
[`comparisons/ease.md`](../comparisons/ease.md) ve
[`comparisons/`](../comparisons/) klasörüne, ham ölçümler için
[`tools/benchmarks/README.md`](../../tools/benchmarks/README.md) dosyasına bakabilirsin.

Bibo kendi söz dizimi, derleyicisi, sanal makinesi ve standart kütüphanesi olan bir programlama dilidir. Örnekler her dil için ayrı kaynak dosyaları kullanır. Ölçümler bu programlar ve belirtilen çalışma ortamı için geçerlidir.

## 1. Hız · v2.12.2

Windows x64, Python 3.11.6, 2 Ocak 2027. Üç sürümde aynı betikler ayrı süreçlerde çalıştı. İki ısınmadan sonra altı olası sıra üçer kez uygulandı. Her çıktı doğrulandı. Milisaniye cinsinden medyanlara açılış dahil.

| Program | Bibo v2.12.0 (ms) | Bibo v2.12.1 (ms) | Bibo v2.12.2 (ms) | Δ / 2.12.1 |
|---|---:|---:|---:|---:|
| fib(25) | 92,593 | 90,006 | 88,905 | -1,22% |
| loop 200000 | 81,785 | 69,946 | 70,247 | 0,43% |
| loop local 200000 | 83,282 | 71,617 | 71,341 | -0,39% |
| for range 200000 | 74,189 | 70,601 | 70,322 | -0,40% |
| closures 100000 | 87,221 | 84,486 | 84,884 | 0,47% |
| string build 4000 | 65,545 | 60,257 | 60,984 | 1,21% |
| map ops 50000 | 112,501 | 108,353 | 106,758 | -1,47% |
| startup | 63,387 | 60,105 | 60,222 | 0,20% |

2.12.1’e göre sözlük işlemleri %1,47 daha kısa, metin oluşturma %1,21 daha uzun sürdü. Açılıştaki fark +%0,20. Küçük farklar sistem yükünden kaynaklanabilir. Ayrı bir sanal makine denemesinde iki ısınmadan sonra sürümleri sırayla 12 kez ölçtük. Açılış 62,58 ms’den 62,56 ms’ye indi. Genel döngü 873,49 ms’den 874,08 ms’ye, yerel döngü 913,11 ms’den 927,62 ms’ye çıktı.

Bağımsız ölçüm serisi saniye cinsindendir. Bir ısınma ve beş tekrar yapıldı.

| Program | Bibo v2.12.1 | Bibo v2.12.2 | Bibo VM v2.12.1 | Bibo VM v2.12.2 | Python 3.11 |
|---|---:|---:|---:|---:|---:|
| fib(25) | 0,091 | 0,088 | 0,372 | 0,375 | 0,080 |
| loop 200000 | 0,070 | 0,068 | 0,882 | 0,874 | 0,092 |
| loop local 200000 | 0,072 | 0,071 | 0,931 | 0,902 | 0,077 |
| for range 200000 | 0,070 | 0,073 | 0,641 | 0,674 | 0,077 |
| closures 100000 | 0,083 | 0,082 | 0,401 | 0,401 | 0,080 |
| string build 4000 | 0,059 | 0,060 | 0,088 | 0,085 | 0,061 |
| map ops 50000 | 0,109 | 0,107 | 0,951 | 0,985 | 0,106 |
| startup | 0,059 | 0,057 | 0,062 | 0,063 | 0,064 |
| startup (python -m) | 0,104 | 0,104 | 0,102 | 0,097 | 0,060 |

Varsayılan motorda bir ısınma ve yedi ölçüm. Yerel yönlendirmeye ağ süresi dahil değil. Bu bilgisayarda text.words süresi 15,102 ms’den 0,599 ms’ye indi. İki işlem 2.12.1’e göre daha uzun sürdü. text.split süresi %29,6 ve game.mat4_multiply süresi %8,3 arttı. Bu sonuçlar aşağıdaki iş yükleri için geçerli.

| İşlem | Bibo v2.12.1 (ms) | Bibo v2.12.2 (ms) |
|---|---:|---:|
| `gui.listbox` · 2.000 satır | 25,194 | 25,149 |
| `game.mat4_multiply` · 500 çarpım | 7,507 | 8,133 |
| `web.handle` · 100 çağrı, 20 rota | 9,714 | 9,036 |
| `text.split` · 4.000 ayırıcı | 0,205 | 0,266 |
| `text.trim` · 23.889 karakter ve 5 boşluk | 94,302 | 0,035 |
| `text.words` · 3.000 sözcük | 15,102 | 0,599 |
| `lists.reverse` · 10.000 öğe | 5,505 | 0,059 |
| `maps.merge` · 2 × 3.000 anahtar | 2,363 | 0,240 |

[Ham ölçümler](https://github.com/axdeshwid/bibo/tree/v2.12.2/tools/benchmarks/results) · [Test raporu](https://axdeshwid.github.io/bibo/tr/comparisons.html#libraries)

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

## Dil seçimi

Bibo ile birlikte web araçları, şablonlar ve SQLite gelir. [Web rehberi](web.md) yerel geliştirmeyi, işçi süreçlerini ve WSGI kullanımını anlatır. Python daha geniş bir web çatısı, eşzamansız programlama kütüphanesi ve tip denetleyicisi seçeneği sunar. Karar verirken projenin ihtiyaç duyduğu araçları ve iş yüklerini karşılaştır.

## Ayrıntılı sayfalar

- [`comparisons.md`](../comparisons.md): İngilizce özet ve tablolar.
- [`comparisons/ease.md`](../comparisons/ease.md): tam yan yana kodlar.
- [`tools/benchmarks/README.md`](../../tools/benchmarks/README.md): benchmark programları
  ve yöntem.
