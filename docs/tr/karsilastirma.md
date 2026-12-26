# Bibo ve Python: hız ve kolaylık karşılaştırması

Bu sayfa Bibo ile Python arasındaki farkı hızlıca görmek için hazırlandı. İki
bölüm var: ölçülen hız ve günlük kullanım kolaylığı. Ayrıntılı kodlar için
[`comparisons/ease.md`](../../comparisons/ease.md) ve
[`comparisons/`](../../comparisons/) klasörüne, ham ölçümler için
[`benchmarks/README.md`](../../benchmarks/README.md) dosyasına bakabilirsin.

Bibo, Python'un yerini almak için yazılmadı. Python daha hızlı, çok daha geniş
bir ekosisteme sahip ve büyük programlar için daha uygun. Bibo öğrenmek, küçük
script'ler yazmak ve okunabilir web uygulamaları yapmak için sıfırdan
geliştirilen küçük bir dil. Aşağıdaki karşılaştırma iki tarafın da
eksiklerini saklamıyor.

## 1. Hız karşılaştırması

Aynı programlar Bibo ve CPython 3.11.6 ile yeni süreçlerde, Windows'ta
çalıştırıldı. Süreç başlangıcı sürelere dahil. Süreler en iyi (best) saniye
değerleri. Aşağıdaki sayılar ana daldaki güncel ölçümlerdir (v0.10.0 hız
çalışması; sonraki sürüme kadar sürüm numarası 0.9.0).

| Benchmark | Bibo v0.6.0 VM | Bibo ana dal hızlı | CPython 3.11 | Hızlı / CPython | v0.6.0'a göre |
|---|---:|---:|---:|---:|---:|
| Özyinelemeli `fib(25)` (242.785 çağrı) | 1,644 sn | **0,119 sn** | 0,072 sn | 1,7 kat yavaş | **13,8 kat hızlı** |
| `while` döngüsü, 200.000 tur | 1,092 sn | **0,102 sn** | 0,081 sn | 1,3 kat yavaş | **10,7 kat hızlı** |
| Fonksiyon içindeki `while` (yereller) | 1,391 sn | **0,104 sn** | 0,069 sn | 1,5 kat yavaş | **13,4 kat hızlı** |
| `range(200000)` üzerinde `for` | 1,244 sn | **0,095 sn** | 0,070 sn | 1,3 kat yavaş | **13,2 kat hızlı** |
| 100.000 closure çağrısı | 3,831 sn | **0,119 sn** | 0,072 sn | 1,6 kat yavaş | **32,3 kat hızlı** |
| 8.000 karakterlik metin oluşturma | 0,243 sn | **0,086 sn** | 0,055 sn | 1,6 kat yavaş | **2,8 kat hızlı** |
| Map doldurma ve okuma, 50.000 anahtar | 1,886 sn | **0,126 sn** | 0,090 sn | 1,4 kat yavaş | **14,9 kat hızlı** |
| Boş program (başlangıç) | 0,187 sn | **0,085 sn** | 0,052 sn | 1,6 kat yavaş | **2,2 kat hızlı** |

Kendin ölçmek için:

```bash
python benchmarks/run_benchmarks.py
python benchmarks/run_benchmarks.py --backend vm --repeats 5
```

Ham sonuçlar, medyanlar ve MAD değerleri `benchmarks/results/` klasöründe:
`v0.6.0.json`, `v0.10.0-baseline-python.json`, `v0.10.0-baseline-vm.json`,
`v0.10.0-python.json`, `v0.10.0-vm.json`. v0.7.0 dosyaları tarih için duruyor.
Bu çalışmanın başında CPython'a olan fark 1,9-3,6 kattı; şimdi 1,3-1,7 kat.
Sekiz benchmark'tan dördü 1,5 kat veya daha iyi (yerel döngü tam sınırda);
v1.0 hedefi tüm benchmark'larda 1,5 kat veya daha iyi olduğu için hız
çalışmaları sürüyor (`fib(25)` ve closure'lar hâlâ en büyük fark).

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
[`comparisons/bibo/hello_web.bibo`](../../comparisons/bibo/hello_web.bibo) ve
[`comparisons/python/hello_web.py`](../../comparisons/python/hello_web.py).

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
  Bibo'da sekiz standart kütüphane modülü var.
- **Hız:** Bibo yukarıdaki testlerde CPython'dan yaklaşık 1,3 ile 1,7 kat
  yavaş; CPython da en hızlı Python çalıştırıcısı değil.
- **Büyük programlar:** Sınıflar, tip ipuçları, paketleme, async ve olgun
  hata ayıklayıcılar Python'u büyük kod tabanlarında daha güçlü yapar. Bibo
  küçük programlar ve öğrenme içindir.
- **Üçüncü taraf web çerçeveleri:** Flask, FastAPI ve Django Bibo'nun
  `web` modülünden çok daha yetenekli. Bibo'nun sunucusu küçük bir yerel
  geliştirme sunucusudur, üretim sunucusu değildir.

## Ayrıntılı sayfalar

- [`COMPARISONS.md`](../../COMPARISONS.md): İngilizce özet ve tablolar.
- [`comparisons/ease.md`](../../comparisons/ease.md): tam yan yana kodlar.
- [`benchmarks/README.md`](../../benchmarks/README.md): benchmark programları
  ve yöntem.
