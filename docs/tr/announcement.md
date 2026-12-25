# Sürüm duyurusu: v0.5.0 (Türkçe)

GitHub Discussions -> Announcements kategorisine yapıştırabilirsin. İngilizcesi: [docs/github/announcement.md](../github/announcement.md)

**Başlık:** Bibo v0.5.0: modüller, Bibo ile yazılmış standart kütüphane ve Windows kurulum dosyası

---

Merhaba, ben Axdesh. Programlama dillerinin nasıl çalıştığını öğrenmek için
Python ile sıfırdan bir dil yazıyorum. Son sürüm v0.5.0.

Bibo artık başka dosyalardaki kodu kullanabiliyor. `import math` bir modülü
yükler, `modül.üye` modülün dışarı açık isimlerini okur; `math`, `text`,
`lists` ve `random` modüllerinden oluşan standart kütüphane Bibo'nun kendisiyle
yazıldı, yani kendi programlarınla aynı derleyicide ve sanal makinede çalışıyor.
Uygulama harici bağımlılık olmadan yaklaşık 3.300 satır Python; standart
kütüphane yaklaşık 720 satır Bibo ve 390 test var.

```bibo
import math
import text as t
from lists import sort
import random

print(math.sqrt(144))
print(t.upper("bibo"))
print(sort([3, 1, 2]))

random.seed(99)
print(random.randint(1, 6))
```

Çıktı:

```text
12
BIBO
[1, 2, 3]
4
```

Windows için artık sürümün ekinde `BiboSetup.exe` var. Python 3.10 veya
üzerinin kurulu olup olmadığını kontrol eder, Bibo'yu
`%LOCALAPPDATA%\Programs\Bibo` klasörüne çıkarır, o klasörü kullanıcı PATH'ine
ekler, Başlat menüsüne kısayol koyar ve kaldırıcıyı kaydeder. Python'u kendisi
indirmez ya da paketlemez; Python yoksa python.org'u açan bir düğme gösterir.
Depoyu klonlayıp `pip install .` yazmak da aynı `bibo` komutunu kurar.

Özyinelemeli `fib(25)` bu sürümde 1,431 saniye, CPython 3.11'de 0,075 saniye
sürüyor; yani yaklaşık 19 kat yavaş. 200.000 turluk `while` döngüsü 0,758
saniye, CPython'da 0,086 saniye; yaklaşık 9 kat yavaş. Derleyici ve sanal
makine bu sürümde değişmedi, bu yüzden hız v0.4.0 ile hemen hemen aynı. Her
Bibo komutu hâlâ Python koduyla çalıştırılıyor.

İki konuda geri bildirim istiyorum:

1. Modülleri ya da standart kütüphaneyi denediysen hangi fonksiyon ya da hata
   mesajı kafa karıştırıcıydı veya eksikti?
2. Sırada ne olsun: sözlükler ve kümeler mi, daha fazla liste ve metin
   fonksiyonu mu, yoksa editör sözdizimi desteği ve web oyun alanı mı?

Repo: https://github.com/axdeshwid/bibo
Sürüm: https://github.com/axdeshwid/bibo/releases/tag/v0.5.0
