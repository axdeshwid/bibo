# Sürüm duyurusu: v0.10.0 (Türkçe)

GitHub Discussions -> Announcements kategorisine yapıştırabilirsin. İngilizcesi: [docs/github/announcement.md](../github/announcement.md)

**Başlık:** Bibo v0.10.0: site kendini üretiyor, kendi komutları ve daha hızlı bir arka uç

---

Merhaba, ben Axdesh. Programlama dillerinin nasıl çalıştığını öğrenmek için
Python ile sıfırdan bir dil yazıyorum. Son sürüm v0.10.0.

Bu sürüm benim için özel, çünkü Bibo artık kendi sitesini kendisi üretiyor.
https://axdeshwid.github.io/bibo/ sitesi önceden bir Python betiğiyle
üretiliyordu. Şimdi `website/site.bibo` bir Bibo programı: repoyu `files`
modülüyle okuyor, benchmark JSON'unu `web.json_parse` ile ayrıştırıyor, HTML
şablonlarını `web.render_file` ile dolduruyor ve bütün sayfaları `_site/`
klasörüne yazıyor. GitHub Actions her `main` gönderiminde siteyi Bibo ile
derleyip yayınlıyor. Site vitrininde bu akışı gerçek şablon ve çıktı
örnekleriyle anlatan yeni bir `bibo-website` girişi var; siteyi üreten asıl
kaynak kodu da orada görülebiliyor.

Site üreticisini proje klasöründe kendin de çalıştırabilirsin:

```bash
bibo run website/site.bibo build _site
```

### Bibo'nun kendi komutları

Bibo artık kendi komutlarına sahip; her seferinde `python -m` yazman
gerekmiyor:

```bash
bibo run examples/hello.bibo
bibo serve examples/web/notes_site.bibo 8080
bibo test v10 -v
```

Windows'ta kaynak klasördeki `bibo.cmd` başlatıcısı aynısını yapar; Windows
kurulum dosyası da `bibo` komutunu komut satırına ekler. `python -m bibo`
yedek olarak çalışmaya devam ediyor.

### Bir şeyler üretmek için küçük eklemeler

- `files` modülünde `files.make_dir`, `files.list_dir`, `files.copy` ve
  `files.remove`.
- `web` modülünde `web.json_parse`, `web.escape` ve `web.today`.
- Sürüm öncesi kontroller için `tools/release_check.py`: sürüm tutarlılığı,
  gerekli dosyalar, README sayıları, benchmark tabloları, dokümanlardaki örnek
  çıktılar ve kişisel veri taraması; istenirse tam test paketi ve installer
  derlemesi.

### Daha hızlı arka uç

Varsayılan hızlı arka uç bu dönemde çok hızlandı. Kendini çağıran ve döngülü
fonksiyonlar VM'in özyineleme sınırını ve hata izini koruyan saf tam sayı
ikizleri kazandı; listeler ve map'ler tipli hızlı yollar kullandı; başlangıç
hafifledi. Güncel sayılar (en iyi süreler, başlangıç dahil), CPython 3.11'e
karşı sekiz benchmark:

| Benchmark | Bibo hızlı | CPython 3.11 | Oran |
|---|---:|---:|---:|
| `fib(25)` | 0,119 sn | 0,072 sn | 1,7 kat yavaş |
| `while` döngüsü, 200.000 | 0,102 sn | 0,081 sn | 1,3 kat yavaş |
| Fonksiyon içindeki `while` | 0,104 sn | 0,069 sn | 1,5 kat yavaş |
| `range(200000)` üzerinde `for` | 0,095 sn | 0,070 sn | 1,3 kat yavaş |
| 100.000 closure çağrısı | 0,119 sn | 0,072 sn | 1,6 kat yavaş |
| 4.000 adımda metin oluşturma | 0,086 sn | 0,055 sn | 1,6 kat yavaş |
| Map doldurma ve okuma, 50.000 anahtar | 0,126 sn | 0,090 sn | 1,4 kat yavaş |
| Boş program (başlangıç) | 0,085 sn | 0,052 sn | 1,6 kat yavaş |

Bibo hâlâ CPython'dan yavaş ve Python'un yerini almak için değil, öğrenmek ve
küçük programlar için yazılmış bir dil. Sekiz benchmark'tan dördü artık 1,5
kat veya daha iyi; referans VM her özellik ve hata mesajı için eşdeğerlik
oracle'ı olarak kalıyor.

### Öncesinden gelenler

v0.9.0 web araç seti hâlâ burada: kalıtımlı şablonlar, statik dosyalar,
oturumlar, flash mesajları, yükleme, SQLite ve Bibo Notes örnek sitesi. Site
zaman çizelgesi ve karşılaştırma sayfası aynı repo verisinden üretiliyor;
yukarıdaki sayıları `python benchmarks/run_benchmarks.py` ile yeniden ölçmek
kolay.

### Nasıl alınır?

- Windows kurulum dosyası: `BiboSetup.exe` (Python 3.10 veya üzeri gerekir) ve
  `bibo-0.3.0.vsix` VS Code eklentisi sürüm sayfasında.
- Kaynaktan: `bibo test` bütün 609 testi çalıştırır.

Takip ettiğin için teşekkürler. Geri bildirim, hata bildirimi ve küçük
örnekler memnuniyetle karşılanır.
