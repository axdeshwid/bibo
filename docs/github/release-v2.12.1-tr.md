# Bibo 2.12.1 · Daha hızlı açılış ve tam sayı döngüleri

[English](release-v2.12.1.md)

Varsayılan motor açılışta kapsam analizi modülünü ve gereksiz bir Python modülünü yüklemiyor. Sanal makine dosya yollarını ihtiyaç anında hazırlıyor. Uygun tam sayı döngüleri artık tembel aralık kullanıyor. Mevcut kodunu değiştirmen gerekmiyor.

1300 test. Python 3.10 veya daha yenisi gerekir. Windows kurulumu imzasızdır. VS Code eklentisi 0.8.1 olarak kaldı.

```bibo
i = 1
total = 0
while i <= 200000 {
    total += i
    i += 1
}
print(total, i)  # 20000100000 200001
```

## Ölçümler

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

Bibo sütunları varsayılan motoru, Bibo VM sütunları sanal makineyi gösterir. İkisi de `.bibo` dosyalarını çalıştırır. Python sütunu aynı işi yapan `.py` dosyalarının CPython ile ölçülen sürelerini gösterir.

| Program | Bibo v2.12.0 | Bibo v2.12.1 | Bibo VM v2.12.0 | Bibo VM v2.12.1 | Python 3.11 |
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

Bibo’nun varsayılan motorunda kütüphane işlemleri, bir ısınma ve yedi ölçüm. Yerel yönlendirmeye ağ süresi dahil değil. Bu seride arayüz ve matris süreleri %7,1 ve %1,8 uzadı.

| İşlem | 2.12.0 (ms) | 2.12.1 (ms) |
|---|---:|---:|
| `gui.listbox` · 2.000 satır | 32,878 | 35,215 |
| `game.mat4_multiply` · 500 çarpım | 8,953 | 9,113 |
| `web.handle` · 100 çağrı, 20 rota | 14,790 | 8,857 |
| `text.split` · 4.000 ayırıcı | 0,344 | 0,186 |

[Ham ölçümler](https://github.com/axdeshwid/bibo/tree/v2.12.1/tools/benchmarks/results) · [Test raporu](https://axdeshwid.github.io/bibo/tr/comparisons.html#launch)
