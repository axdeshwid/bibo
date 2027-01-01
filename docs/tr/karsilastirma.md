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

## 1. Hız · v2.12.1

Windows x64, Python 3.11.6, 2 Ocak 2027. Üç sürümde aynı betikler ayrı süreçlerde çalıştı. İki ısınmadan sonra altı olası sıra üçer kez uygulandı. Her çıktı doğrulandı. Milisaniye cinsinden medyanlara açılış dahil.

| Program | 2.11.0 (ms) | 2.12.0 (ms) | 2.12.1 (ms) | Δ / 2.12.0 |
|---|---:|---:|---:|---:|
| fib(25) | 94,530 | 95,300 | 90,115 | -5,44% |
| loop 200000 | 83,662 | 86,374 | 73,163 | -15,30% |
| loop local 200000 | 90,112 | 93,213 | 79,008 | -15,24% |
| for range 200000 | 70,749 | 72,368 | 68,225 | -5,72% |
| closures 100000 | 88,921 | 89,374 | 81,558 | -8,75% |
| string build 4000 | 61,204 | 65,777 | 61,288 | -6,83% |
| map ops 50000 | 111,652 | 116,955 | 116,561 | -0,34% |
| startup | 57,697 | 60,492 | 56,475 | -6,64% |

2.12.0’a göre sekiz medyan da düştü. 2.11.0’a göre harita işlemleri %4,40 ve metin oluşturma %0,14 daha uzun sürdü. Küçük farklar sistem yükünden kaynaklanabilir. Aşağıdaki bağımsız seri saniye cinsinden, bir ısınma ve beş tekrar ile ölçüldü. Genel döngü %6,7, dış değişkene erişen fonksiyon %18,0, sanal makine döngüleri %15,7 ve %4,3 yavaşladı.

[12 tekrarlı sıralı VM karşılaştırmasında](https://github.com/axdeshwid/bibo/blob/v2.12.1/tools/benchmarks/results/v2.12.1-vm-paired.json) iki ısınmadan sonra açılış 112,07’den 60,94 ms’ye, döngüler 928,87’den 865,44 ms’ye ve 933,61’den 895,37 ms’ye indi.

| Program | 2.12.0 Python | 2.12.1 Python | 2.12.0 VM | 2.12.1 VM | CPython |
|---|---:|---:|---:|---:|---:|
| fib(25) | 0,100 | 0,097 | 0,471 | 0,387 | 0,077 |
| loop 200000 | 0,079 | 0,085 | 0,975 | 1,127 | 0,102 |
| loop local 200000 | 0,078 | 0,069 | 1,083 | 1,130 | 0,077 |
| for range 200000 | 0,071 | 0,068 | 0,754 | 0,643 | 0,080 |
| closures 100000 | 0,085 | 0,100 | 0,477 | 0,411 | 0,103 |
| string build 4000 | 0,063 | 0,061 | 0,151 | 0,076 | 0,064 |
| map ops 50000 | 0,115 | 0,107 | 1,063 | 0,977 | 0,116 |
| startup | 0,063 | 0,061 | 0,141 | 0,067 | 0,064 |
| startup (python -m) | 0,102 | 0,097 | 0,202 | 0,098 | 0,068 |

Python motorunda kütüphane işlemleri, bir ısınma ve yedi ölçüm. Yerel yönlendirmeye ağ süresi dahil değil. Bu seride arayüz ve matris süreleri %7,1 ve %1,8 uzadı.

| İşlem | 2.12.0 (ms) | 2.12.1 (ms) |
|---|---:|---:|
| `gui.listbox` · 2.000 satır | 32,878 | 35,215 |
| `game.mat4_multiply` · 500 çarpım | 8,953 | 9,113 |
| `web.handle` · 100 çağrı, 20 rota | 14,790 | 8,857 |
| `text.split` · 4.000 ayırıcı | 0,344 | 0,186 |

[Ham ölçümler](https://github.com/axdeshwid/bibo/tree/v2.12.1/tools/benchmarks/results) · [Test raporu](https://axdeshwid.github.io/bibo/tr/comparisons.html#launch)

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
