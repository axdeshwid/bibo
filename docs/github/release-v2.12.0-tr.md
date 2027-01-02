# Bibo 2.12.0

[English](release-v2.12.0.md) · [Ölçümler](../core-212.md) · [Örnekler](../tr/examples.md)

## Standart kütüphane

`gui.circle` ile çizdiğin topu `gui.move` ile hareket ettir. Çarpınca yönünü `game.reflect` ile değiştir. `web.resolve` işleyiciyi çalıştırmadan rotayı bulur. HEAD için GET kullanılabilir ve izin verilen yöntemler listelenir. Listeleri gruplayabilir, `media.wav_info` ile sesi yüklemeden WAV bilgilerini okuyabilirsin.

```sh
bibo run examples/libraries/court.bibo
bibo run examples/libraries/routes.bibo
```

1285 otomatik test. VS Code 0.8.1 artık `**=` işlemini renklendiriyor.

Windows x64, Python 3.11.6, 1 Ocak 2027. İki sürüm aynı bilgisayarda çalıştı. Bir ısınma turu ve başlangıç dahil beş ayrı sürecin saniye cinsinden medyanı. Sekiz başlatıcı ölçümü %0,5–10,7 uzadı. Sistem yükü ve başlatma maliyeti küçük farklara yol açabilir. Ayrı ölçülen modül komutu hızlandı. İki ısınmadan sonra her örneği 12 kez [sürümleri sırayla değiştirerek](https://github.com/axdeshwid/bibo/blob/v2.12.0/tools/benchmarks/results/v2.12.0-paired.json) çalıştırdığımızda artış %0,8–5,3 oldu.

Bibo sütunları varsayılan motoru, Bibo VM sütunları sanal makineyi gösterir. İkisi de `.bibo` dosyalarını çalıştırır. Python sütunu aynı işi yapan `.py` dosyalarının CPython ile ölçülen sürelerini gösterir.

| Program | Bibo v2.11.0 | Bibo VM v2.12.0 | Bibo v2.12.0 | Python 3.11 |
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

Bibo’nun varsayılan motorunda kütüphane çağrıları. Bir ısınma ve yedi tekrarın medyanı, milisaniye. Çıktılar doğrulandı. Yerel yönlendirme ağ süresini kapsamaz.

| İşlem | 2.11.0 (ms) | 2.12.0 (ms) |
|---|---:|---:|
| `gui.listbox` · 2.000 satır | 47,333 | 25,107 |
| `game.mat4_multiply` · 500 çarpım | 27,029 | 9,777 |
| `web.handle` · 100 istek, 20 rota | 343,168 | 10,843 |
| `text.split` · 4.000 ayırıcı | 73,759 | 0,222 |

[Ham veriler](https://github.com/axdeshwid/bibo/tree/v2.12.0/tools/benchmarks/results) · [HTTP gecikmesi ve bellek](https://axdeshwid.github.io/bibo/tr/comparisons.html#libraries)

## 2.11.0'dan geçiş

Python 3.10 ve üzeri desteklenir. Mevcut `range` ve `sqlite.query` çağrıları liste döndürmeye devam eder. Büyük sorgularda satırları tüketip bırakabiliyorsan `sqlite.each_row` kullan. Geri çağırma işlevinden `false` dönmek okumayı durdurur. Varsayılan grup 256 satırdır. İletilen son satır da sayılır.

`**=` hem değişken hem indeksli hedef kabul eder. 2.11.0 ile paylaşılan kodda basit bir değişken için `n = n ** 2` yaz. Sıralama kararlıdır. Girdi listesi korunur. Derleyiciler yerel isimleri aynı sırada toplar. İç kapsamda gölgelenen isimler artık dıştaki kullanılmayan importları gizlemez. Hata sütunlarını birebir karşılaştıran testlerde yeni konumları doğrula. Eski modül önbelleği gerektiğinde yenilenir.

## Doğrulama

`bibo run examples/stream_rows.bibo` komutunun çıktısı sırasıyla 4, 9 ve 2 olur. `bibo docs` ile çevrimdışı kılavuzu açabilirsin. Aşağıdaki örnek her iki motorda da 9 yazdırır.

```bibo
xs = [3]
xs[0] **= 2
print(xs[0])
```
