# Bibo 2.12.2 · CSV, dosya yolları ve standart kütüphanede 42 yeni işlev

[English](release-v2.12.2.md)

CSV ve JSON Lines dosyalarını kayıt kayıt oku, dosya yollarını birleştir ve ekrandaki şekilleri güncelle. [Standart kütüphanede](../tr/stdlib.md) artık 20 modül ve 364 açık işlev var.

İki motor da `math.idiv(9007199254740993, 1)` işlemini tam doğrulukla hesaplıyor. JSON işlevleri `NaN` ve `1e900` gibi sonlu olmayan değerleri reddediyor. Eksik PCM verisi okunurken hata veriliyor.

1324 test. Python 3.10 veya daha yenisi gerekir. Windows kurulumu imzasızdır. VS Code eklentisi 0.8.1.

```bibo
import csv, maps, json
rows = csv.parse("city,count\nİzmir,2\nAnkara,4")
counts = maps.from_items([rows[1], rows[2]])
print(json.stringify(maps.pick(counts, ["Ankara"])))
```

Çıktı `{"Ankara": "4"}`

Çalıştır `python tools/check_stdlib.py` · `python -m unittest tests.test_stdlib_2122`

## Performans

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
