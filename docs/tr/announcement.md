# Sürüm duyurusu: v0.7.0 (Türkçe)

GitHub Discussions -> Announcements kategorisine yapıştırabilirsin. İngilizcesi: [docs/github/announcement.md](../github/announcement.md)

**Başlık:** Bibo v0.7.0: daha hızlı arka uç, 7,6 kat hızlı fib ve 5,8 kat hızlı döngüler

---

Merhaba, ben Axdesh. Programlama dillerinin nasıl çalıştığını öğrenmek için
Python ile sıfırdan bir dil yazıyorum. Son sürüm v0.7.0 ve bu sürüm hızla
ilgili. Yeni dil özelliği yok; v0.6.0'daki bütün programlar çalışmaya devam
ediyor.

Şimdiye kadar her Bibo programı bytecode'a derleniyor ve Python ile yazılmış
bir yığın sanal makinesinde çalışıyordu. O VM okunması kolay ve dil kurallarını
tek yerde tutuyor, ama yavaş: her komut bir Python döngüsünden geçiyor. v0.7.0
için aynı AST'yi Python kaynak koduna çeviren ikinci bir arka uç ekledim ve
CPython'un çalıştırmasına bıraktım. Artık varsayılan bu.

```text
kaynak -> token'lar -> AST -> Python kaynağı -> CPython      (varsayılan)
                           -> bytecode -> yığın VM           (--vm)
```

Bibo fonksiyonları, yerel değişkenleri, döngüleri ve closure'ları Python
fonksiyonlarına, yerellerine, döngülerine ve closure'larına dönüşüyor. Basit
tam sayı aritmetiği ve karşılaştırmalar korumalı bir satır içi hızlı yol
kullanıyor. Doğru argüman sayısıyla çağrılan Bibo fonksiyonları doğrudan
üretilen Python fonksiyonuna gidiyor. Metinle sayıyı toplamak, katı eşitlik,
map'ler, listeler ve `try` / `catch` gibi diğer her şey ortak yardımcıları
çağırıyor; böylece hata mesajları aynı kalıyor.

Eski VM anlamsal referans ve `--vm` yedeği olarak duruyor. O da hızlandı:
karşılaştırma ve atlamayı birleştiren komutlar, gömülü tam sayı işlemleri ve
yaprak fonksiyonlarda çerçeve ayırmama. İki motor artık `bibo/runtime.py`
dosyasını paylaşıyor.

Yeni arka ucun ne ürettiğine bakabilirsin:

```bash
bibo --emit-python examples/hello.bibo
bibo --vm examples/hello.bibo
```

Hızlı arka uç üretilen her Python satırı için bir kaynak haritası tutuyor.
Program hata verdiğinde VM ile aynı mesajı, satırı, sütunu, çağrı zincirini ve
modül kaynağını bildiriyor. `tests/test_v07.py` bunu her örnekte, benchmark'ta,
hata ve modül durumunda denetliyor; 120 belirli rastgele ifadeyi iki motorda
çalıştırıyor ve zor değerlendirme sırası durumlarını sınıyor. Artık 546 Python
testi var.

Windows'ta Python 3.11.6 ile benchmark'lar (en iyi süreler, süreç başlangıcı
dahil):

| Benchmark | Bibo v0.6.0 | Bibo v0.7.0 hızlı | CPython 3.11 |
|---|---|---|---|
| Özyinelemeli `fib(25)` | 1,644 sn | 0,217 sn | 0,078 sn |
| `while` döngüsü, 200.000 tur | 1,092 sn | 0,189 sn | 0,090 sn |
| 100.000 closure çağrısı | 3,831 sn | 0,340 sn | 0,081 sn |
| Map doldurma ve okuma, 50.000 anahtar | 1,886 sn | 0,305 sn | 0,104 sn |
| Boş program (başlangıç) | 0,187 sn | 0,106 sn | 0,062 sn |

`fib(25)` v0.6.0'a göre 7,6 kat, 200.000 turluk döngü 5,8 kat daha hızlı.
Bibo bu programlarda CPython'dan artık 9 ile 20 kat değil, yaklaşık 2 ile 4
kat yavaş. Başlangıç da ağır içe aktarmaları ve `dataclasses` kullanımını
başlangıç yolundan çıkararak 0,187 saniyeden 0,106 saniyeye indi.

Dene ve bana ne düşündüğünü söyle:

1. Hızlı arka uç programlarında VM ile aynı sonucu veriyor mu? Vermiyorsa
   `--vm` ile karşılaştırabilirsin; küçük bir örnek içeren bir issue çok
   yardımcı olur.
2. En çok hangi işlemleri kullanıyorsun ve sırada hangileri hızlandırılmalı?

Repo: https://github.com/axdeshwid/bibo
Sürüm: https://github.com/axdeshwid/bibo/releases/tag/v0.7.0

---

Bu yazının İngilizcesi [docs/github/announcement.md](../github/announcement.md) dosyasında.
