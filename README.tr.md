# Bibo

[![CI](https://github.com/axdeshwid/bibo/actions/workflows/ci.yml/badge.svg)](https://github.com/axdeshwid/bibo/actions/workflows/ci.yml)

[English](README.md) | **Türkçe**

> **Bibo'yu ilk kez kullanacaksan:** sıfırdan adım adım anlatan [docs/tr/getting-started.md](docs/tr/getting-started.md) rehberinden başla (Türkçe). İçinde hazır bir `first_program.bibo` dosyası ve çift tıklamalık `bibo.cmd` başlatıcısı da var.

**Website: [axdeshwid.github.io/bibo](https://axdeshwid.github.io/bibo/)** her web sürümünü canlı tarayıcı önizlemesi ve kaynak koduyla, tüm sürüm zaman çizelgesini, hız ve kolaylık karşılaştırmalarını ve kısa bir dil turunu gösterir. Sitede sürüm yazıları için bir **[Bibo Blog](https://axdeshwid.github.io/bibo/blog/)** var ve site Bibo'nun kendi teal ve mint tasarımını, Açık/Koyu/Sistem tema düğmesini kullanıyor. Siteyi Bibo'nun kendisi üretiyor: [`docs/website/site.bibo`](docs/website/site.bibo) ve [`docs/website/templates/`](docs/website/templates/) içindeki şablonlar `main` dalına her gönderimde siteyi yeniden oluşturuyor. Site iki dilli: kökte İngilizce, `tr/` altında Türkçe ve her sayfada dil değiştirme bağlantısı var.

Bibo, Python ile sıfırdan yazdığım küçük bir programlama dili. Bir dilin nasıl çalıştığını öğrenmek için başladım ve her sürümde biraz daha büyütüyorum.

Uygulama, harici bağımlılık olmadan Python 3.10+ ile yazılmış yaklaşık 10.800 satır: lexer, parser, bytecode derleyici, referans yığın sanal makinesi, hızlı Python arka ucu, `web` ve `sqlite` standart kütüphane motorları, şablon motoru, REPL ve modül yükleyici. Standart kütüphane `bibo/lib/` içinde Bibo ile yazılmış on modülden (`math`, `text`, `lists`, `random`, `maps`, `files`, `json`, `time`, `web`, `sqlite`) ve yaklaşık 1.900 satırdan oluşuyor; test sayısı 648. `tools/vscode/` klasöründeki VS Code eklentisinin de Node.js ile çalışan 12 kontrolü var.

**Güncel sürüm: v1.1.0** en son sürüm. Dil, derleyici, sanal makine, standart kütüphane ve benchmark sayıları v1.0.0'daki kararlı çalışma zamanıyla aynı (hızlı `bibo/launcher.py`, hesaplama benchmark'larında CPython'un 0,8-1,1 katı ve launcher başlangıcı 0,055 sn; `python -m bibo` başlangıç satırı 1,6 kat referans olarak kalır). Bu sürüm Bibo Blog'u, Açık/Koyu/Sistem tema düğmeli yeni teal ve mint site tasarımını, gerçek Bibo logolu Python tarzı kurulum sihirbazını ve Windows Yüklü uygulamalar listesinde **Bibo Language 1.1.0** kaydını, Bibo `[B]` dosya ikonlu VS Code eklentisi 0.6.0'yı, daha temiz repo düzenini, issue şablonlarını ve güvenlik politikasını ekliyor. Sürümlerde ne değiştiğini [CHANGELOG.md](CHANGELOG.md) dosyasında bulabilirsin.

Repodaki v0.10.0 ve v0.12.0 gibi sürüm etiketleri tarihseldir: bir web özelliğinin hangi sürümde geldiğini, `docs/github/` içindeki eski sürüm notlarını ve karşılaştırma için saklanan benchmark dosyalarını gösterir. Güncel sürüm değildir; v1.1.0 bu özelliklerin hepsini içerir ve güncel benchmark sonuçları `tools/benchmarks/results/v1.0.0-python.json` ile `v1.0.0-vm.json` dosyalarındadır. VS Code eklentisinin sürümü ayrıdır (0.6.0); dil ve kurulum dosyası `1.1.0` bildirir.

## Bibo ve Python: hızlı karşılaştırma

Bibo ile Python'u hızlıca karşılaştırmak için buradan başla:

- **[docs/tr/karsilastirma.md](docs/tr/karsilastirma.md)**: hız ve kolaylık tabloları, Bibo'nun neyi kolaylaştırdığı ve Python'un nerede daha iyi olduğu.
- **[COMPARISONS.md](docs/comparisons.md)**: İngilizce karşılaştırma merkezi.
- **[Benchmark'lar](tools/benchmarks/README.md)**: benchmark programları, yöntem ve `tools/benchmarks/results/` ham sonuçları.
- **[Kolaylık karşılaştırması](docs/comparisons/ease.md)**: aynı küçük web uygulamasının Bibo ve Python ile yan yana kodu, satır sayıları ve gerçek hata çıktıları.

| Hızlı karşılaştırma | Bibo ana dal | Python 3.11 | Kaynak |
|---|---:|---:|---|
| Özyinelemeli `fib(25)` | 0,086 sn | 0,077 sn | [benchmarks](tools/benchmarks/README.md) |
| `while` döngüsü, 200.000 tur | 0,074 sn | 0,088 sn | [benchmarks](tools/benchmarks/README.md) |
| Launcher başlangıcı | 0,055 sn | 0,057 sn | [benchmarks](tools/benchmarks/README.md) |
| Küçük web uygulaması kod boyutu | 36 satır (22 kod) | 63 satır (52 kod) | [docs/comparisons/bibo/hello_web.bibo](docs/comparisons/bibo/hello_web.bibo) ve [docs/comparisons/python/hello_web.py](docs/comparisons/python/hello_web.py) |
| O web uygulaması için bağımlılık | yok, `web` yerleşik | karşılaştırılan dosyada yalnızca standart kütüphane; Flask/FastAPI `pip` ister | [docs/comparisons/ease.md](docs/comparisons/ease.md) |

Bibo Python'un ekosistemine sahip değil, ancak launcher ile hızlı arka ucu benchmark programlarını CPython süresinin 0,8-1,1 katında çalıştırıyor. Bibo öğrenmek, küçük script'ler yazmak ve tüm uygulamasını inceleyebileceğin web uygulamaları yapmak için sıfırdan geliştirilmiş küçük, okunabilir bir dil. Web rota tarzı Bibo'ya özgü: rotalar bir map, handler'lar fonksiyon, şablonlar değerleri varsayılan olarak HTML kaçışından geçiriyor. [`examples/web/notes_site.bibo`](examples/web/notes_site.bibo) şablon, statik dosya, SQLite, oturum ve JSON API'nin birlikte çalıştığı tam bir not defteri sitesi.

## Bu proje hakkında

Bibo'yu dillerin nasıl yapıldığını öğrenmek için geliştiriyorum; bu yüzden kodu baştan sona okunabilecek kadar küçük tutuyorum. Bazı tercihler bu hedeften geliyor:

- Uygulama on sekiz küçük Python dosyasından oluşuyor; sade kod var, parser üreteci yok.
- Standart kütüphane Bibo'nun kendisiyle (`bibo/lib/`) yazıldı; programlarınla aynı motorlarda çalışır, aynı zamanda okuma malzemesi olur. Yalnızca `web` ve `sqlite` modüllerinin düşük seviyeli yardımcıları Python standart kütüphanesini kullanır.
- Bloklar yalnızca `{ }` ile yazılır, girinti önemli değildir. Bir satır işlemden sonra, `( )` / `[ ]` içinde ya da bir map yazımının `{ }` parantezleri içinde alt satıra devam edebilir.
- Bibo küçük konularda Python'dan daha rahattır: her değer koşul olabilir (`0`, `""`, `[]`, `{}` ve `null` yanlış sayılır), `+` metinle sayıyı birleştirir, `*` metni ve listeyi tekrarlar.
- Hatalar dosyayı, satırı, sütunu, ilgili kaynak satırını ve tam karakteri gösterir. Hata içe aktarılan bir modülün içindeyse gösterilen dosya o modülün dosyasıdır.
- Her sürümde testler, örnekler ve bir benchmark var; dokümanlardaki sayılar gerçekten ölçülen sayılar.

Varsayılan hızlı arka uç ve v1.0 launcher'ı ile Bibo, aşağıdaki benchmark'ları CPython süresinin 0,8-1,1 katında çalıştırıyor (süreç başlangıcı dahil); v0.6.0'da bu fark yaklaşık 3-40 kattı. `python -m bibo` yedeği Python'un `runpy` başlangıç yükünü ekler ve ayrıca raporlanır. Yine de yeni bir programlama yaklaşımı getirmiyor. Bugün en yüksek hız ya da geniş bir ekosistem gerekiyorsa Python, JavaScript veya Rust daha iyi birer araç. Bibo öğrenmek, küçük script'ler yazmak ve bir derleyicinin, sanal makinenin, ikinci bir çalıştırma arka ucunun ve küçük bir web çerçevesinin nasıl çalıştığını merak edenler için.

## v1.1.0'da neler yeni?

- **Bibo Blog:** sitede ayrı bir blog bölümü var: [axdeshwid.github.io/bibo/blog](https://axdeshwid.github.io/bibo/blog/) kart tabanlı son gönderiler listesiyle. Bibo 1.0.0 sürüm yazısı [blog/2026/12/26/Bibo-1.0.0](https://axdeshwid.github.io/bibo/blog/2026/12/26/Bibo-1.0.0/) adresinde ve Open Graph ile Twitter kartlarında Bibo 1.0.0 sosyal görselini kullanıyor
- **Yeni site tasarımı:** ana sayfalar ve blog, Bibo'nun teal ve mint paletini, kendi sunucumuzdaki Space Grotesk ve Manrope fontlarını, yuvarlak kartları, kompakt yapışkan başlığı, hap navigasyonu ve site genelinde ortak Açık/Koyu/Sistem tema düğmesini kullanıyor
- **Python tarzı kurulum sihirbazı:** `BiboSetup.exe` Install Now ve Customize installation sayfaları, Optional Features, Advanced Options, ilerleme günlüğü ve Setup was successful bitiş sayfası sunuyor; başlıkta gerçek Bibo `[B]` logosu var, kurulum ve kaldırıcı `tools/installer/bibo.ico` ikonunu kullanıyor
- **Windows Yüklü uygulamalar:** kurulum, **Bibo Language 1.1.0** kaydını Bibo Language yayıncısıyla; kurulum tarihi, bağlantılar, sürüm alanları ve Bibo ikonuyla yazıyor; Windows Ayarlar -> Yüklü uygulamalar aramasında `bibo` diye aratınca çıkıyor
- **VS Code eklentisi 0.6.0:** `.bibo` dosyaları için Gezgin'de Bibo `[B]` dosya ikonunu ekliyor; sözdizimi renklendirme, oynat düğmesi, REPL komutu ve Code Runner desteği de var (12 Node.js kontrolü); `bibo-0.6.0.vsix` dosyasını indir
- **Repo ve proje dosyaları:** kökte artık yalnızca `bibo/`, `docs/`, `examples/`, `tests/`, `tools/` ve temel dosyalar var; site `docs/website/`, launcher `bibo/launcher.py`, eklenti `tools/vscode/` ve kurulum kaynağı `tools/installer/` altında
- **Issue ve güvenlik:** `.github/ISSUE_TEMPLATE/` altında Bug report ve Feature request formları var; [`SECURITY.md`](SECURITY.md) güvenlik sorunlarının GitHub Security Advisories üzerinden özel olarak nasıl bildirileceğini anlatıyor
- **Testler:** 648 test var; iki dilli site, blog, sosyal kart, yönlendirmeler, tema düğmesi ve yeni tasarım kontrolleri dahil

## v1.0.0'da neler var?

- **Hızlı launcher (`bibo/launcher.py`):** `bibo.cmd` ve benchmark aracı CLI'yi `python -S bibo/launcher.py` ile çalıştırır; Python'un `runpy` ve `site` başlangıç yükü atlanır. `python -m bibo` yedek olarak duruyor
- **v1.0 hız sonuçları:** launcher ile her hesaplama benchmark'ı CPython 3.11'in 0,8-1,1 katında (`fib(25)` 0,086 sn / 0,077 sn, döngüler 0,074-0,075 sn, closure'lar 0,081 sn, metin oluşturma 0,058 sn, map işlemleri 0,103 sn) ve launcher başlangıcı 0,055 sn / 0,057 sn; v1.0 hedeflerinin hepsi tuttu. `python -m bibo` başlangıç satırı (0,094 sn, 1,6 kat) referans olarak dokümanlarda kalıyor
- **Son hız çalışması:** saf tam sayı ikizleri aynı deyimdeki self-çağrılarda tek derinlik kontrolünü paylaşır; bilinen bir fabrikanın döndürdüğü yaprak fonksiyona üst düzey çağrılar genel çağrı kontrollerini atlar; hata satırı, sütunu, izi ve özyineleme sınırı VM ile aynı kalır
- **Testler:** iki motorda 648 test; `tests/test_v10.py` yaprak fabrika çağrıları, paylaşılan derinlik kontrolü hataları ve hızlı launcher için testler ekler
- **İstek gövdesi sınırları:** `web.max_body_size(app, bayt)` istek gövdelerini ve yüklemeleri sınırlar; sınırı aşan isteklere `413 Payload too large` döner (varsayılan 2 MB; `0` ya da `null` sınırı kapatır). Yerel sunucu gövdeyi okumadan önce `Content-Length` başlığına bakar, `web.handle` aynı kuralı uygular; `web.on_error(app, 413, fn)` sayfayı özelleştirir
- **CSRF koruması:** `web.csrf_token(req)`, `web.csrf_field(req)` ve `web.check_csrf(req)` oturumlu formları korur; token formdaki `_csrf` alanından, JSON gövdesindeki `_csrf` alanından ya da `X-CSRF-Token` başlığından gelebilir. Bibo Notes artık formlarına gizli alanı ekliyor, her form POST'unu denetliyor ve eksik ya da yanlış token için 403 sayfası gösteriyor
- **Şifre yardımcıları:** `web.password_hash(password, iterations = 200000)` ve `web.verify_password(password, stored)` şifreleri rastgele tuzla PBKDF2-HMAC-SHA256 ile hash'ler ve denetler; kendi tablon için küçük yardımcılardır, kullanıcı hesabı sistemi değildir
- **Şablon `for-else`:** `{% for item in items %}...{% else %}...{% endfor %}` `else` dalını yalnızca döngü boşsa işler; listeler, metinler, map anahtarları, kümeler ve çift döngüleri için geçerlidir
- **Dosya yardımcıları:** `files.is_file(path)` ve `files.is_dir(path)` dosya ile klasörü ayırır
- **VS Code eklentisi 0.5.0:** yeni web ve dosya yardımcı adlarını v0.11.0 sözdizimiyle birlikte renklendirir
- **Testler:** `tests/test_v12.py` iki motorda 14 test ekler (gövde sınırları, canlı sunucuda 413, form/JSON/başlıkta CSRF, for-else, şifreler, dosya yardımcıları, 100 rastgele dil paketi ifadesi ve 40 rastgele finally akışı); o sürümde toplam 643 test vardı ve yeni grup `bibo test v12 -v` ile çalışır
- **Vitrin:** siteye kendi önizlemesi ve notes, `web.bibo`, `files.bibo` kaynaklarıyla v0.12.0 `web-hardening` girişi eklendi
- **Kümeler:** `{1, 2, 3}` ile yazılan sıralı kümeler (boş `{}` map olarak kalır; boş küme için `set()`), `|` birleşim, `&` kesişim, `-` fark, `^` simetrik fark, `add` / `remove` / `discard`, `len`, `in`, `for`, eşitlik, `{1, 2}` ya da `set()` olarak yazdırma, şablon desteği ve liste/map gibi değerler için anlaşılır hatalar
- **Bit düzeyi işlemler:** tam sayılarda `&`, `|`, `^`, `~`, `<<`, `>>` ve birleşik biçimleri; Python benzeri öncelik, ikiye tümleyen negatif sayılar, mantıksal değer, ondalık sayı ve negatif kaydırma için hatalar
- **Dilim adımları:** liste ve metinlerde `items[bas:son:adim]`; eksik parçalar, negatif adımlar ve sıfır adım için anlaşılır hata
- **`finally`:** `try { ... } catch err { ... } finally { ... }` ve `try { ... } finally { ... }`; finally bloğu normal akışta, hatalarda, `return`, `break`, `continue` ve `exit()` sırasında çalışır ve finally içindeki hata öncekini ezer. İki motor aynı hata satırını ve çağrı izini üretir
- **`json` modülü:** `json.parse(text)`, `json.stringify(value)` ve `json.stringify(value, true)` / `json.pretty(value)`; küme ve fonksiyonlar anlaşılır hata verir. Site artık benchmark JSON'unu `json.parse` ile okuyor
- **`time` modülü:** `time.timestamp()`, `time.today()`, `time.now()` (tarih ve saat parçalarından oluşan map), kod ölçmek için `time.clock()` ve `time.sleep(saniye)`
- **VS Code eklentisi 0.4.0 ile gelenler:** `finally`, bit düzeyi işlemler ve küme fonksiyonları için renklendirme
- **Dil paketi testleri:** `tests/test_v11.py` dil paketi için iki motorda çalışan 20 test ekler; grubu tek başına `bibo test v11 -v` çalıştırır
- **Bibo'nun kendisiyle üretilen proje sitesi:** [axdeshwid.github.io/bibo](https://axdeshwid.github.io/bibo/) artık bir Python site betiğiyle değil, [`docs/website/site.bibo`](docs/website/site.bibo) ve [`docs/website/templates/`](docs/website/templates/) içindeki şablonlarla üretiliyor. Aynı Bibo programı repoyu okuyor, JSON ayrıştırıyor, HTML şablonlarını dolduruyor ve `_site/` klasörüne yazıyor; `.github/workflows/pages.yml` siteyi yayınlıyor. Vitrinde bu sitenin nasıl üretildiğini gerçek kaynaklarla anlatan v0.10.0 girişi `bibo-website` de var
- **Bibo komutları:** `bibo run dosya.bibo`, `bibo serve examples/web/notes_site.bibo 8080` ve `bibo test v10 -v` artık `python -m ...` yazmadan çalışıyor. Windows'ta kaynak klasördeki başlatıcı kurulum gerekmeden `bibo.cmd run ...`, `bibo.cmd serve ...` ve `bibo.cmd test ...` komutlarını çalıştırır; `python -m bibo` yedek olarak duruyor
- **Site için eklenen yardımcılar:** `files.make_dir`, `files.list_dir`, `files.copy`, `files.remove`, `web.json_parse`, `web.escape` ve `web.today` artık standart kütüphanede
- **Daha hızlı arka uç:** tipli yereller, kendini çağıran ve döngülü fonksiyonlar için saf tam sayı ikizleri, paylaşılan derinlik kontrolleri, doğrudan yaprak fabrika çağrıları, tipi bilinen liste ve map'ler için satır içi okuma/yazma yolları, doğrudan Python çağrıları ve hızlı launcher sekiz hesaplama benchmark'ını CPython'un 0,8-1,1 katına, launcher başlangıcını 0,055 sn'ye getiriyor; v1.0 hız hedeflerinin hepsi tuttu. Referans VM oracle olarak kalıyor ve test paketi iki motoru karşılaştırıyor
- **Eksiksiz şablon motoru:** otomatik HTML kaçışlı `{{ value }}`, filtreler (`raw`, `upper`, `lower`, `trim`, `title`, `length`, `join`, `replace`, `default`), `{% if %}` / `{% elif %}` / `{% else %}`, `loop.index`, `first`, `last`, `length` içeren `{% for %}`, `{% include %}` ve `{% extends %}` / `{% block %}` kalıtımı. `web.set_templates(folder)` ve `web.render_file(name, values)` şablon dosyalarını yükler
- **Statik dosyalar:** `web.static(app, "/static", "public")` CSS, JavaScript, resim ve diğer dosyaları doğru içerik türüyle, güvenli yol kontrolüyle ve 404 desteğiyle sunar
- **Çerezler, oturumlar ve flash mesajları:** istekte `cookies` map'i, `web.cookie` / `web.delete_cookie`, `web.sessions(app, folder, secret)` ile imzalı sunucu taraflı oturumlar, `req["session"]`, `web.flash` / `web.flashes` ile tek seferlik mesajlar
- **Ara katmanlar ve özel hatalar:** `web.before(app, fn)` isteği erken durdurabilir, `web.after(app, fn)` her yanıtı değiştirebilir, `web.on_error(app, status, fn)` özel 404/500 sayfası yapar, `web.log_requests(app, true)` istekleri yazar
- **Daha iyi rotalar:** `{name}` parametreleri, `{path...}` joker parçaları, `web.mount(app, "/api", routes)` rota grupları ve yanlış metotta otomatik 405
- **Dosya yükleme:** `multipart/form-data` `req["files"]` içine ayrıştırılır; `web.upload`, `web.upload_text` ve `web.save_upload` dosyaları kaydeder veya okur
- **SQLite standart kütüphane modülü:** `sqlite.open`, `sqlite.execute`, `sqlite.query`, `sqlite.last_id`, `sqlite.close`; güvenli `?` parametreleri ve Bibo dostu hatalar
- **Bibo Notes örnek sitesi:** [`examples/web/notes_site.bibo`](examples/web/notes_site.bibo); şablonlar, statik CSS/JS, SQLite, oturumlar, flash mesajları, arama, düzenleme/silme, JSON API ve özel 404 sayfası. `bibo serve examples/web/notes_site.bibo 8080` ile çalıştır
- **Hâlâ sade ve bağımlılıksız:** rotalar Bibo map'i, handler'lar sıradan fonksiyon. `web.app({...})`, `web.input`, `web.html`, `web.text`, `web.json`, `web.redirect`, `web.handle`, `web.serve`, `web.get`, `web.post`, `web.fetch` aynen çalışmaya devam ediyor
- **İki motor:** tüm yeni web özellikleri ve SQLite modülü hem hızlı Python arka ucunda hem referans VM'de `tests/test_v08.py` ve `tests/test_v09.py` ile test ediliyor. Test sayısı artık 648; statik proje sitesi için `tests/test_website.py`, yardımcılar, komutlar ve hızlı arka uç iyileştirmeleri için `tests/test_v10.py`, dil paketi için `tests/test_v11.py`, web sıkılaştırma yardımcıları için `tests/test_v12.py` de var
- **Rehberler:** Türkçe [`docs/tr/web.md`](docs/tr/web.md) ve İngilizce [`docs/web.md`](docs/web.md) her özelliği örneklerle anlatır
- **Karşılaştırma merkezi:** [`docs/tr/karsilastirma.md`](docs/tr/karsilastirma.md), [`docs/comparisons.md`](docs/comparisons.md), [`docs/comparisons/ease.md`](docs/comparisons/ease.md) ve çalıştırılabilir karşılaştırma uygulamaları README'nin üstünde kalıyor
- **Bibo ile üretilen proje sitesi:** [axdeshwid.github.io/bibo](https://axdeshwid.github.io/bibo/) sitesini Bibo'nun kendisi üretiyor: `docs/website/site.bibo` changelog'u, benchmark'ları, karşılaştırmaları ve örnekleri okuyup `docs/website/templates/` içindeki şablonları dolduruyor; `.github/workflows/pages.yml` siteyi yayınlıyor. İngilizce sayfalar kökte, eksiksiz Türkçe sürüm `tr/` altında ve her sayfada dil değiştirme bağlantısı var. Yeni web sürümleri `docs/website/site.bibo` içindeki `showcase_entries()` listesine (Türkçesi için `showcase_translations()` listesine) ekleniyor; ayrıntılar [`docs/website.md`](docs/website.md) dosyasında

### Performans (ana dalda güncel)

- **Varsayılan hızlı Python arka ucu:** AST, Python kaynak koduna derlenir ve CPython tarafından çalıştırılır (`bibo/pybackend.py`). Bibo fonksiyonları Bibo adını ve argüman sayısını taşıyan düz Python fonksiyonlarıdır; üretilen çağrılar doğrudan onlara gider. Hiçbir fonksiyonun okumadığı üst düzey değişkenler Python yereli olarak kalır ve sonunda modüle yayımlanır. Küçük bir statik analiz, her zaman `int`, `str`, `list`, `dict` veya sabit boyutlu bir int listesi tutan yerelleri bulur; bu değişkenlerin aritmetiği ve karşılaştırmaları çalışma zamanı tip kontrolünü atlar. Kendini çağıran ve döngü içeren fonksiyonlar düz Python tam sayılarıyla çalışan ve Bibo'nun çağrı derinliği sınırını yine kontrol eden saf tam sayı ikizi kazanır; aynı deyimdeki self-çağrılar tek derinlik kontrolünü paylaşır; bilinen bir fabrikanın döndürdüğü yaprak fonksiyona üst düzey çağrılar genel kontrolleri atlar; sabit liste indeksleri ile map okuma/yazma satır içi hızlı yollar kullanır; `while` koşulunda döngüde atanmayan bir yerelin int tip kontrolü döngüden önce bir kez hesaplanır. Diğer her şey `bibo/runtime.py` içindeki ortak yardımcılardan geçer; böylece hata mesajları aynı kalır
- **Referans VM oracle olarak kalıyor:** `bibo --vm dosya.bibo`, `run(..., backend="vm")` ve testlerdeki karşılaştırmalar yığın VM'ini çalıştırır. VM v0.7.0'da hızlandı (karşılaştırma ve atlamayı birleştiren komutlar, gömülü tam sayı yolları, önceden hesaplanan fonksiyon argüman sayısı, yaprak fonksiyonlarda `Frame` ayırmama) ve iyileştirilen runtime yardımcılarını paylaşır
- **`bibo --emit-python dosya.bibo`** hızlı arka ucun ürettiği Python kodunu yazdırır; derleyicinin ne ürettiğini okuyabilirsin
- **Daha hızlı başlangıç:** tembel içe aktarmalar, `dataclasses` yerine düz yuvalı AST ve token sınıfları, `enum.Enum` yerine hafif bir token türü, fonksiyon nesneleri için `types` veya `keyword` içe aktarması yok, varsayılan başlangıç yolunda `__future__`, `typing`, `pathlib`, `dataclasses` ve `unicodedata` yükü yok (`runtime.py` ve `pybackend.py` içindeki yalnızca tip için kullanılan adlar tırnaklı metinlerdir), CLI kaynak dosyaları UTF-8 BOM kodekini yüklemeden bayt olarak okur ve üretilen yardımcı adları düz ASCII'dir. v1.0 launcher'ı (`bibo/launcher.py`) CLI'yi `python -S` ile ve `runpy` olmadan çalıştırır; `bibo.cmd` cmd'nin kendi PATH aramasından sonra bunu kullanır. Launcher başlangıcı CPython'un 0,057 sn'sine karşı 0,055 sn; `python -m bibo` yedeği Python'un `runpy` modülü önce ek modüller yüklediği için 0,094 sn'de kalır
- **Hata eşdeğerliği:** hızlı arka uç üretilen her Python satırı için bir kaynak haritası tutar; böylece çalışma zamanı hataları VM ile aynı mesajı, satırı, sütunu, çağrı zincirini, modül dosyasını ve kaynak satırını bildirir. Tanımsız isim önerileri eksik ismin kendisini önermez
- **Eşdeğerlik testleri ve rastgele ifade testi:** `tests/test_v07.py` iki motoru tüm örneklerde, benchmark'larda, hata durumlarında, modül hatalarında, değerlendirme sırası durumlarında ve 120 belirli rastgele ifadede karşılaştırır; `tests/test_v12.py` 100 rastgele dil paketi ifadesi (bit düzeyi, kümeler, dilim adımları) ve 40 rastgele finally akışı ekler; `tests/test_v10.py` hızlı arka uç iyileştirmeleri için iki motorda çalışan regresyon testleri ekler; bunlara paylaşılan derinlik kontrolü hataları, yaprak fabrika çağrıları ve hızlı launcher da dahildir
- **Benchmark aracı:** sekiz program, bir launcher başlangıç satırı ve bir `python -m bibo` başlangıç referans satırı, ısınma turları, medyan ve MAD, süreç başlangıcı dahil, `--json` ile JSON çıktısı ve `--backend python|vm`. Güncel v1.0.0 sonuçları `tools/benchmarks/results/v1.0.0-python.json` ve `v1.0.0-vm.json`; önceki v0.10.0 ve baseline dosyaları tarih için duruyor
- **Benchmark sonuçları:** v1.0.0'da `fib(25)` CPython'un 0,077 s'sine karşılık 0,086 s (1,1 kat yavaş, v0.6.0 VM'ine göre 19,1 kat hızlı); 200.000 turluk döngü 0,088 s'ye karşılık 0,074 s. Launcher ile sekiz hesaplama benchmark'ının tamamında hızlı arka uç CPython süresinin 0,8-1,1 katında (v0.10.0'da 1,3-1,7 kat yavaştı) ve launcher başlangıcı 0,057 s'ye karşı 0,055 s. v1.0 hız hedeflerinin hepsi tuttu; `python -m bibo` başlangıç satırları tablolarda referans olarak kalıyor

Bibo v1.0.0, v0.6.0'daki tüm dil özelliklerini içerir:

- Map'ler: `{"name": "Sam", "age": 18}`, `user["name"]`, `user["age"] = 19`, `len(user)`, `"name" in user`, `for key in user`, eşitlik ve doğruluk değeri. Anahtarlar metindir. `maps` modülü `keys`, `values`, `items`, `get` ve `remove` ekler
- Dilimleme: listelerde ve metinlerde `items[1:3]`, `items[:2]`, `items[2:]`, `items[::2]` ve `items[::-1]` gibi negatif adımlar
- Kümeler: `{1, 2, 3}`, `set()`, `set(liste ya da metin)`, `add`, `remove`, `discard`, `|`, `&`, `-`, `^`, `len`, `in`, `for`, eşitlik ve `type(k) == "set"`
- İşlemler: `+=`, `-=`, `*=`, `/=`, `%=`, `&=`, `|=`, `^=`, `<<=`, `>>=`, `in` / `not in`, `**`, bit düzeyi `& | ^ ~ << >>` ve `0 <= x < 10` gibi zincirleme karşılaştırmalar. Bibo `//` işaretini yorum için kullandığından taban bölme `math.idiv(a, b)` ile yapılır
- `try { ... } catch err { ... }` çalışma zamanı hatalarını yakalar ve hata mesajını metin olarak `err` değişkenine verir; isteğe bağlı `finally { ... }` bloğu her durumda çalışır (`catch` olmadan da kullanılabilir). Yakalanmayan hatalara `called from line N, in fonksiyon` satırları ve yazım hatalarında `Did you mean 'total'?` gibi öneriler eklenir
- Varsayılan parametreler (`fn greet(name, greeting = "Hello")`) ve liste ayırma (`a, b = [1, 2]`). Varsayılan değerler fonksiyon tanımlandığı anda bir kez hesaplanır
- f-string'ler (`f"Hello, {name}!"`) ve birkaç satıra yayılabilen üç tırnaklı metinler (`"""..."""`)
- `for` döngüsünde `range(...)` tembel bir yineleyici kullanır, önce listenin tamamını oluşturmaz; değer olarak kullanılan `range(...)` yine normal liste döndürür
- Standart kütüphane: yeni `json` (`parse`, `stringify`, `pretty`) ve `time` (`timestamp`, `today`, `now`, `clock`, `sleep`) dahil on modül; ayrıca `files`, `lists`, `maps`, `math`, `random`, `sqlite`, `text` ve `web`
- Hazır fonksiyonlar: `is_number(value)` ve `exit(code?)`; `args` betik adından sonraki komut satırı argümanlarını tutar
- VS Code eklentisi 0.5.0 `try`, `catch`, `finally`, `is_number`, `exit`, `**`, bit düzeyi işlemleri, küme fonksiyonlarını, birleşik atama işlemlerini ve yeni web ile dosya yardımcı adlarını renklendirir
- VS Code eklentisinde Code Runner desteği: Code Runner kuruluysa ve bir `.bibo` dosyası açıldığında eklenti, kullanıcı ayarlarındaki `code-runner.executorMapByFileExtension` ayarına `".bibo": "bibo"` girdisini ekler (kullanıcı daha önce kendi `.bibo` girdisini yazmadıysa); böylece Code Runner'ın **Run Code** düğmesi de Bibo dosyalarını çalıştırır. Code Runner'ın diğer varsayılanları değişmez
- Bibo hiç kurulu değilse indirme bağlantısı gösteren uyarı: Bibo'nun oynat düğmesi ve **Bibo: Open Bibo REPL** komutu, `BiboSetup.exe` indirme adresini yazar ve **Open download page** düğmesi sunar
- `tools/vscode/` klasöründeki `axdeshwid.bibo` 0.5.0 VS Code eklentisi: `.bibo` dosyaları için sözdizimi renklendirme ve düzenleyici başlığındaki oynat düğmesiyle dosyayı kaydedip terminalde çalıştırma
- VS Code komut paletinde **Bibo: Open Bibo REPL** komutu ve başlatıcı seçmek için `bibo.executable` ayarı
- `BiboSetup.exe` Python kurulumuna benzeyen bir sihirbaz kullanır: ilk sayfada **Install Now** ya da **Customize installation** ile Optional Features (VS Code bulunduysa Bibo eklentisi dahil) ve Advanced Options (PATH, Başlat menüsü kısayolu, kurulum klasörü). Sessiz kurulumda `/S`, `/D=`, `/NOPATH`, `/NOSTARTMENU`, `/NOREG` ve `/NOVSCODE` seçenekleri aynen çalışır; kaldırıcı eklentiyi de kaldırır
- `bibo-0.5.0.vsix` sürüme ekleniyor (`python tools/build_vscode_extension.py` ile `dist/` içine derlenir) ve elle `code --install-extension bibo-0.5.0.vsix` komutuyla ya da VS Code'da **Extensions: Install from VSIX...** ile kurulabilir
- Modüller: `import math`, `import text as t`, `import lists, random`, `from math import sqrt, pi as circle` ve `modül.üye` erişimi
- `bibo/lib/` içinde Bibo ile yazılmış standart kütüphane: `math`, `text`, `lists`, `random`, `maps` ve `files`
- Modül kuralları: bir modül program başına bir kez çalışır, kendi genel isimlerini tutar ve `_` ile başlamayan her ismi dışarı açar. Önce standart kütüphaneye, sonra programın klasörüne bakılır
- `error("mesaj")` programı okunaklı bir mesajla durdurur; bir modülün içindeki hata o modülün dosyasını ve satırını gösterir
- Çağrı sonucunu doğrudan çağırma: `make_adder(5)(3)`
- Windows kurulum dosyası `BiboSetup.exe` (Başlat menüsü kısayolu, PATH'e eklenen `bibo` komutu, Windows Ayarlar'dan kaldırma) ve `bibo` komutu için `pip install .`
- Proje klasöründeki `bibo.cmd` artık her klasörden çalışıyor ve Python'u `py -3` ya da `python` ile buluyor
- Değişkenler; `#` ya da `//` ile yorumlar; sayılar, metinler, mantıksal değerler (`true`, `false`, `True`, `False`) ve boş değer (`null`, `None`)
- Listeler: `[1, 2, 3]`, indeksleme (`items[0]`, `items[-1]`), dilimleme, indekse atama (`items[0] = 5`), ayırma ve listeleri birleştiren `+`
- Metinlerde indeksleme ve dilimleme, kaçış dizileri, tekrar (`"ab" * 3`), f-string'ler ve üç tırnaklı metinler
- İşlemler: `+ - * / % **`, karşılaştırmalar (`== != < <= > >=`, zincirlenebilir), `in` / `not in`, birleşik atama, `and`, `or`, `not`
- Doğruluk değeri: `if`, `while`, `and`, `or` ve `not` her değeri kabul eder; `0`, `0.0`, `""`, `[]`, `{}`, `false` ve `null` yanlıştır
- `+` bir taraf metinse değerleri metin olarak birleştirir; `*` metin ve listeyi iki taraftan birindeki tam sayıyla tekrarlar
- `{ ... }` bloklarıyla `if`, `elif`, `else if`, `else`; girinti serbest, ifadeler işlemden sonra ya da parantez içinde satırlara bölünebilir
- `break` ve `continue` destekli `while` döngüleri ve `for x in liste { ... }` döngüleri (listeler, metinler ve map'ler)
- Fonksiyonlar: `fn ad(a, b, c = 1) { ... return ... }`, varsayılan parametreler, değer olarak kullanılabilen fonksiyonlar, 1.000 çağrıya kadar özyineleme, closure'lar, yerel kapsamlar
- Bytecode derleyici, sık kullanılan kalıpları birleştiren komutlara sahip referans yığın sanal makinesi ve varsayılan hızlı Python arka ucu
- Hazır fonksiyonlar: `print`, `input`, `len`, `type`, `str`, `num`, `is_number`, `append`, `pop`, `range`, `error`, `exit`; `args` betik argümanlarını tutar
- Satır sonundaki işlem ya da anahtar kelimeden sonra devam eden ve `import` kabul eden etkileşimli kabuk (REPL)
- Dosya, satır, sütun ve `^` işaretçisi gösteren hata mesajları

## Hızlı Başlangıç

Python 3.10 veya üzeri gerekir.

### Windows'ta: kurulum dosyası

[En son sürümden](https://github.com/axdeshwid/bibo/releases/latest) `BiboSetup.exe` dosyasını indir ve çift tıkla. Kurulum şunları yapar:

- Python 3.10 veya üzerinin kurulu olup olmadığını kontrol eder (`py -3` ya da `python`); yoksa python.org'u açan bir düğme gösterir;
- Bibo'yu standart kütüphane, örnekler, Türkçe rehberler ve bu README ile birlikte `%LOCALAPPDATA%\Programs\Bibo` klasörüne çıkarır;
- Bu klasörü kullanıcı PATH'ine ekler, böylece yeni bir terminalde `bibo` komutu çalışır;
- Başlat menüsüne "Bibo" kısayolu koyar ve Windows Ayarlar → Yüklü uygulamalar listesine **Bibo Language 1.0.0** olarak kaydeder (`bibo` diye aratınca çıkar), Bibo ikonu ve çalışan bir kaldırma girdisiyle birlikte;
- VS Code kuruluysa (stable ya da Insiders) Bibo eklentisini VS Code'a kurar; böylece `.bibo` dosyaları renklenir ve oynat düğmesiyle çalışır.

Kurduktan sonra **yeni** bir terminal aç ve şunları çalıştır:

```powershell
bibo --version
bibo examples\hello.bibo
bibo
```

Kurulum ayrıca `/S` (sessiz), `/D=<klasör>` (başka bir klasöre kur), `/NOPATH`, `/NOSTARTMENU`, `/NOREG` ve `/NOVSCODE` (PATH, kısayol, kayıt defteri ya da VS Code eklentisini atla) seçeneklerini kabul eder. Sessizce kaldırmak için `"%LOCALAPPDATA%\Programs\Bibo\uninstall.exe" /UNINSTALL /S` komutunu çalıştır. Sessiz kurulum başarısız olursa `%TEMP%\BiboSetup-error.log` dosyasına hata yazar ve 1 koduyla çıkar.

### VS Code'da

Kurulum VS Code'u bulursa Bibo eklentisini kurar. VS Code'u yeniden aç (zaten açıksa **Developer: Reload Window** komutunu çalıştır), sonra herhangi bir `.bibo` dosyasını aç. `.bibo` dosyaları Gezgin'de `.py` dosyalarındaki Python ikonu gibi Bibo `[B]` dosya ikonuyla görünür. Dosya renklenir ve düzenleyici başlığında bir oynat düğmesi çıkar; bu düğme dosyayı kaydedip terminalde çalıştırır, yani `input()` kullanan programlar da çalışır. Komut paletinden **Bibo: Open Bibo REPL** komutuyla etkileşimli kabuğu açabilirsin.

Code Runner da kuruluysa **Run Code** düğmesi artık `.bibo` dosyalarıyla da çalışır. Bir `.bibo` dosyası açıldığında Bibo eklentisi, kullanıcı ayarlarındaki `code-runner.executorMapByFileExtension` ayarına `".bibo": "bibo"` girdisini ekler; kullanıcı, çalışma alanı ya da klasör ayarlarında `.bibo` girdisini zaten yazdıysa dokunmaz. Code Runner'ın diğer varsayılanları olduğu gibi kalır. Code Runner komutu varsayılan olarak Output panelinde çalıştırdığı için `input()` orada çalışmaz; girdi okuyan programlar için `code-runner.runInTerminal` ayarını `true` yap ya da her zaman terminal açan Bibo'nun oynat düğmesini kullan.

Bibo'nun kendisi hiç kurulu değilse (örneğin yalnızca eklentiyi kurduysan) Bibo'nun oynat düğmesi ve **Bibo: Open Bibo REPL** komutu, indirme bağlantısını gösteren bir uyarı ve **Open download page** düğmesi çıkarır.

Kurulum VS Code'u bulamadıysa ya da eklentiyi atladıysan [en son sürümden](https://github.com/axdeshwid/bibo/releases/latest) `bibo-0.6.0.vsix` dosyasını indir ve şu komutla kur:

```bash
code --install-extension bibo-0.6.0.vsix
```

VS Code içinde **Extensions: Install from VSIX...** komutuyla indirdiğin dosyayı seçmek de olur. Eklentiyi kaldırmak için `code --uninstall-extension axdeshwid.bibo` yazabilirsin.

Kaynak klasöründen kendin derlemek istersen:

```bash
python tools/build_vscode_extension.py
code --install-extension dist/bibo-0.6.0.vsix
```

### Kaynak klasöründen

```bash
git clone https://github.com/axdeshwid/bibo.git
cd bibo

# Bir programı çalıştır ve etkileşimli kabuğu aç (Windows başlatıcısı)
bibo.cmd run examples\hello.bibo
bibo.cmd

# Testleri Bibo'nun kendi komutuyla çalıştır
bibo.cmd test

# Hızlı arka ucun ürettiği Python kodunu yazdır
bibo.cmd run --emit-python examples/hello.bibo

# Referans yığın VM'iyle çalıştır
bibo.cmd run --vm examples/hello.bibo

# CPython ile hızı karşılaştır
python tools/benchmarks/run_benchmarks.py
python tools/benchmarks/run_benchmarks.py --backend vm --repeats 5
```

Windows'ta `bibo.cmd` senin yerine Bibo'yu çağırır; hiçbir şey kurmadan `bibo.cmd run examples\hello.bibo` çalışır. Linux veya macOS'ta (ya da Windows başlatıcısı olmadan) `bibo.cmd` yerine `python -m bibo` yaz ya da bir kez `pip install .` çalıştırıp her yerde `bibo` kullan: `bibo test v08 -v`, `bibo run examples/hello.bibo`, `bibo serve examples/web/notes_site.bibo 8080`.

### pip ile

```bash
pip install .
bibo --version
bibo run examples/hello.bibo
bibo test v08 -v
```

Bu komut, bu depoyu klonladığın klasörden `bibo-lang` paketini, standart kütüphane dosyalarını ve `bibo` komutunu kurar. Kaldırmak için `pip uninstall bibo-lang` yaz. Paket PyPI'da yayınlanmadı.

### Kurulum dosyasını kendin oluşturmak

```bash
python tools/build_installer.py
```

Bu komut .NET Framework 4.x ile gelen C# derleyicisini (`csc.exe`, Windows'ta) kullanır. `tools/build_vscode_extension.py` ile `dist/bibo-0.6.0.vsix` dosyasını yeniden üretir, `dist/BiboSetup.exe` dosyasını oluşturur ve ikisini de kurulumun içine gömer. Dışarıdan hiçbir şey indirmez.

### Merhaba, Bibo!

```bibo
# hello.bibo
print("Hello, Bibo!")

name = input("What is your name? ")
print("Hello, " + name + "!")

age = num(input("How old are you? "))

if age >= 18 {
    print("Welcome aboard!")
} else {
    print("Keep learning, you'll get there!")
}
```

Dosyayı `hello.bibo` adıyla kaydet ve `bibo run hello.bibo` (ya da `bibo hello.bibo`; kurulum yapmadan Windows kaynak klasöründe `bibo.cmd run hello.bibo`) ile çalıştır.

### Fonksiyonlar

```bibo
fn factorial(n) {
    if n <= 1 {
        return 1
    }
    return n * factorial(n - 1)
}

print(factorial(5))   # 120
```

## Dil Kılavuzu

### Yorumlar

Bibo'da iki yorum stili var. İkisi de yorum işaretinden satır sonuna kadar her şeyi yok sayar:

```bibo
# Bu bir yorumdur.
// Bu da bir yorumdur.
print("Hello")  # yorumlar kodun sağına da yazılabilir
```

### Değerler ve değişkenler

| Tür | Örnekler | `type(x)` sonucu |
|---|---|---|
| Sayı | `42`, `3.14`, `-7` | `"number"` |
| Metin | `"hello"`, `'hello'` | `"string"` |
| Mantıksal değer | `true`, `false` (ayrıca `True`, `False`) | `"bool"` |
| Boş değer | `null` (ayrıca `None`) | `"null"` |
| Liste | `[1, 2, 3]`, `[]` | `"list"` |
| Map | `{"name": "Sam", "age": 18}`, `{}` | `"map"` |
| Küme | `{1, 2, 3}`, `set()` | `"set"` |
| Fonksiyon | `fn add(a, b) { ... }`, `print` | `"function"` |
| Modül | `import math`, ardından `math` | `"module"` |

```bibo
name = "Bibo"
year = 2026
pi = 3.14
is_fun = true
nothing = null

year = year + 1       # değişkenlerin değeri sonradan değiştirilebilir
```

Değişken adları harf, rakam ve alt çizgi içerebilir; rakamla başlayamaz ve anahtar kelime olamaz. Unicode harfler de çalışır: `yaş = 16` geçerli bir değişken adıdır.

Hazır fonksiyonlar ve `fn` ile tanımladığın fonksiyonlar sıradan birer değişkendir. `fn len(x) { ... }` yazarsan ya da `len`'e değer atarsan hazır fonksiyonun yerini yeni değer alır. Kendi değişkenlerin için `print`, `len` gibi isimleri kullanmamaya çalış.

### İşlemler

Öncelik sırası en yüksekten en düşüğe:

| Öncelik | İşlemler | Anlamı |
|---|---|---|
| 1 | `( ... )`, `ad(...)`, `deger[indeks]`, `deger[bas:son:adim]`, `modül.üye` | parantez, fonksiyon çağrısı, indeksleme, dilimleme, üye erişimi |
| 2 | `**` | kuvvet (sağdan birleşir: `2 ** 3 ** 2` = `2 ** 9`) |
| 3 | `-x`, `~x` | tekli eksi, bit düzeyi değil |
| 4 | `*`, `/`, `%` | çarpma, bölme, mod |
| 5 | `+`, `-` | toplama, çıkarma (`+` metni ve listeyi de birleştirir) |
| 6 | `<<`, `>>` | bit kaydırma |
| 7 | `&` | bit düzeyi ve ya da küme kesişimi |
| 8 | `^` | bit düzeyi xor ya da küme simetrik farkı |
| 9 | `|` | bit düzeyi veya ya da küme birleşimi |
| 10 | `<`, `<=`, `>`, `>=`, `==`, `!=`, `in`, `not in` | karşılaştırmalar; zincirlenebilir |
| 11 | `not` | mantıksal değil |
| 12 | `and` | mantıksal ve (kısa devre) |
| 13 | `or` | mantıksal veya (kısa devre) |
| 14 | `=`, `+=`, `-=`, `*=`, `/=`, `%=`, `&=`, `|=`, `^=`, `<<=`, `>>=` | atama (ifade değil, ayrı bir deyimdir) |

Notlar:

- `not x == 5` demek `not (x == 5)` demektir; `x + 1 == 6` demek `(x + 1) == 6` demektir.
- **Kuvvet:** `2 ** 10` → `1024`. `**` tekli eksiden daha sıkı bağlar: `-2 ** 2` → `-4`, `(-2) ** 2` → `4`. Negatif üs ondalıklı sonuç verir (`2 ** -1` → `0.5`). `(-1) ** 0.5` hata verir, çünkü sonuç gerçek bir sayı değildir.
- `//` Bibo'da yorum başlatır (`7 // 2` sadece bir yorum satırıdır). Aşağı yuvarlanan tam sayı bölmesi için `math.idiv(7, 2)` kullan.
- **Zincirleme karşılaştırma:** `0 <= x < 10` demek `0 <= x and x < 10` demektir; ama `x` yalnızca bir kez hesaplanır. Sonraki terimler yalnızca o ana kadarki karşılaştırmalar doğruyken hesaplanır. `in` ve `not in` dahil her karşılaştırma zincirlenebilir: `0 < count in [1, 2, 3]`.
- **`in` ve `not in`:** `2 in [1, 2, 3]` liste elemanlarını `==` ile aynı eşitlik kurallarıyla arar; `"bi" in "bibo"` metin içinde parça arar (sol taraf metin olmalıdır); `"name" in user` map anahtarlarına bakar; `2 in {1, 2}` küme elemanlarını arar. Sağ taraf liste, metin, map ya da küme olmalıdır; diğer değerler hata verir.
- **Birleşik atama:** `total += 1`, `total = total + 1` demenin kısasıdır. `-=`, `*=`, `/=`, `%=` ve bit düzeyi `&=`, `|=`, `^=`, `<<=`, `>>=` aynı şekilde çalışır; değişkenlerde, liste elemanlarında ve map girdilerinde kullanılabilir (`items[0] += 5`, `user["age"] += 1`). Eleman için liste ya da map ve indeks yalnızca bir kez hesaplanır. `items += [4]` yeni bir liste oluşturur (`items = items + [4]` gibi), bu yüzden eski listeye işaret eden başka değişkenler değişmez.
- `and` ve `or` kısa devre yapar ve Python'daki gibi bir operandını döndürür: `print(0 or 5)` → `5`, `print("a" and 2)` → `2`. Sağ taraf yalnızca gerektiğinde hesaplanır. `not` her zaman `true` ya da `false` döndürür.
- Her değer koşul olarak kullanılabilir. `false`, `null`, `0`, `0.0`, `""`, `[]`, `{}` ve `set()` yanlıştır; diğer bütün değerler doğrudur. Yani `if items { ... }` listesi boş değilken, `if user { ... }` map'in anahtarları varken çalışır.
- `==` değerleri karşılaştırır. Farklı türdeki değerler asla eşit değildir (`1 == "1"` → `false`, `1 == true` → `false`). Listeler aynı elemanlara aynı sırada sahipse eşittir. Map'ler aynı anahtarlara ve eşit değerlere sahipse (sıra fark etmez) eşittir. Kümeler aynı elemanlara sahipse (sıra fark etmez) eşittir. Fonksiyonlar yalnızca aynı fonksiyonsa eşittir.
- `+` iki sayıyı toplar ya da iki listeyi yeni bir listede birleştirir: `[1, 2] + [3]` → `[1, 2, 3]`. Taraflardan biri metinse `+` iki tarafı da metin olarak birleştirir: `"age: " + 5` → `"age: 5"`, `[1, 2] + " end"` → `"[1, 2] end"`. Diğer birleşimler hata verir ve hata mesajı nelerin çalıştığını söyler. Map'lerin `+` işlemi yoktur.
- `*` iki sayıyı çarpar. Ayrıca metni ya da listeyi iki taraftan birindeki tam sayıyla tekrarlar: `"ab" * 3` ve `3 * "ab"` → `"ababab"`, `[0] * 3` → `[0, 0, 0]`. `1.5` ya da `0.5` kez tekrar hata verir, `2.0` çalışır.
- `-`, `/` ve `%` yalnızca sayılarla çalışır; ancak iki kümede `-` fark işlemidir.
- **Bit düzeyi işlemler:** `&`, `|`, `^`, `~`, `<<` ve `>>` yalnızca tam sayılarla çalışır; mantıksal değerler ve ondalıklı sayılar hata verir. Negatif sayılar ikiye tümleyen kurallarını kullanır: `-7 >> 1` → `-4`, `~x` → `-(x + 1)`. Negatif sayı kadar kaydırma hata verir. İki kümede `&`, `|` ve `^` kesişim, birleşim ve simetrik farktır.
- Liste ve map'ler `==` ve `!=` ile karşılaştırılabilir; `<`, `>`, `<=`, `>=` ile karşılaştırılamaz.
- `/` gerektiğinde ondalıklı sonuç verir: `10 / 4` → `2.5`, `6 / 2` ekranda `3` olarak görünür.

### Yazdırma ve girdi alma

```bibo
print("Hello", "Bibo", 3)      # Hello Bibo 3
print()                        # boş satır yazar

name = "Sam"
print(f"Hello, {name}!")       # Hello, Sam!

name = input("Your name: ")    # sorar, cevabı metin olarak döndürür
age = num(input("Your age: ")) # cevabı sayıya çevirir
```

### Koşullar ve yerleşim

```bibo
score = 75

if score >= 90 {
    print("A")
} elif score >= 70 {
    print("B")
} elif score >= 50 {
    print("C")
} else {
    print("Keep going")
}
```

- `{ }` bir bloğu belirtir; girinti yalnızca okunaklık içindir. Boşluk, sekme ya da hiç girinti olmaması fark etmez.
- `elif` ile `else if` aynı şeydir. `elif` ve `else`, `}` işaretinden sonra alt satırda da başlayabilir.
- Blok tek satırda yazılabilir: `if score > 50 { print("Passed") }`.
- Bir satır işlemle (`+ - * / % ** == != < <= > >= += -= *= /= %= in`) ya da `and`, `or`, `not`, `else`, `elif`, `if` ile bitiyorsa sonraki satırda devam eder.
- `( )`, `[ ]` ve map yazımlarının (`{ ... }`, anahtar ve iki nokta üst üste ile) içinde satır sonları yok sayılır; çağrılar, listeler ve map'ler serbestçe satırlara bölünebilir.
- Yeni satırın başında işlem yazmak (önceki satır işlemle bitmiyorsa) sözdizimi hatasıdır. İşlemi önceki satırın sonuna yaz.

```bibo
total = 1 +
    2 * 3

if
score >= 70
{
    print("Passed")
}

print(
    "Total:",
    total
)
```

### Döngüler

```bibo
count = 1
while count <= 3 {
    print(count)
    count = count + 1
}
```

`break` en içteki döngüden hemen çıkar. `continue` bir sonraki tura atlar:

```bibo
number = 0
while number < 10 {
    number = number + 1
    if number % 2 == 0 {
        continue        # çift sayıları atla
    }
    if number > 7 {
        break           # 9'a gelmeden döngüden çık
    }
    print(number)       # 1, 3, 5, 7
}
```

`break` ve `continue`, `for` döngülerinde de çalışır (aşağıya bak). İkisini döngü dışında kullanmak sözdizimi hatasıdır. İkisi de yalnızca içinde bulundukları en içteki döngüyü etkiler.

`while` da `if` ile aynı doğruluk kurallarını kullanır; liste boşalana kadar koşul olarak çalışır:

```bibo
items = [1, 2, 3]
while items {
    print(len(items))
    pop(items)
}
```

### Listeler

Liste, sıralı bir değer grubudur. Köşeli parantezle yazılır:

```bibo
fruits = ["apple", "banana", "cherry"]
numbers = [1, 2, 3]
mixed = [1, "two", true, null, [3, 4]]
empty = []
```

Listeler birden fazla satıra yayılabilir ve sonunda virgül kalabilir.

İndeksleme 0'dan başlar. Negatif indeksler sondan sayar; `items[-1]` son elemandır:

```bibo
print(fruits[0])           # apple
print(fruits[-1])          # cherry
print(fruits[1])           # banana

fruits[1] = "blueberry"    # bir elemanı değiştir
print(fruits)              # ["apple", "blueberry", "cherry"]
```

Sınırın dışına okumaya ya da yazmaya çalışmak, indeksi ve liste uzunluğunu söyleyen bir `RuntimeError` verir. İndeks tam sayı olmalıdır; `items[1.0]` çalışır, `items[0.5]` çalışmaz.

Listeler referansla paylaşılır: bir listeyi değişkene atamak ya da fonksiyona vermek onu kopyalamaz.

```bibo
a = [1, 2]
b = a
b[0] = 99
print(a)      # [99, 2]
```

İki listeyi birleştirip yeni bir liste yapmak için `+`, eleman sayısı için `len`, sona eleman eklemek için `append(liste, deger)`, son elemanı çıkarıp döndürmek için `pop(liste)` kullanılır:

```bibo
numbers = [1, 2]
numbers = numbers + [3]     # [1, 2, 3], yeni bir liste
append(numbers, 4)          # numbers artık [1, 2, 3, 4]
last = pop(numbers)         # last = 4, numbers = [1, 2, 3]
print(len(numbers))         # 3
```

`*` bir listeyi tekrarlar: `[0] * 4` → `[0, 0, 0, 0]`, `2 * [1, 2]` → `[1, 2, 1, 2]`; sıfır ya da negatif sayı `[]` verir.

`print`, listelerin içindeki metinleri tırnak içinde gösterir: `print(["a", 1])` → `["a", 1]`. İç içe listeler de aynı şekilde yazılır: `[[1, 2], [3]]`.

Dilimleme, listenin bir parçasını asıl listeyi değiştirmeden alır:

```bibo
numbers = [10, 20, 30, 40, 50]
print(numbers[1:4])     # [20, 30, 40]
print(numbers[:2])      # [10, 20]
print(numbers[3:])      # [40, 50]
print(numbers[-2:])     # [40, 50]
print(numbers[:])       # listenin bir kopyası
```

Dilim `bas:son` ya da `bas:son:adim` şeklindedir; `bas` dahil, `son` dahil değildir. Negatif konumlar sondan sayar, negatif adımlar geriye gider (`numbers[::-1]` listenin tersidir) ve liste dışındaki konumlar hata vermek yerine sınıra çekilir. `0` adım hata verir; dilime atama (`numbers[1:2] = [9]`) sözdizimi hatasıdır. `lists.slice(numbers, bas, son)` adımsız aynı dilimi fonksiyon çağrısıyla verir.

`in`, bir listenin bir değeri içerip içermediğini `==` ile aynı eşitlik kurallarıyla kontrol eder: `2 in [1, 2, 3]` → `true`. Uzunluklar eşitse `a, b = [1, 2]` bir listeyi değişkenlere ayırır. `items[0] += 5` tek bir elemanı günceller; `items += [4]` ise `items = items + [4]` ile aynıdır ve yeni bir liste oluşturur.

### Map'ler

Map, değerleri metin anahtarların altında tutar. Süslü parantez ve iki nokta üst üste ile yazılır:

```bibo
user = {"name": "Sam", "age": 18}
empty = {}
print(user["name"])           # Sam
print(len(user), type(user))  # 2 map

user["age"] = 19              # bir değeri değiştir
user["city"] = "Paris"        # yeni bir anahtar ekle
print(user)                   # {"name": "Sam", "age": 19, "city": "Paris"}
```

- Anahtarlar metin olmalıdır. `user[1]` ve `{1: "one"}` çalışma zamanı hatası verir: `Map keys must be strings, but got a number.`
- Map'te olmayan bir anahtarı okumak `Key 'city' was not found in the map.` hatası verir. Eksik anahtar normal bir durumsa `maps.get(map, anahtar, yedek)` kullan.
- `in` anahtarları kontrol eder: `"name" in user` → `true`.
- `for key in user { ... }` anahtarları eklenme sırasıyla gezer (ilk eklendikleri sıra). Bir değeri değiştirmek sırasını korur; yeni anahtar sona eklenir.
- `print`, map'leri anahtarları tırnak içinde göstererek yazar: `{"name": "Sam", "age": 19}`. Liste ve map'ler serbestçe iç içe geçebilir: `"tags"` anahtarının değeri bir listeyse `user["tags"][0]` çalışır.
- Map'ler listeler gibi referansla paylaşılır: bir map'i başka değişkene atamak onu kopyalamaz. `==` map'leri anahtar ve değerlerine göre karşılaştırır, sıra fark etmez; `1` ile `true` yine farklı değerlerdir.
- Boş map `{}` koşullarda `[]` ve `""` gibi yanlış sayılır.
- Map yazımları birden fazla satıra yayılabilir (`{`, sonra her satırda bir `"anahtar": deger,`, sonra `}`) ve sonda virgül kalabilir.

`maps` modülü map'ler için yardımcılar içerir:

```bibo
import maps

user = {"name": "Sam", "age": 18}
print(maps.keys(user))                   # ["name", "age"]
print(maps.values(user))                 # ["Sam", 18]
print(maps.items(user))                  # [["name", "Sam"], ["age", 18]]
print(maps.get(user, "city", "unknown")) # unknown
print(maps.remove(user, "age"))          # 18
print(user)                              # {"name": "Sam"}
```

`maps.items` `[anahtar, deger]` listelerinden oluşan bir liste döndürür, çünkü Bibo'da tuple yoktur. `maps.remove` map'i değiştirir ve çıkarılan değeri döndürür; olmayan bir anahtarı silmek hata verir.

### Kümeler

Küme, aynı değeri birden fazla kez tutmayan bir koleksiyondur. Süslü parantez ve virgülle yazılır; `{}` boş map olarak kalır, bu yüzden boş küme için `set()` kullan. Bir küme yazdırılırken ve `for` ile gezilirken değerlerin ilk eklendiği sırayı korur:

```bibo
k = {1, 2, 3, 2, 1}
print(k)                 # {1, 2, 3}
print(len(k), type(k))   # 3 set
print(2 in k, 5 in k)    # true false
bos = set()              # boş küme
```

Kümeler sayı, metin, mantıksal değer ve null tutar. Liste, map ve başka bir küme eleman olamaz; bunlar anlaşılır bir hata verir. Bibo'nun eşitlik kurallarına göre `1` ile `1.0` aynı elemandır, `true` ile `1` ise farklıdır. `add(kume, deger)`, `remove(kume, deger)` (değer yoksa hata) ve `discard(kume, deger)` kümeyi yerinde değiştirir:

```bibo
k = {1, 2}
add(k, 3)                # {1, 2, 3}
remove(k, 1)             # {2, 3}
discard(k, 9)            # değer yoksa hata vermez

a = {1, 2}
b = {2, 3}
print(a | b, a & b, a - b, a ^ b)   # {1, 2, 3} {2} {1} {1, 3}
print(a == {2, 1}, a == [1, 2])     # true false
print(set([1, 2, 2, 3]), set("aba"))  # {1, 2, 3} {"a", "b"}
```

`|` birleşim, `&` kesişim, `-` fark ve `^` simetrik farktır; aynı işaretler tam sayılarda bit düzeyi işlem olarak da çalışır. `for x in k { ... }`, `len(k)`, `x in k`, `set(k)` ve eşitlik beklendiği gibi çalışır. Boş küme koşulda yanlıştır. Küme boşsa `set()`, doluysa `{1, 2}` olarak gösterilir ve içindeki metinler tırnaklı yazılır. JSON küme saklayamaz: `json.stringify` çağırmadan önce kümeyi listeye çevir ya da `for x in k { append(liste, x) }` ile liste oluştur.

### for döngüleri

`for`, bir listenin her elemanı, bir metnin her karakteri ya da bir map'in her anahtarı için bloğu bir kez çalıştırır:

```bibo
for fruit in ["apple", "banana", "cherry"] {
    print(fruit)
}

for letter in "abc" {
    print(letter)
}

for n in range(1, 6) {      # 1, 2, 3, 4, 5
    print(n * n)
}

user = {"name": "Sam", "age": 18}
for key in user {
    print(key, user[key])   # name Sam / age 18
}
```

- `range(stop)` 0'dan başlayıp `stop` hariç sayıları verir. `range(start, stop)` ve `range(start, stop, step)` Python'daki gibi çalışır.
- Bir `for` döngüsünde `range(...)` tembeldir: `for n in range(10000000)` önce listeyi oluşturmadan sayılar üzerinde döner. Değer olarak kullanılan `range(3)` yine normal bir liste döndürür. `range` adına kendi fonksiyonunu atarsan `for` senin fonksiyonunu kullanır.
- `break` ve `continue`, `while` döngüsündeki gibi çalışır; `try` bloklarının içinde de çalışır.
- Döngü değişkeni geçerli kapsamda sıradan bir değişkendir. Döngü bittikten sonra son değerini korur.
- `for` liste, metin ya da map kabul eder. Diğer değerler `RuntimeError` verir.

### Metinler

Metinler çift ya da tek tırnakla yazılabilir. `+` metinleri ya da bir metinden sonra gelen her değeri birleştirir, `*` metni tekrarlar, `==` karşılaştırır, `[...]` tek bir karakteri okur:

```bibo
greeting = "Hello" + ", " + "Bibo!"
print(greeting)          # Hello, Bibo!
print(greeting[0])       # H
print(greeting[-1])      # !
print(len(greeting))     # 12
print("ab" * 3)          # ababab
print("Total: " + 12)    # Total: 12
```

Metin içindeki kaçış dizileri: `\n` (satır sonu), `\t` (sekme), `\r`, `\\`, `\"` ve `\'`. Metinler listeler gibi indekslenebilir ve dilimlenebilir: `"bibo"[0]` → `"b"`, `"bibo"[1:3]` → `"ib"`. `in`, bir parçanın metinde geçip geçmediğini kontrol eder: `"bi" in "bibo"` → `true`. Metinler indeks atamasıyla değiştirilemez.

Üç tırnaklı `"""..."""` ya da `'''...'''` metinleri birkaç satıra yayılabilir. Normal tek ve çift tırnaklı metinler satır sonuna kadar yazılır.

```bibo
message = """Hello,
Bibo!"""
print(message)
```

f-string, tırnaktan önce `f` ile başlar. `{ ... }` içindeki her şey hesaplanır ve metin olarak yerine yazılır; `{{` ve `}}` düz süslü parantez verir:

```bibo
name = "Sam"
items = [1, 2, 3]
print(f"{name} has {len(items)} items: {items[0] + items[1]}")  # Sam has 3 items: 3
print(f"{{ {name} }}")                                         # { Sam }
```

`{ ... }` içinde map erişimi dahil her ifade kullanılabilir: `f"{user['name']}"`. Başında `f` olmayan `"{name}"` metni değişmez. Üç tırnaklı f-string'ler (`f"""..."""`) de çalışır.

### Fonksiyonlar

```bibo
fn greet(name) {
    return "Hello, " + name + "!"
}

fn add(a, b) {
    return a + b
}

print(greet("Bibo"))   # Hello, Bibo!
print(add(2, 3))       # 5
```

- `fn ad(parametreler) { ... }` bir fonksiyon tanımlar. Parametreler virgülle ayrılır.
- `return deger` bir değeri geri verir ve fonksiyonu durdurur. Değersiz `return` ya da fonksiyonun sonuna ulaşmak `null` döndürür.
- Fonksiyonlar birer değerdir. Değişkenlere atanabilir, başka fonksiyonlara argüman olarak verilebilir ve fonksiyonlardan döndürülebilir:

```bibo
fn apply_twice(f, value) {
    return f(f(value))
}

fn double(n) {
    return n * 2
}

print(apply_twice(double, 5))   # 20

alias = double
print(alias(7))                 # 14
```

- Bir fonksiyon kendini çağırabilir:

```bibo
fn factorial(n) {
    if n <= 1 {
        return 1
    }
    return n * factorial(n - 1)
}

print(factorial(5))   # 120
```

- Parametrelerin varsayılan değerleri olabilir. Varsayılanlar parametre listesinin sonunda olmalıdır:

```bibo
fn greet(name, greeting = "Hello") {
    return greeting + ", " + name
}
print(greet("Sam"))          # Hello, Sam
print(greet("Sam", "Hi"))    # Hi, Sam
```

  Varsayılan ifade her çağrıda değil, fonksiyon tanımlandığı anda bir kez hesaplanır. Eksik ya da fazla argüman `Function 'greet' expects at least 1 argument, but got 0.` veya `Function 'greet' expects at most 2 arguments, but got 3.` gibi hata verir.
- Bir fonksiyon tek değer döndürür. Birkaç değer döndürmek için bir liste döndürüp ayır:

```bibo
import lists
fn min_max(items) {
    return [lists.min(items), lists.max(items)]
}
low, high = min_max([4, 9, 2])
print(low, high)   # 2 9
```

  `a, b = liste` kaç değişken varsa o kadar elemanı olan her listeyle çalışır (`a, b, c = [1, 2, 3]`). Sağ taraf her ifade olabilir; `a, b = [b, a]` iki değişkeni takas eder. Liste olmayan bir şeyi ya da yanlış uzunlukta bir listeyi ayırmak çalışma zamanı hatası verir.
- Yanlış sayıda argümanla çağırmak çalışma zamanı hatasıdır: `Function 'add' expects 2 arguments, but got 1.`
- Bibo 1.000 iç içe çağrıya izin verir. Daha derine inmek programı çökertmez; `RuntimeError: Maximum recursion depth exceeded. Check that your function has a base case that stops the recursion.` hatası verir.

### Kapsamlar ve closure'lar

1. Tek bir genel kapsam ve her fonksiyon çağrısı için bir yerel kapsam vardır. Bloklar (`if`, `while`) yeni kapsam oluşturmaz.
2. Bir fonksiyon, tanımlandığı kapsamdaki ve onun dışındaki tüm kapsamlardaki değişkenleri genel kapsama kadar okuyabilir.
3. Fonksiyon içindeki atama (`x = ...`) o çağrıya ait yerel bir değişken oluşturur ya da günceller. Dışarıdaki bir değişkeni asla değiştirmez. Bir fonksiyonun gövdesinde herhangi bir yerde atama yapılan isim, atama bir `if` içinde olsa ya da okunduğu satırdan sonra gelse bile, tüm çağrı boyunca yereldir.

```bibo
x = 1

fn change() {
    x = 2        # yeni ve yerel bir x
    print(x)     # 2
}

change()
print(x)         # 1
```

`show` içinde `x`'e atama yapıldığı için `x` tüm çağrı boyunca yereldir. Atama çalışmadan önce okumak hata verir:

```bibo
x = 10

fn show() {
    print(x)     # RuntimeError: Variable 'x' is not defined yet...
    x = 1
}
```

Dışarıdaki bir değeri değiştirmek için yeni değeri `return` ile döndürüp dışarıda atamak gerekir:

```bibo
count = 1

fn increased(n) {
    return n + 1
}

count = increased(count)
print(count)   # 2
```

Başka bir fonksiyonun içinde tanımlanan fonksiyon, dıştaki fonksiyonun değişkenlerini dıştaki çağrı bittikten sonra da hatırlar. Buna closure denir:

```bibo
fn make_adder(amount) {
    fn add(number) {
        return number + amount
    }
    return add
}

add_five = make_adder(5)
add_ten = make_adder(10)

print(add_five(3))   # 8
print(add_ten(3))    # 13
```

`make_adder`'ın her çağrısı kendi `amount` değerini oluşturur; bu yüzden `add_five` ve `add_ten` birbirinden bağımsızdır. Bir closure, dıştaki yerel değişkeni o değişkene atama yapıldıktan sonra okuyabilir; atamadan önce okumak aynı "not defined yet" hatasını verir. Henüz `global` ya da `nonlocal` anahtar kelimesi yok.

### Modüller ve standart kütüphane

Modül, kendi genel isimlerine sahip bir `.bibo` dosyasıdır. `import` ile yüklenir:

```bibo
import math
import text as t
from lists import sort
import random

print(math.sqrt(144))        # 12
print(math.power(2, 10))     # 1024
print(t.upper("bibo"))       # BIBO
print(sort([3, 1, 2]))       # [1, 2, 3]
print(math.pi)               # 3.141592653589793
```

- `import ad` bir modülü yükler ve `ad` değişkenine bağlar.
- `import ad as takma` başka bir isim kullanır. `import a, b` tek satırda birkaç modül yükler.
- `from ad import üye` tek bir açık üyeyi değişkene kopyalar. `from ad import üye as takma` ismini değiştirir. `from ad import *` desteklenmiyor.
- `modül.üye` bir üyeyi okur; bu bir fonksiyon ya da `math.pi` gibi bir değer olabilir. Yalnızca modüllerin üyeleri vardır: sayı üzerinde `x.y` çalışma zamanı hatası verir. Üyeye atama yapmak (`math.pi = 3`) sözdizimi hatasıdır.
- Modül bir değerdir ve türü `"module"`dür. `print(math)` ekrana `<module math>` yazar. Aynı modülü tekrar içe aktarmak aynı modülü döndürür ve dosya ikinci kez çalışmaz; böylece modülün içindeki isimler ve listeler değerlerini korur.
- `_` ile başlayan isimler özeldir. `text._lowercase` ve `from text import _lowercase` hata verir. Bu kural standart kütüphane için de geçerlidir.
- Bibo önce standart kütüphaneye (`bibo/lib/`), sonra çalıştırdığın programın klasöründe `ad.bibo` dosyasına bakar. Standart kütüphane isimleri (`files`, `json`, `lists`, `maps`, `math`, `random`, `sqlite`, `text`, `time`, `web`) ayrılmıştır; bu yüzden klasördeki bir `math.bibo` gerçek `math` modülünün yerini alamaz. Bir modül bulunamazsa hata mesajı standart kütüphane isimlerini sıralar.
- Modüller başka modülleri içe aktarabilir. Döngüsel içe aktarma yasaktır: `a`, `b`'yi içe aktarırken `b` de `a`'yı içe aktarırsa program `Circular import: a -> b -> a.` mesajıyla durur.
- Bir fonksiyonun içindeki `import`, diğer atamalar gibi o fonksiyon çağrısına özeldir. İsim dışarıda görünmez; `import` satırından önce okumak `Variable '...' is not defined yet.` hatası verir.
- Bir modülün içindeki kod hata verirse hata mesajı o modülün kendi dosyasını, satırını ve kaynak satırını gösterir.
- Modül isimleri düz isimlerdir: henüz paket ya da `import a.b` gibi noktalı isimler yoktur.
- Yerel bir modül hazır bir fonksiyonun adıyla kendi fonksiyonunu tanımlayabilir; örneğin `files` modülü `append(path, text)` ve `read(path)` tanımlar.

Standart kütüphanede on modül var (`web` ve `sqlite` aşağıdaki [Web uygulamaları](#web-uygulamaları) bölümünde):

| Modül | İçindekiler |
|---|---|
| `math` | `pi`, `e`, `abs`, `min`, `max`, `floor`, `ceil`, `round`, `sqrt`, `power`, `gcd`, `factorial`, `clamp`, `idiv` |
| `text` | `upper`, `lower`, `capitalize`, `trim_left`, `trim_right`, `trim`, `starts_with`, `ends_with`, `contains`, `index_of`, `replace`, `split`, `words`, `join`, `reverse`, `slice`, `count`, `title`, `pad_left`, `pad_right`, `lines` |
| `lists` | `sum`, `min`, `max`, `contains`, `index_of`, `reverse`, `slice`, `sort`, `unique`, `map`, `filter`, `reduce`, `zip` |
| `random` | `seed`, `random`, `randint`, `choice`, `shuffle` |
| `maps` | `keys`, `values`, `items`, `get`, `remove` |
| `files` | `read`, `write`, `append`, `exists`, `make_dir`, `list_dir`, `copy`, `remove` |
| `json` | `parse`, `stringify`, `pretty` |
| `time` | `timestamp`, `today`, `now`, `clock`, `sleep` |

`json.parse(text)` JSON metnini map, liste, sayı, metin, mantıksal değer ve null olarak okur; `json.stringify(value)` Bibo değerlerini JSON metnine çevirir; `json.stringify(value, true)` ve `json.pretty(value)` iki boşlukla girintiler. Küme ve fonksiyonlar JSON'da saklanamaz. `time.timestamp()` 1970'ten beri geçen saniyeleri ondalıklı sayı olarak verir, `time.today()` `YYYY-AA-GG` biçimindedir, `time.now()` `date`, `time`, `year`, `month`, `day`, `hour`, `minute` ve `second` alanlı bir map döndürür, `time.clock()` saniye cinsinden artan bir zamanlayıcıdır ve `time.sleep(saniye)` programı bekletir.

#### math

| Üye | Görevi |
|---|---|
| `pi`, `e` | Sabitler: 3.141592653589793 ve 2.718281828459045 |
| `abs(x)` | Mutlak değer |
| `min(a, b)`, `max(a, b)` | İki sayıdan ya da iki metinden küçük veya büyük olanı |
| `floor(x)`, `ceil(x)` | Aşağı ya da yukarı tam sayıya yuvarlar |
| `round(x)` | En yakın tam sayı; yarım kalanlar sıfırdan uzağa gider (`2.5` -> `3`, `-2.5` -> `-3`) |
| `sqrt(x)` | 0 ya da daha büyük bir sayının karekökü |
| `power(base, exp)` | `base` üssü tam sayı `exp`; negatif üs `1 / ...` verir |
| `gcd(a, b)` | İki tam sayının en büyük ortak böleni |
| `factorial(n)` | 0 ya da daha büyük tam sayı `n` için `n!` (`factorial(0)` = 1) |
| `clamp(x, low, high)` | `x` değerini `low` ile `high` aralığında tutar |
| `idiv(a, b)` | Aşağı yuvarlanan tam sayı bölmesi: `idiv(7, 2)` → `3`, `idiv(-7, 2)` → `-4`. `//` yorum başlattığı için taban bölmede bunu kullan |

```bibo
import math
print(math.sqrt(2))          # 1.414213563373095
print(math.round(2.5))       # 3
print(math.factorial(5))     # 120
print(math.clamp(15, 0, 10)) # 10
```

#### text

Tüm fonksiyonlar (aksi yazmadıkça) metin alır ve metni (ya da listeyi) değiştirmeden yeni bir metin (ya da liste) döndürür.

| Fonksiyon | Görevi |
|---|---|
| `upper(s)`, `lower(s)` | ASCII harfleri (`a-z`, `A-Z`) değiştirir; diğer karakterler olduğu gibi kalır |
| `capitalize(s)` | İlk harfi büyük yapar, gerisi olduğu gibi kalır |
| `trim_left(s)`, `trim_right(s)`, `trim(s)` | Boşluk, sekme ve satır sonlarını soldan, sağdan ya da iki taraftan siler |
| `starts_with(s, önek)`, `ends_with(s, sonek)`, `contains(s, parça)` | `true` ya da `false` |
| `index_of(s, parça)` | `parça`nın `s` içindeki ilk konumu, yoksa `-1` |
| `replace(s, eski, yeni)` | Her `eski`yi `yeni` ile değiştirir; `eski` boş olamaz |
| `split(s, ayırıcı)` | Ayırıcılar arasındaki parçaların listesi: `split("a,b,c", ",")` -> `["a", "b", "c"]`; ayırıcı boş olamaz |
| `words(s)` | Boşluk, sekme ve satır sonlarından bölünmüş kelimelerin listesi; boş parçalar atlanır |
| `join(liste, ayırıcı)` | Liste elemanlarını aralarına ayırıcı koyarak birleştirir: `join(["a", "b"], "-")` -> `"a-b"` |
| `reverse(s)` | Metnin tersten yazılışı |
| `slice(s, bas, son)` | `s` metninin `bas`tan başlayıp `son`a kadar (son dahil değil) parçası; negatif konumlar sondan sayar |
| `count(s, parça)` | `parça`nın `s` içinde kaç kez geçtiği, çakışmadan (`count("aaaa", "aa")` → `2`); `parça` boş olamaz |
| `title(s)` | Her kelimenin ilk ASCII harfini büyük, diğer ASCII harflerini küçük yapar; rakamlar kelimenin içinde kalır |
| `pad_left(s, genişlik, dolgu)`, `pad_right(s, genişlik, dolgu)` | `s` istenen genişliğe ulaşana kadar sola ya da sağa tek karakterlik `dolgu` ekler |
| `lines(s)` | `s` metnini satır sonlarından bölüp satır sonu karakterleri olmadan liste döndürür; sondaki satır sonu boş bir son satır eklemez, satır sonundan önceki `\r` silinir |

```bibo
import text
print(text.upper("Bibo"))                # BIBO
print(text.trim("  hi  "))               # hi
print(text.split("a,b,c", ","))          # ["a", "b", "c"]
print(text.join(["a", "b", "c"], " | ")) # a | b | c
print(text.count("banana", "an"))         # 2
print(text.title("hello world"))          # Hello World
print("[" + text.pad_left("7", 3, "0") + "]")  # [007]
print(text.lines("a\nb\n"))              # ["a", "b"]
```

#### lists

| Fonksiyon | Görevi |
|---|---|
| `sum(liste)` | Tüm elemanları toplar; boş liste `0` verir |
| `min(liste)`, `max(liste)` | En küçük ya da en büyük eleman; boş liste hata verir |
| `contains(liste, deger)` | `deger` listede varsa `true` |
| `index_of(liste, deger)` | İlk `deger`in konumu, listede yoksa `-1` |
| `reverse(liste)` | Elemanları ters sırada olan yeni bir liste |
| `slice(liste, bas, son)` | `bas`tan başlayıp `son`a kadar (son dahil değil) yeni bir liste; negatif konumlar sondan sayar |
| `sort(liste)` | Küçükten büyüğe sıralı yeni bir liste; asıl liste değişmez. Tüm elemanlar sayı ya da tümü metin olmalı |
| `unique(liste)` | Her değerden bir kez, ilk görüldüğü sırayla yeni bir liste |
| `map(liste, fonk)` | Her eleman için `fonk(eleman)` değerlerinden yeni bir liste |
| `filter(liste, fonk)` | `fonk(eleman)` doğru olan elemanlardan yeni bir liste |
| `reduce(liste, fonk, başlangıç)` | Elemanları soldan sağa `fonk(biriken, eleman)` ile birleştirir, `başlangıç` ile başlar |
| `zip(a, b)` | İki listeden `[a_elemanı, b_elemanı]` listeleri; kısa listenin uzunluğu kadar |

```bibo
import lists
numbers = [7, 2, 9, 2, 4]
print(lists.sum(numbers))          # 24
print(lists.sort(numbers))         # [2, 2, 4, 7, 9]
print(lists.unique(numbers))       # [7, 2, 9, 4]
print(lists.slice(numbers, 1, 3))  # [2, 9]
print(lists.slice(numbers, -2, len(numbers)))  # [2, 4]
print(numbers)                     # [7, 2, 9, 2, 4]

fn double(x) { return x * 2 }
fn add(a, b) { return a + b }
fn is_even(x) { return x % 2 == 0 }
print(lists.map([1, 2, 3], double))    # [2, 4, 6]
print(lists.filter(numbers, is_even))  # [2, 2, 4]
print(lists.reduce(numbers, add, 0))   # 24
print(lists.zip([1, 2], ["a", "b"]))   # [[1, "a"], [2, "b"]]
```

#### maps

| Fonksiyon | Görevi |
|---|---|
| `keys(map)` | Anahtarların listesi, eklenme sırasıyla |
| `values(map)` | Değerlerin listesi, eklenme sırasıyla |
| `items(map)` | `[anahtar, deger]` listelerinden oluşan liste, eklenme sırasıyla |
| `get(map, anahtar, yedek)` | `anahtar`ın değeri; anahtar yoksa `yedek` |
| `remove(map, anahtar)` | `anahtar`ı map'ten siler ve değerini döndürür; olmayan anahtar hata verir |

#### files

`files` UTF-8 metinleri okur ve yazar. Göreli yollar programı başlattığın klasöre göre hesaplanır.

| Fonksiyon | Görevi |
|---|---|
| `read(yol)` | Dosyanın tamamını metin olarak döndürür. Dosya yoksa `File 'notes.txt' was not found.` hatası verir |
| `write(yol, metin)` | Dosyayı oluşturur ya da içeriğini `metin` ile değiştirir |
| `append(yol, metin)` | Dosyanın sonuna `metin` ekler; dosya yoksa oluşturur |
| `exists(yol)` | Yol varsa `true` |
| `is_file(yol)` | Yol var olan bir dosyaysa (klasör değilse) `true` |
| `is_dir(yol)` | Yol var olan bir klasörse (dosya değilse) `true` |

```bibo
import files

files.write("notes.txt", "hello\n")
files.append("notes.txt", "world\n")
print(files.read("notes.txt"))   # hello / world
print(files.exists("notes.txt")) # true
print(files.is_file("notes.txt"), files.is_dir("notes.txt")) # true false
```

#### random

`random`, oyunlar ve testler için küçük bir sözde rastgele sayı üreticisidir. Program her çalıştığında aynı sabit durumdan başlar; `seed(n)` bu durumu yeniden kurar, yani aynı tam sayıyla `seed` çağırmak aynı diziyi verir. Bu sayılar şifreler ya da gerçek rastgelelik gerektiren şeyler için güvenli değildir.

| Fonksiyon | Görevi |
|---|---|
| `seed(n)` | Üreticiyi tam sayı `n` ile baştan başlatır |
| `random()` | 0'dan başlayıp 1'den küçük bir sayı |
| `randint(low, high)` | `low` ile `high` arasında, iki uç dahil, tam sayı |
| `choice(liste)` | Listedeki bir elemanı şansla seçer; boş liste hata verir |
| `shuffle(liste)` | Listeyi yerinde karıştırır ve döndürür |

```bibo
import random
random.seed(99)
print(random.randint(1, 6))                     # 4
print(random.choice(["math", "text", "lists"])) # lists
```

Standart kütüphane argümanlarını kontrol eder ve hataları sade bir dille anlatmak için `error()` hazır fonksiyonunu kullanır: `math.sqrt("x")` çağrısı `math.sqrt needs a number, but got string.` mesajını verir.

### Web uygulamaları

`web` artık yerel siteler ve JSON API'leri için eksiksiz bir standart kütüphane modülü. Yalnızca Bibo ve Python standart kütüphanesiyle çalışır; kurulacak paket yoktur. Tam rehber [`docs/tr/web.md`](docs/tr/web.md) dosyasında.

En iyi örnek [`examples/web/notes_site.bibo`](examples/web/notes_site.bibo): şablonlar, statik CSS/JavaScript, SQLite, oturumlar, CSRF korumalı formlar, gövde sınırı, flash mesajları, arama, düzenleme/silme, JSON API ve özel 404 ile 403 sayfaları olan tam bir not defteri sitesi:

```powershell
bibo serve examples/web/notes_site.bibo 8080
```

Sonra `http://127.0.0.1:8080/` adresini aç. Daha küçük örnekler `examples/web/hello_site.bibo` ve `examples/web/guestbook.bibo`.

En küçük uygulama hâlâ şöyle görünür:

```bibo
import web

fn home(req) {
    name = web.input(req, "name", "world")
    body = web.render("<h1>Merhaba, {{ name }}!</h1>", {"name": name})
    return web.html(web.page("Ana Sayfa", body))
}

fn greet(req) {
    return web.json({"mesaj": "Merhaba, " + web.input(req, "name", "world") + "!"})
}

app = web.app({
    "GET /": home,
    "GET /greet": greet,
    "GET /users/{name}": home
})

web.serve(app, 8080)
```

| Alan | Fonksiyonlar |
|---|---|
| Rotalar | `web.app`, `web.route`, `web.mount`, `web.static`, `{name}` parametreleri, `{path...}` jokeri |
| İstekler | `web.input`, `web.upload`, `web.upload_text`, `web.save_upload`; `req` içinde `method`, `path`, `url`, `query`, `params`, `headers`, `cookies`, `body`, `form`, `json`, `files`, `client`, `session` |
| Yanıtlar | `web.html`, `web.text`, `web.json`, `web.redirect`, `web.cookie`, `web.delete_cookie` |
| Şablonlar | `web.set_templates`, `web.render`, `web.render_file`, `web.page`; `{% if %}`, `{% else %}` içeren `{% for %}`, `{% include %}`, `{% extends %}` / `{% block %}`, filtreler |
| Oturumlar | `web.sessions`, `web.flash`, `web.flashes`; imzalı çerez kimliği, JSON oturum dosyaları |
| Güvenlik | `web.max_body_size`, `web.csrf_token`, `web.csrf_field`, `web.check_csrf`, `web.password_hash`, `web.verify_password` |
| Ara katman ve hatalar | `web.before`, `web.after`, `web.on_error`, `web.log_requests` |
| Sunucu ve test | `web.serve`, `web.handle` |
| İstemci | `web.fetch`, `web.get`, `web.post` |

Şablonlar Bibo'nun güvenli tarzı: `{{ value }}` varsayılan olarak HTML kaçışından geçer, `{{ value | raw }}` kaçışı kapatır, düzenler `{% extends %}` ve `{% block %}` kullanır:

```html
{% extends "base.html" %}
{% block content %}
<h1>{{ title }}</h1>
{% for note in notes %}
    <article><a href="/notes/{{ note.id }}">{{ note.title }}</a></article>
{% else %}
    <p>Henüz not yok.</p>
{% endfor %}
{% endblock %}
```

Güvenlik yardımcıları küçük ve isteğe bağlıdır. `web.max_body_size(app, 100000)` gövde ve yüklemeleri sınırlar (varsayılan 2 MB; `0` ya da `null` sınırı kapatır) ve büyük isteklere `413` yanıtı verir. `web.csrf_field(req)` forma gizli token ekler, `web.check_csrf(req)` tokenı formdan, JSON gövdesinden ya da `X-CSRF-Token` başlığından denetler; ikisi de `web.sessions(app)` ister. `web.password_hash(password)` ve `web.verify_password(password, stored)` şifreleri PBKDF2-HMAC-SHA256 ve rastgele tuzla saklar ve denetler.

```bibo
fn kaydet(req) {
    if not web.check_csrf(req) {
        return web.text("Formun süresi dolmuş.", 403)
    }
    return web.redirect("/")
}
```

`sqlite` modülü web uygulamalarına bağımlılıksız gerçek veri deposu verir:

```bibo
import sqlite
db = sqlite.open("notes.db")
sqlite.execute(db, "CREATE TABLE IF NOT EXISTS notes (id INTEGER PRIMARY KEY, title TEXT)")
sqlite.execute(db, "INSERT INTO notes (title) VALUES (?)", ["Merhaba"])
print(sqlite.query(db, "SELECT id, title FROM notes"))   # [{"id": 1, "title": "Merhaba"}]
sqlite.close(db)
```

Bibo'nun web tarzı Python çerçevelerinden bilerek farklı: sınıf ve dekoratör yok, yalnızca rota map'leri ve sıradan fonksiyonlar var. Handler içindeki hatalar sunucuyu durdurmaz, `500` yanıtına döner. Sunucu tek iş parçacıklıdır; öğrenme, yerel araçlar ve prototipler içindir, üretim için değildir. Python ile yan yana karşılaştırma için [`docs/tr/karsilastirma.md`](docs/tr/karsilastirma.md) ve [`docs/comparisons.md`](docs/comparisons.md) sayfalarına bak.

### Hazır fonksiyonlar

| Fonksiyon | Görevi | Örnek |
|---|---|---|
| `print(...)` | Değerleri aralarında boşlukla yazdırır, sonra satır sonuna geçer | `print("x =", 5)` |
| `input(prompt?)` | Kullanıcıdan bir satır okur, metin olarak döndürür | `name = input("Name: ")` |
| `len(metin_liste_map_veya_kume)` | Metnin karakter sayısı, listenin eleman sayısı, map'in anahtar sayısı ya da kümenin eleman sayısı | `len("Bibo")` -> `4`, `len([1, 2])` -> `2`, `len({1, 2, 2})` -> `2` |
| `type(value)` | Tür adı: `"number"`, `"string"`, `"bool"`, `"null"`, `"list"`, `"map"`, `"set"`, `"function"`, `"module"` | `type(3)` -> `"number"`, `type(set())` -> `"set"` |
| `str(value)` | Değeri metne çevirir | `str(42)` -> `"42"` |
| `num(value)` | Metni (ya da sayıyı) sayıya çevirir | `num("3.14")` -> `3.14` |
| `is_number(value)` | Değer sayıysa ya da `num`'un kabul ettiği bir metinse `true` | `is_number("3.5")` -> `true`, `is_number("abc")` -> `false` |
| `append(liste, deger)` | Listenin sonuna değer ekler (listeyi değiştirir) | `append(items, 4)` |
| `pop(liste)` | Listenin son elemanını çıkarır ve döndürür | `last = pop(items)` |
| `set()` / `set(liste_veya_metin_veya_kume)` | Boş küme ya da verilen değerlerden yeni bir küme | `set()`, `set([1, 2, 2])` |
| `add(kume, deger)` | Kümeye değer ekler (kümeyi değiştirir) | `add(etiketler, "yeni")` |
| `remove(kume, deger)` / `discard(kume, deger)` | Değeri çıkarır; `remove` değer yoksa hata verir, `discard` vermez | `remove(etiketler, "eski")` |
| `range(stop)` / `range(start, stop)` / `range(start, stop, step)` | Sayı listesi döndürür. Bir `for` döngüsünün içinde `range(...)` tembel gezilir | `range(1, 4)` -> `[1, 2, 3]` |
| `error(mesaj)` | Programı durdurur ve `mesaj`ı çalışma zamanı hatası olarak gösterir | `error("Not allowed")` |
| `exit(kod?)` | Programı verilen çıkış koduyla hemen durdurur (varsayılan 0). `try` / `catch` bunu yakalamaz | `exit(1)` |

`error(mesaj)` standart kütüphanenin hatalı argümanları bildirme şeklidir. Kendi fonksiyonlarında da çağırabilirsin; örneğin `if age < 0 { error("Age cannot be negative.") }` programı bu cümleyle, dosya, satır ve `^` işaretçisiyle durdurur.

`args`, betik adından sonra yazılan komut satırı argümanlarının metin listesidir. `bibo greet.bibo Sam 18` için `args == ["Sam", "18"]` olur. Argüman verilmezse ve REPL'de boş listedir.

### Etkileşimli kabuk (REPL)

`bibo` komutunu (ya da kaynak klasörde `python -m bibo` komutunu) argümansız çalıştırınca REPL açılır. Yazdığın her satırı hemen çalıştırır ve ifadelerin sonucunu ekrana yazar:

```text
Bibo 1.1.0 - interactive shell
Press Ctrl+D (on Windows: Ctrl+Z, then Enter) to exit.
Try: print("Hello!")   or   2 + 3 * 4   or   import math
Tip: blocks use { }, indentation is free, and a line ending in an
     operator such as + or = continues on the next line.
bibo> numbers = [3, 1, 2]
bibo> append(numbers, 5)
bibo> numbers[0]
3
bibo> 1 +
  ... 2 * 3
7
bibo> x =
  ... 0
bibo> if x { print("full") } elif [] { print("empty") } else { print("other") }
other
bibo> for n in [1, 2] {
  ...     print(n * 10)
  ... }
10
20
bibo> fn add(a, b) {
  ...     return a + b
  ... }
bibo> add(3, "!")   # + joins text when either side is a string
"3!"
bibo> import math
bibo> math.floor(2.9)
2
bibo>
```

REPL, `(`, `[` ya da `{` kapanmamışken ve satır bir işlemle (`+`, `**`, `+=` gibi), `and`, `or`, `not`, `in`, `else` ya da `elif` ile bittiğinde `... ` istemiyle okumaya devam eder. `elif` ile biten satırın koşulu sonraki satırda yazılabilir. REPL'in yapamadığı tek şey, çalışması bitmiş bir `if` bloğundan sonra yeni satırda `elif` ya da `else` yazmak, ya da bitmiş bir `try` bloğundan sonra yeni satırda `catch` başlatmaktır. `} else {` ya da `} catch err {` kısmını kapanış satırına yaz ya da yazarken parantezi açık tut. REPL'de `exit()` kabuktan çıkar ve çıkış kodunu döndürür.

### Hata mesajları

```text
SyntaxError: Single '=' is for assignment. Use '==' to compare values. (example.bibo, line 3, column 8)
  3 | if age = 18 {
    |        ^
```

```text
RuntimeError: Division by zero is not allowed. (example.bibo, line 2, column 10)
  2 | print(10 / 0)
    |          ^
```

```text
RuntimeError: Function 'add' expects 2 arguments, but got 1. (example.bibo, line 9, column 1)
  9 | add(1)
    | ^
```

```text
RuntimeError: List index 5 is out of range for a list of length 2. (example.bibo, line 4, column 14)
  4 | print(numbers[5])
    |              ^
```

```text
RuntimeError: '+' cannot combine a list and a number. Use two numbers, two lists, or a string to join values as text. (example.bibo, line 1, column 11)
  1 | print([1] + 1)
    |           ^
```

```text
RuntimeError: Module 'nope' was not found. Use a standard library module (files, lists, maps, math, random, text) or put nope.bibo in the program folder. (example.bibo, line 1, column 1)
  1 | import nope
    | ^
```

Hata içe aktarılan bir modülün içinde olursa dosya, satır ve kaynak satırı o modüle ait olur:

```text
RuntimeError: math.sqrt needs a number that is 0 or more, but got -1. (...\bibo\lib\math.bibo, line 90, column 9)
  90 |         error("math.sqrt needs a number that is 0 or more, but got " + x + ".")
     |         ^
```

Hata bir fonksiyonun içinde oluştuysa, oraya gelen çağrılar da alt alta yazılır:

```text
RuntimeError: Division by zero is not allowed. (demo.bibo, line 2, column 12)
  2 |     return x / 0
    |            ^
  called from line 5, in run
  called from line 7, in main
```

Bir değişken, fonksiyon ya da modül üyesi adında yazım hatası varsa mesaj en yakın adı önerir: `Variable 'totl' is not defined. Create it first with 'totl = ...'. Did you mean 'total'?`

`try` / `catch`, çalışma zamanı hatasını yakalar ve mesajı `catch` değişkenine metin olarak verir:

```bibo
try {
    print(10 / 0)
} catch err {
    print(err)        # Division by zero is not allowed.
}
```

Hata mesajları dilin hedef kitlesi uluslararası olduğu için İngilizcedir.

### Bilinen sınırlar (v1.0.0)

- Editör desteği şimdilik yalnızca VS Code eklentisiyle var; diğer editörlerde `.bibo` dosyaları düz metin görünür.
- Tuple yok. Kümeler var (`{1, 2}`, `set()`); map'ler her zaman metin anahtarı kullanır ve `maps.items` `[anahtar, deger]` listeleri döndürür.
- Liste ve metin metotları yok (`"abc".upper()` çalışmaz). Bunun yerine standart kütüphane fonksiyonlarını ve modülleri kullan.
- Dilimler `bas:son:adim` biçimini destekler; dilime atama (`items[1:2] = [9]`) ve map dilimleme desteklenmiyor.
- Bibo `//` işaretini yorum için kullanır; `7 // 2` bir yorumdur, taban bölme değildir. `math.idiv(7, 2)` kullan.
- `**` negatif bir sayının ondalıklı kuvvetinde hata verir (`(-1) ** 0.5`).
- `try` / `catch` yalnızca çalışma zamanı hatalarını yakalar, hatayı mesaj metni olarak verir (hata nesnesi ya da alanları yoktur); `finally` vardır (`catch` olmadan da kullanılabilir), `raise` yoktur (yeni hata için `error()` kullan). Programın kendi sözdizimi hataları yakalanmaz; içe aktarılan bir modülün sözdizimi hatası yakalanır.
- `range` yalnızca doğrudan bir `for` döngüsünün içinde tembeldir. `numbers = range(1000000)` yine gerçek bir liste oluşturur; saklanan çok büyük aralıklar bellek kullanır.
- Anahtar kelimeli argüman, isimsiz fonksiyon (`fn(x) { ... }`) ya da lambda yoktur.
- Varsayılan parametre değerleri tanım anında bir kez hesaplanır. Varsayılan olarak kullanılan liste ya da map tüm çağrılar tarafından paylaşılır (Python'daki gibi).
- `global` veya `nonlocal` yok: bir fonksiyon dıştaki değişkene atama yapamaz. Yeni değeri `return` ile döndür. Fonksiyon içinde atanan bir isim tüm çağrı boyunca yereldir; bu yüzden yerel değişkeni atadıktan sonra oku.
- Sınıf ya da nesne yoktur. Üyesi olan tek değer modüllerdir; yalnızca liste, metin ve map'ler indekslenebilir.
- Paket, noktalı modül adı (`import a.b`) ya da `from x import *` yok. Döngüsel içe aktarma yasak.
- Standart kütüphane isimleri (`files`, `json`, `lists`, `maps`, `math`, `random`, `sqlite`, `text`, `time`, `web`) ayrılmıştır; aynı adlı bir yerel dosya bunların yerini alamaz.
- İçe aktarılan modül dosyaları yalnızca standart kütüphanede ve çalışan programın klasöründe aranır.
- `files` yalnızca UTF-8 metin okur ve yazar, ikili veri yazmaz. Göreli yollar betiğin klasörüne değil, programı başlattığın klasöre göredir.
- REPL, bitmiş bir bloğun ardından yeni satırda `elif` ya da `else` kabul etmez; bir `try` bloğundan sonra ise sonraki satırda `catch` ya da `finally` bekler.
- Atama bir deyimdir: `x = y = 1` çalışmaz ve `=` ifade içinde kullanılamaz.
- Sayılarda ondalık ayırıcı noktadır: `3,14` değil `3.14`.
- Özyineleme korumalıdır; sonsuz özyineleme temiz bir hata verir. İki motor da 1.000 iç içe çağrıda durur ve aynı Bibo hatasını bildirir.
- `python -m bibo` yedeği Python'un `runpy` başlangıç yükünü ekler; en hızlı başlangıç için `bibo` / `bibo.cmd` ya da `python -S bibo/launcher.py` kullan.
- Hızlı arka uç yalnızca program çalıştırmada ve `run()` çağrısında varsayılandır. Etkileşimli REPL hâlâ referans VM'i kullanır.
- `web` modülü tek iş parçacıklı yerel bir geliştirme sunucusudur. HTTPS, WSGI/ASGI, ters vekil desteği ve süreç yöneticisi yoktur. Herkese açık site için üretim çerçevesi ve sunucusu kullan.
- Web oturumları var; `web.password_hash` / `web.verify_password` ve CSRF yardımcıları şifre saklama ile formları korumayı kapsar, ancak kullanıcı hesabı sistemi, hız sınırlama ve yönetim paneli yoktur. Oturumlar bir klasörde JSON dosyaları kullanır; varsayılan sırrı değiştir ve klasörü gizli tut.
- Şablonlar bilerek küçüktür: özel filtre, makro, bloklarda `super` ve rastgele fonksiyon çağrısı yoktur. `{% for %}` boş döngüler için `{% else %}` dalını destekler.
- Yüklenen dosyalar belleğe okunur; `web.max_body_size` gövde ve yüklemeleri sınırlar (varsayılan 2 MB; sınırı kapatmak için `0` ya da `null` ver), virüs taraması yoktur. Tek veritabanı modülü SQLite'tır; ORM veya migration sistemi yoktur.
- `web.fetch` yönlendirmeleri izler ve son yanıtı döndürür; çerez, vekil sunucu veya akış desteği yoktur. Basit HTTP istekleri ve öğrenme içindir, tam bir HTTP istemcisi değildir.
- `files` yalnızca UTF-8 metin okur ve yazar, ikili veri yazmaz. Yüklenen baytlar için yükleme yardımcılarını, yapılandırılmış veri için SQLite'ı kullan.

## Örnekler

Her örneğin tam kodu ve gerçek çıktısı [`docs/tr/examples.md`](docs/tr/examples.md) sayfasında.

| Dosya | Gösterdikleri |
|---|---|
| [`examples/hello.bibo`](examples/hello.bibo) | Değişkenler, metinler ve `print` |
| [`examples/factorial.bibo`](examples/factorial.bibo) | 5! = 120 hesaplayan bir `while` döngüsü |
| [`examples/even_or_odd.bibo`](examples/even_or_odd.bibo) | `input`, `num`, `%` ve `if` / `else` |
| [`examples/star_triangle.bibo`](examples/star_triangle.bibo) | İç içe döngüler ve metin oluşturma |
| [`examples/sum_1_to_10.bibo`](examples/sum_1_to_10.bibo) | Toplayıcı deseni, 1'den 10'a toplam |
| [`examples/fizzbuzz.bibo`](examples/fizzbuzz.bibo) | Klasik FizzBuzz ve `else if` zinciri |
| [`examples/functions.bibo`](examples/functions.bibo) | Fonksiyon tanımlama, `return`, fonksiyonu argüman olarak verme |
| [`examples/recursion.bibo`](examples/recursion.bibo) | Özyinelemeli faktöriyel ve Fibonacci |
| [`examples/closures.bibo`](examples/closures.bibo) | Closure döndüren bir fonksiyon |
| [`examples/break_continue.bibo`](examples/break_continue.bibo) | Döngüde `break` ve `continue` |
| [`examples/lists.bibo`](examples/lists.bibo) | Liste oluşturma, indeksleme, `append` ve `pop` |
| [`examples/for_loop.bibo`](examples/for_loop.bibo) | `break` ve `continue` içeren bir `for` döngüsü |
| [`examples/times_table.bibo`](examples/times_table.bibo) | `for` ve `range`: 7'ler tablosunu yazdırır |
| [`examples/todo_list.bibo`](examples/todo_list.bibo) | `input`, liste ve `for` ile etkileşimli yapılacaklar listesi |
| [`examples/string_loop.bibo`](examples/string_loop.bibo) | Metin üzerinde döngü ve metin indeksleme |
| [`examples/flexible_syntax.bibo`](examples/flexible_syntax.bibo) | `#` yorumları, serbest girinti, `elif`, satır devamı ve doğruluk değerleri |
| [`examples/repeat_and_join.bibo`](examples/repeat_and_join.bibo) | `*` ile metin ve liste tekrarı, `+` ile değer birleştirme |
| [`examples/modules.bibo`](examples/modules.bibo) | `math`, `text`, `lists` ve `random` standart kütüphane modüllerini kullanma |
| [`examples/word_stats.bibo`](examples/word_stats.bibo) | `text` ile kelime sayma, en uzun kelimeyi bulma ve metni ters çevirme |
| [`examples/guess_number.bibo`](examples/guess_number.bibo) | `random`, `input` ve `while` ile sayı tahmin oyunu |
| [`examples/maps.bibo`](examples/maps.bibo) | Map'ler, `maps.keys/values`, f-string'ler ve anahtarları sıralama |
| [`examples/word_frequency.bibo`](examples/word_frequency.bibo) | Map ile kelime sayma ve anahtarları sırayla yazdırma |
| [`examples/try_catch.bibo`](examples/try_catch.bibo) | `try` / `catch` ile sıfıra bölme hatasını yakalama |

Web örnekleri `examples/web/` klasöründe kendi şablonları, statik dosyaları ve veritabanı kurulumuyla durur:

- [`examples/web/notes_site.bibo`](examples/web/notes_site.bibo): şablonlar, statik CSS/JS, SQLite, oturumlar, flash mesajları, arama, düzenleme/silme, JSON API ve özel 404 sayfası olan tam not defteri sitesi
- [`examples/web/hello_site.bibo`](examples/web/hello_site.bibo): küçük HTML sayfası ve JSON API
- [`examples/web/guestbook.bibo`](examples/web/guestbook.bibo): dosya tabanlı defter

```bash
bibo serve examples/web/notes_site.bibo 8080
```

## Performans

[`tools/benchmarks/run_benchmarks.py`](tools/benchmarks/run_benchmarks.py) aynı programları Bibo ve CPython ile yeni süreçlerde çalıştırır. Aşağıdaki sonuçlar v1.0.0 ölçümleridir; Windows'ta Python 3.11.6 ile alındı: en iyi süreler, süreç başlangıcı dahil. Hızlı arka uç için 2 ısınma turuyla 9, referans VM için 1 ısınma turuyla 5 ölçüm yapıldı; medyan ve MAD değerleri [`tools/benchmarks/results/`](tools/benchmarks/results/) klasöründe (`v1.0.0-python.json` ve `v1.0.0-vm.json`; v0.10.0 ve baseline dosyaları tarih için duruyor). Hızlı arka uç satırları `bibo` launcher'ını kullanır (`python -S bibo/launcher.py`, `bibo.cmd` ile aynı giriş noktası); `python -m bibo` başlangıç satırı yedek komut için referanstır. v0.6.0 sütunu v0.7.0 öncesi referans VM'dir.

| Benchmark | v0.6.0 VM | güncel VM | güncel hızlı arka uç | CPython 3.11 | Hızlı / CPython |
|---|---|---|---|---|---|
| Özyinelemeli `fib(25)` (242.785 çağrı) | 1,644 sn | 1,205 sn | 0,086 sn | 0,077 sn | 1,1 kat yavaş |
| `while` döngüsü, 200.000 tur | 1,092 sn | 0,892 sn | 0,074 sn | 0,088 sn | 0,8 kat (daha hızlı) |
| Fonksiyon içindeki `while` döngüsü (yereller) | 1,391 sn | 0,936 sn | 0,075 sn | 0,074 sn | 1,0 kat (başa baş) |
| `range(200000)` üzerinde `for` | 1,244 sn | 0,827 sn | 0,065 sn | 0,076 sn | 0,9 kat (daha hızlı) |
| 100.000 closure çağrısı | 3,831 sn | 2,869 sn | 0,081 sn | 0,080 sn | 1,0 kat (başa baş) |
| 8.000 karakterlik metin oluşturma | 0,243 sn | 0,157 sn | 0,058 sn | 0,058 sn | 1,0 kat (başa baş) |
| Map doldurma ve okuma, 50.000 anahtar | 1,886 sn | 1,180 sn | 0,103 sn | 0,102 sn | 1,0 kat (başa baş) |
| Boş program (başlangıç, launcher) | 0,187 sn | 0,139 sn | 0,055 sn | 0,057 sn | 1,0 kat (başa baş) |
| Boş program (başlangıç, `python -m bibo`, referans) | 0,187 sn | 0,158 sn | 0,094 sn | 0,057 sn | 1,6 kat yavaş |

v0.6.0'a göre hızlı arka uç `fib(25)` testinde 19,1 kat, genel döngüde 14,8 kat, yerel döngüde 18,5 kat, `for`/`range` döngüsünde 19,1 kat, closure'larda 47,3 kat, metin oluşturmada 4,2 kat, map işlemlerinde 18,3 kat ve launcher başlangıcında 3,4 kat daha hızlı. v0.10.0 çalışmasının ilk ölçümlerine göre (`v0.10.0-baseline-python.json`) `fib(25)` 0,242 sn'den 0,086 sn'ye, genel döngü 0,209 sn'den 0,074 sn'ye, yerel döngü 0,186 sn'den 0,075 sn'ye, `for`/`range` döngüsü 0,155 sn'den 0,065 sn'ye, closure'lar 0,330 sn'den 0,081 sn'ye, metin oluşturma 0,136 sn'den 0,058 sn'ye, map işlemleri 0,328 sn'den 0,103 sn'ye ve launcher başlangıcı 0,125 sn'den 0,055 sn'ye indi. Launcher ile CPython'a olan fark artık 0,8-1,1 kat (v0.10.0 çalışmasının başında 1,9-3,6 kattı, v0.10.0'da 1,3-1,7 kat). v1.0 hedeflerinin hepsi tuttu: her hesaplama benchmark'ı en fazla 1,5 kat, launcher başlangıcı en fazla 1,3 kat. `python -m bibo` yedeği önce Python'un `runpy` yükünü taşır ve başlangıçta 0,094 sn (1,6 kat) kalır; ayrı bir referans satırı olarak raporlanır ve çalışmaya devam eder.

Hız nasıl elde edildi:

- Hızlı arka uç AST'yi okunabilir Python kaynağına çevirir (`--emit-python` bunu gösterir). Bibo fonksiyonları Bibo adını, parametrelerini ve argüman sayısını öznitelik olarak taşıyan düz Python fonksiyonlarıdır; üretilen çağrılar doğrudan onlara gider. Yanlış argüman sayısından doğan `TypeError`, Bibo'nun hata mesajı için ortak çağrı yardımcısına düşer. Hiçbir iç içe fonksiyonun okumadığı üst düzey değişkenler Python yereli olarak derlenir (global'lerden çok daha hızlıdır) ve sonunda modül ad alanına yayımlanır. Küçük bir statik analiz, her zaman `int`, `str`, `list`, `dict` veya sabit boyutlu bir int listesi tutan yerelleri bulur; bunların `+`, `-`, `*` ve karşılaştırmaları düz Python işlemlerini kullanır; geri kalan her şey korumalı `type(x) is int` hızlı yolunu ve ortak runtime yardımcısını korur.
- Üst düzey öz-yinelemeli fonksiyonlarda çağrılar yalnızca özyineleme derinliği korumasıyla üretilen fonksiyona doğrudan gider; diğer Bibo fonksiyonu çağrıları hedefin Python fonksiyonu olduğunu kontrol edip doğrudan çağırır, hazır fonksiyonlar, fonksiyon olmayanlar ve yanlış argüman sayıları için yardımcıya düşer. Kendini çağıran veya döngü içeren fonksiyonlar saf tam sayı ikizi kazanır: genel gövde her argümanın tam sayı olduğunu kontrol edip çağrıyı ikize verir; ikiz düz Python aritmetiği kullanır ve çağrı derinliğini parametre olarak taşır, böylece sınır ve hata izi VM ile aynı kalır. Aynı deyimdeki self-çağrılar bir derinlik kontrolünü paylaşır (`fib(n - 1) + fib(n - 2)` gibi) ve bilinen bir fabrikanın döndürdüğü yaprak fonksiyonu tutan üst düzey değişken onu doğrudan çağırır; koşullu yollar, yeniden atama ve yanlış argüman sayıları genel kontrolleri ve birebir hata satırı, sütunu ve izini korur.
- Gövdesinde atanmayan bir yerel değişkeni okuyan (ve `and`/`or`/`not` içermeyen) bir `while` koşulunda `type(x) is int` kontrolü döngüden önce bir kez hesaplanır ve her turda aynı boolean kullanılır.
- Sabit liste indeksleri (`state[0]`) satır içi hızlı yol kullanır. Harfi yeterince uzun olan ve dışarı sızmayan, boyutu değişmeyen bir liste int öğelerini hiç sınır kontrolü olmadan korur (closure sayacındaki `state[0] = state[0] + 1`). Tipi bilinen map'ler metin anahtarlarla doğrudan yazar ve özel bir işaretçiyle `dict.get` kullanarak okur; eksik veya geçersiz anahtarlar ortak yardımcıya düşer. `+` için `int` + `int`, `str` + `str`, `str` + `int` ve `int` + `str` hızlı yolları vardır; `bibo/runtime.py` içindeki yardımcılar da map anahtarları ve indeksler için hızlı yollar kazandı.
- `bibo/vm.py` içindeki referans VM v0.7.0 çalışmasını korur (karşılaştırma ve atlamayı birleştiren komutlar, gömülü tam sayı yolları, önceden hesaplanan fonksiyon argüman sayısı, yaprak fonksiyonlarda `Frame` ayırmama) ve iyileştirilen ortak yardımcıları kullanır; bytecode komut tabloları artık yalnızca VM'de olduğu için hızlı arka uç bytecode modülünü içe aktarmıyor.
- Başlangıç, `bibo/__init__.py` içindeki tembel içe aktarmalarla, `dataclasses` yerine düz yuvalı AST ve token sınıflarıyla, `enum.Enum` yerine hafif bir `TokenType` ile, varsayılan yolda `types` ve `keyword` içe aktarması olmadan, `pathlib`, `re`, `typing`, `difflib` ve `__future__` modüllerini başlangıç yolundan uzak tutarak, `runtime.py` ve `pybackend.py` içinde `__future__` yerine tırnaklı tip notları kullanarak, üretilen adlarda düz ASCII öneki kullanarak (CPython derlerken `unicodedata` yüklemez), CLI kaynak dosyaları UTF-8 BOM kodekini yüklemeden bayt olarak okuyarak ve CLI'deki `pathlib` içe aktarmasını yalnızca test komutuna taşıyarak kısaltıldı. v1.0 launcher'ı (`bibo/launcher.py`) CLI'yi `python -S` ile ve `runpy` olmadan çalıştırır; `bibo.cmd` böylece CPython'un 0,057 sn'sine karşı 0,055 sn'de açılır. `python -m bibo` yedeği, Python'un `runpy` modülü önce `importlib.util`, `contextlib` ve arkadaşlarını yüklediği için 0,094 sn'de kalır.

[`tools/benchmarks/README.md`](tools/benchmarks/README.md) içindeki sayılar derleyici, bir arka uç ya da standart kütüphane değiştiğinde yeniden ölçülür.

## Proje Yapısı

```text
Bibo/
├── bibo/                # dilin motoru
│   ├── launcher.py      # bibo.cmd'nin kullandığı hızlı launcher (python -S, runpy yok)
│   ├── *.py             # lexer, parser, derleyici, bytecode, VM, hızlı arka uç, web/sqlite yardımcıları, REPL
│   └── lib/             # Bibo ile yazılmış standart kütüphane (10 modül)
├── docs/
│   ├── web.md           # web modülü rehberi (İngilizce)
│   ├── website.md       # Bibo ile üretilen site ve yeni sürüm ekleme (İngilizce)
│   ├── examples.md      # her örnek, kodu ve çıktısıyla (İngilizce)
│   ├── comparisons.md   # hız ve kolaylık karşılaştırma merkezi (İngilizce)
│   ├── comparisons/     # çalıştırılabilir Bibo ve Python karşılaştırma uygulamaları + ease.md
│   ├── website/         # Bibo'nun kendisiyle üretilen proje sitesi (site.bibo, templates/, assets/, previews/)
│   ├── github/          # repo ayarları, sürüm notları ve gönderi taslakları (İngilizce)
│   └── tr/              # Türkçe anlatımlar (başlangıç, test, örnekler, web, karşılaştırma)
├── examples/            # hazır örnek programlar (examples/web/ web uygulamaları)
├── tests/               # otomatik testler: test_bibo.py, test_v06.py - test_v12.py, test_website.py
├── tools/
│   ├── benchmarks/      # hız karşılaştırmaları, programlar ve JSON sonuçları
│   ├── installer/       # BiboSetup.cs (Windows kurulum kaynağı)
│   ├── vscode/          # VS Code eklentisinin kaynağı
│   ├── self_check.py    # tek komutla kontrol aracı
│   ├── profile_bibo.py  # iki arka uç için aşama süreleri ve cProfile
│   ├── build_vscode_extension.py # dist/bibo-0.6.0.vsix dosyasını üretir
│   ├── build_installer.py # dist/BiboSetup.exe dosyasını (ve vsix'i) üretir
│   └── test_vscode_extension.js # eklenti kontrolleri (Node.js)
├── first_program.bibo   # yeni başlayanlar için ilk program
├── bibo.cmd             # Windows başlatıcı (her klasörden çalışır)
├── pyproject.toml       # pip paketleme ve bibo komutu
├── CHANGELOG.md         # sürümlerde nelerin değiştiği
├── README.md            # İngilizce dokümantasyon
├── README.tr.md         # bu dosya (Türkçe)
├── LICENSE              # MIT
└── .github/
    └── workflows/
        ├── ci.yml       # GitHub Actions: testler ve eklenti kontrolleri
        └── pages.yml    # siteyi Bibo ile derler ve GitHub Pages'e gönderir
```

## Bibo nasıl çalışır?

Kaynak kod şu aşamalardan geçer:

```text
dosya.bibo -> [Lexer] -> token'lar -> [Parser] -> AST
    AST -> [Compiler] -> bytecode -> [VM] -> çıktı                   (referans, --vm)
    AST -> [PythonCodeGen] -> Python kaynağı -> [CPython] -> çıktı   (hızlı, varsayılan)
```

1. Lexer (`lexer.py`) metni token'lara böler: sayılar, metinler, isimler, işleçler, anahtar kelimeler ve satır sonları. `age = 18` → `IDENT("age")`, `OP("=")`, `NUMBER(18)`, `NEWLINE`. `#` ve `//` işaretlerini yorum sayar; `( )` ve `[ ]` içindeki satır sonlarını atlar.
2. Parser (`parser.py`) token'lardan bir ağaç (AST) kurar; dilin grameri dosyanın en başında yazılı. Her düğüm bir işi temsil eder: değer atamak, fonksiyon tanımlamak, döngü çalıştırmak, modül içe aktarmak ya da `.` ile üye okumak gibi.
3. `runtime.py` iki motorun paylaştığı değerleri ve kuralları tutar: Bibo fonksiyonları, hazır fonksiyonlar, Bibo'nun rahat işlem kuralları (sayı ile metni toplamak metne çevirir, `==` asla `true` ile `1`i eşit saymaz), indeksleme, dilimleme, map'ler, hata mesajları ve çağrı yardımcıları.
4. Referans yol AST'yi `Code` nesnelerine (`compiler.py`, `bytecode.py`) çevirir: her komut için `(opcode, argüman)` çiftlerinden oluşan düz bir liste ve her komutun kaynak satırı ile sütunu. Hangi isimlerin yerel olduğuna derleme sırasında karar verir, yerellere yuva numarası verir ve closure'lar için dıştaki yerelleri çerçevelerde saklar. Bir peephole adımı `total = total + i` ve karşılaştırma-artlama gibi sık kalıpları birleşik komutlarla değiştirir. VM (`vm.py`) bytecode'u bir operand yığınıyla çalıştırır, Bibo'nun çağrı yığınını bir Python listesinde tutar ve `try` / `catch` ile özyineleme sınırını uygular. Anlamsal referans ve `--vm` yedeği budur.
5. Hızlı yol (`pybackend.py`) aynı AST'yi gezip Python kaynağı yazar. Bibo fonksiyonları Python fonksiyonlarına, Bibo yerelleri Python yerellerine, closure'lar Python closure'larına dönüşür; genel isimler modül genel isimleri olarak kalır. Üretilen her satırın bir kaynak haritası kaydı vardır. Bibo işlemleri `runtime.py` yardımcılarını çağırır; sade tam sayı işlemleri ve tam argüman sayılı Bibo çağrıları korumalı satır içi hızlı yollar kullanır. Python `NameError`, `UnboundLocalError` ya da `RecursionError` fırlattığında motor kaynak haritasıyla bunu VM'in üreteceği aynı `BiboRuntimeError` mesajına, satırına, sütununa, çağrı zincirine ve modül kaynağına çevirir.
6. Modüller ilk `import` sırasında hangi motor etkinse onun tarafından yüklenir. İkisi de önce `bibo/lib/` klasörüne, sonra program dosyasının yanına bakar; modülü derler, kendi genel isimlerinde bir kez çalıştırır ve bir `Module` nesnesini önbellekte tutar. Modül fonksiyonları modülün genel isimlerine bağlı kalır; `random` modülünün çağrılar arasında durumunu hatırlaması böyle olur. `bibo/lib/` Bibo ile yazılmıştır ve senin programlarınla aynı motorlarda çalışır.
7. `web` standart kütüphane modülü (`bibo/lib/web.bibo`) aynı modül sistemini kullanır. Rotalar, statik kayıt, `web.input`, oturum bağlantısı, flash mesajları, ara katmanlar, yanıtlar, hata yönetimi ve dispatch Bibo ile yazılmıştır. Düşük seviyeli HTTP ayrıştırma, multipart yükleme, çerezler, imzalı oturum dosyaları, statik dosya okuma, yerel sunucu ve istemci yardımcıları `bibo/websupport.py` içindedir; güvenli şablon ayrıştırıcı ve değerlendirici `bibo/webtemplate.py` dosyasındadır. İkisi de yalnızca bir program `web` modülünü içe aktardığında yüklenir. `sqlite` modülü (`bibo/lib/sqlite.bibo` ve `bibo/sqlitemodule.py`) da aynı şekilde Python'un yerleşik `sqlite3` modülünü sarar.

Bir şey ters giderse lexer, parser ya da motor bir `BiboSyntaxError` veya `BiboRuntimeError` fırlatır. `errors.py` bunu dosya, satır, sütun, kaynak satırı ve hatalı karakterin altındaki bir `^` ile biçimlendirir. İçe aktarılan bir modül çalışırken oluşan hatalar o modülün dosya adını ve kaynak metnini taşır; böylece mesaj hata veren modül satırını gösterir.

## Test Etme

Proje klasöründe:

```bash
bibo test                                                  # 648 testin hepsi, ~1 dakika (pip ile kuruluysa)
.\bibo.cmd test                                            # Windows'ta kurulum yapmadan aynı komut
bibo test v06 -v                                           # map, try/catch, f-string, dosya testleri ...
bibo test v07 -v                                           # hızlı arka uç, VM eşdeğerliği, sıra, rastgele ifadeler, CLI
bibo test v08 -v                                           # web handle/sunucu, şablon, JSON, defter, fetch
bibo test v09 -v                                           # şablonlar, statik, oturum, yükleme, sqlite, notes sitesi
bibo test v10 -v                                           # yardımcılar, komutlar ve hızlı arka uç regresyon testleri
bibo test v11 -v                                           # bit düzeyi, kümeler, dilim adımları, finally, json ve time modülleri
bibo test v12 -v                                           # gövde sınırı, CSRF, for-else, şifre ve dosya yardımcıları, rastgele akışlar
bibo test website -v                                       # Bibo site derlemesi, önizlemeler, kaynaklar, Pages workflow
bibo test tests.test_bibo.TestModules -v                   # modül ve import testleri (noktalı adlar da çalışır)
bibo run examples/maps.bibo                                # tek bir örneği çalıştır
bibo serve examples/web/hello_site.bibo 8080               # küçük web örneğini başlat
bibo serve examples/web/notes_site.bibo 8080               # tam not defteri sitesini başlat
bibo serve docs/comparisons/bibo/hello_web.bibo 8080            # Bibo karşılaştırma uygulamasını çalıştır
bibo run docs/website/site.bibo build _site                     # siteyi Bibo ile derle
python tools/self_check.py                                 # tek komutla kontrol (testleri de çalıştırır)
python tools/benchmarks/run_benchmarks.py                        # CPython ile hızı karşılaştır (hızlı arka uç)
python tools/benchmarks/run_benchmarks.py --backend vm           # aynısı referans VM ile
python tools/profile_bibo.py tools/benchmarks/fib.bibo           # aşama süreleri ve cProfile
node tools/test_vscode_extension.js                        # VS Code eklentisi için 12 kontrol
python tools/build_vscode_extension.py                     # dist/bibo-0.6.0.vsix oluştur
python tools/build_installer.py                            # dist/BiboSetup.exe oluştur (ve vsix)
```

Kurulum yapmadan kaynak klasörden çalıştırıyorsan yukarıdaki `bibo` komutlarının yerine `python -m bibo` (Windows'ta `bibo.cmd`) yaz; örneğin `python -m bibo test v08 -v`. `bibo test` komutu `python -m unittest` ile aynı testleri çalıştırır.

Testler aritmetiği, metinleri, değişkenleri, mantığı, `if` / `else if`, `while`, fonksiyonları, closure'ları, kapsamları, `break` / `continue`'yu, listeleri, indekslemeyi, `for` döngülerini, liste fonksiyonlarını, sözdizimi ve çalışma zamanı hatalarını, REPL'i, tüm örnek dosyaları, benchmark çıktılarını ve komut satırını denetler. `tests/test_v06.py` içindeki v0.6 testleri map'leri ve `maps` modülünü, dilimlemeyi, birleşik atamayı, `in` / `not in`, `**`, zincirleme karşılaştırmaları, `try` / `catch` (içinde `break`, `continue`, `return` dahil), varsayılan parametreleri, liste ayırmayı, f-string'leri, üç tırnaklı metinleri, tembel `range` döngülerini, `files`, `args`, `exit`, `is_number`, çağrı zinciri satırlarını, yazım önerilerini ve yeni standart kütüphane yardımcılarını denetler. `tests/test_v07.py` içindeki v0.7 testleri hızlı arka uçla VM'i tüm örnekler, benchmark'lar, hatalar, modül hataları, echo modu ve değerlendirme sırası durumlarında karşılaştırır; 120 belirli rastgele ifadeyi iki motorda dener; Python anahtar kelimesi ve Unicode isimleri, motorun tekrar kullanımını, `--emit-python`, `--vm`, `--python` ve dosyadan sonra gelen tireli argümanları denetler. `tests/test_v08.py` içindeki v0.8 testleri rota map'lerini ve `{name}` parametrelerini, `web.input` sırasını, HTML kaçışını, şablon hatalarını, JSON/form/başlık yanıtlarını, 404/405/500 davranışını, iki motorda gerçek HTTP sunucularını, defter örneğinin dosyaya yazmasını, istemci `web.get`/`web.post`/`web.fetch` işlemlerini ve Python karşılaştırma uygulamasını denetler. `tests/test_v09.py` içindeki v0.9 testleri şablon döngülerini/koşullarını/filtrelerini/kalıtımını/include'ları, şablon hata mesajlarını ve klasör güvenliğini, statik dosyaları ve yol geçişi engelini, çerezleri, imzalı oturumları ve kurcalamayı, flash mesajlarını, `before`/`after` kancalarını, özel 404/500 handler'larını, rota gruplarını ve joker rotaları, multipart yüklemeyi ve kaydetmeyi, SQLite sorgularını/parametrelerini/hatalarını ve tam notes sitesini iki motorda uçtan uca denetler. VS Code eklentisinin `tools/test_vscode_extension.js` dosyasında Node.js ile çalışan 12 kontrolü vardır; başlatıcı seçimini, PATH aramasını, argüman tırnaklamasını, Code Runner kurulumunu ve `.bibo` dosya ikonu katkılarını denetler. Code Runner kurulumu ayrıca VS Code içinde geçici bir profille test edildi (bir `.bibo` dosyası, Code Runner'ın kendi eşlemelerini silmeden `.bibo` çalıştırıcısını alıyor). `tests/test_v10.py` içindeki v1.0 testleri iki motorda yaprak fabrika çağrılarını (argüman hatası, yeniden atama, dallanan fabrikalar ve çağrı içeren fonksiyon döndüren fabrikalar), iki çağrılı özyinelemede paylaşılan derinlik kontrolünün hatalarını ve hızlı launcher komutunu denetler. `tests/test_v12.py` içindeki v0.12 testleri `web.max_body_size` ayarını `web.handle` ve canlı sunucuda (gövdeyi okumadan 413), sınır içindeki multipart yüklemeleri, form/JSON/başlıkta CSRF tokenlarını, şablon `for-else` dalını, şifre hash'leme ve denetlemeyi, `files.is_file` / `is_dir` yardımcılarını, 100 rastgele dil paketi ifadesini ve 40 rastgele finally akışını iki motorda denetler. `tests/test_v11.py` içindeki v0.11 testleri bit düzeyi işlemleri, kümeleri (literal, set(), add/remove/discard, işlemler, döngüler, şablonlar ve hatalar), dilim adımlarını, finally bloklarını (normal akış, hatalar, return/break/continue, exit, iç içe ve REPL satırları) ve json ile time modüllerini denetler. `tests/test_v10.py` içindeki v0.10 testleri `files.make_dir` / `list_dir` / `copy` / `remove`, `web.escape` / `json_parse` / `today`, `bibo run`, `bibo serve`, `bibo test` komutlarını ve hızlı arka uç iyileştirmelerini (yayımlanan üst düzey yereller, çıkarılan int/str yerelleri, doğrudan ve öz-yinelemeli çağrılar, satır içi indeks ve metin hızlı yolları, döngü koşulu tip kontrolünün döngü öncesine alınması ve hata eşdeğerliği) denetler. `tests/test_website.py` içindeki site testleri `docs/website/site.bibo` programını çalıştırıp tüm sayfaları ve yerel bağlantıları, vitrin önizlemelerini ve kopyalanan kaynakları, zaman çizelgesini ve benchmark sayılarını, önizleme betiklerini, kişisel veri bulunmadığını ve Pages iş akışını denetler.

Aynı testler ve self check her `main` push'unda GitHub Actions'ta da çalışır: Ubuntu'da Python 3.10-3.14, Windows'ta Python 3.13 ile birlikte eklenti kontrolleri ve eklenti derlemesi (`.github/workflows/ci.yml`).

Türkçe anlatımlar: [`docs/tr/getting-started.md`](docs/tr/getting-started.md) (sıfırdan başlangıç), [`docs/tr/testing-guide.md`](docs/tr/testing-guide.md) (test etme + küçük alıştırmalar), [`docs/tr/web.md`](docs/tr/web.md) (web modülü) ve [`docs/tr/karsilastirma.md`](docs/tr/karsilastirma.md) (Bibo vs Python).

## Yol Haritası

| Sürüm | Hedef | Durum |
|---|---|---|
| **v0.1.0** | Çekirdek dil: değişkenler, ifadeler, `if` / `else if` / `else`, `while`, hazır fonksiyonlar, REPL, testler, dokümanlar | Bitti |
| **v0.2.0** | Fonksiyonlar ve akış kontrolü: `fn`, `return`, yerel kapsamlar, closure'lar, özyineleme, `break`, `continue` | Bitti |
| **v0.3.0** | Listeler ve döngüler: `[1, 2, 3]`, indeksleme, `for x in list { ... }`, `append`, `pop`, `range`, metin indeksleme | Bitti |
| **v0.4.0** | Esnek sözdizimi, daha rahat işlemler, bytecode derleyici ve yığın sanal makinesi | Bitti |
| **v0.5.0** | Modüller (`import`), Bibo ile yazılmış standart kütüphane (`math`, `text`, `lists`, `random`), `bibo` komutu ve Windows kurulum dosyası | Bitti |
| **v0.5.1** | VS Code eklentisi (sözdizimi renklendirme, çalıştırma düğmesi, REPL komutu); Windows kurulum dosyası eklentiyi otomatik kurar | Bitti |
| **v0.5.2** | VS Code eklentisi 0.2.0: Code Runner desteği ve Bibo eksikse indirme uyarısı | Bitti |
| **v0.6.0** | Map'ler, dilimleme, `+=` / `in` / `**`, zincirleme karşılaştırmalar, çağrı zincirli `try` / `catch`, varsayılan parametreler, liste ayırma, f-string'ler, üç tırnaklı metinler, tembel `range` döngüleri, `files`, `args`, `exit`, `is_number`, daha fazla liste ve metin yardımcısı, VS Code eklentisi 0.3.0 | Bitti |
| **v0.7.0** | Performans: hızlı Python arka ucu (varsayılan), iyileştirilmiş referans VM, `--vm` yedeği, `--emit-python`, daha hızlı başlangıç, eşdeğerlik ve rastgele ifade testleri, yeni benchmark aracı | Bitti |
| **v0.8.0** | Web programlama: yerleşik `web` modülü, rota map'leri, güvenli HTML şablonları, yerel sunucu ve HTTP istemcisi, web örnekleri, karşılaştırma merkezi (hız ve kolaylık) | Bitti |
| **v0.9.0** | Tam web araç seti: şablon kalıtımı/döngüleri/filtreleri, statik dosyalar, çerezler, imzalı oturumlar ve flash, ara katmanlar, özel hatalar, yükleme, rota grupları/jokerler, istek günlüğü, SQLite modülü ve tam Bibo Notes örnek sitesi | Bitti |
| **v0.10.0** | Bibo ile üretilen site ve `bibo-website` vitrin girişi, `bibo run` / `serve` / `test` komutları, dosya ve JSON yardımcıları, daha hızlı arka uç (CPython'un 1,3-1,7 katı), sürüm öncesi kontrol aracı ve tazelenmiş örnek dokümanları | Bitti |
| **v0.11.0** | Dil paketi: bit düzeyi işlemler, kümeler, dilim adımı, `finally`, `json` ve `time` modülleri, VS Code eklentisi 0.4.0 ve tazelenmiş dokümanlar | Bitti |
| **v0.12.0** | Web sıkılaştırma: gövde ve yükleme sınırları, CSRF yardımcıları, şifre yardımcıları, şablon `for-else`, `files.is_file` / `is_dir`, VS Code eklentisi 0.5.0, `web-hardening` vitrin girişi ve tazelenmiş dokümanlar | Bitti |
| **v1.0.0** | İlk kararlı sürüm: hızlı launcher, v1.0 hız hedefleri (hesaplamada 0,8-1,1 kat, launcher başlangıcı 0,055 sn), eksiksiz dil/standart kütüphane/web araç seti, 646 test, VS Code eklentisi 0.5.0, installer, Bibo ile üretilen site ve eksiksiz İngilizce/Türkçe dokümanlar | Bitti |
| **v1.1.0** | Bibo Blog, ortak tema düğmeli yeni teal ve mint site tasarımı, Bibo logolu kurulum sihirbazı ve Windows Yüklü uygulamalar kaydı, `[B]` dosya ikonlu VS Code eklentisi 0.6.0, daha temiz repo düzeni, issue şablonları ve güvenlik politikası, 648 test | Bitti |

## Katkı

Hata bildirimleri, sorular ve pull request'ler memnuniyetle karşılanır. [Issue takipçisindeki](https://github.com/axdeshwid/bibo/issues) **Bug report** veya **Feature request** formunu kullan; güvenlik sorunlarını [`SECURITY.md`](SECURITY.md) dosyasında anlatıldığı gibi özel olarak bildir. Bir değişiklik göndermek istersen:

- Önce `bibo test` çalıştır; yeni davranış için test ekle.
- Kodu sade tut. `bibo/` içindeki dosyalar baştan sona okunacak şekilde yazıldı.
- Neyi neden değiştirdiğini ve nasıl test ettiğini kendi cümlelerinle anlat.

### Kendi kopyanı GitHub'da yayınlamak

```bash
git remote add origin https://github.com/axdeshwid/bibo.git
git push -u origin main
```

## Lisans

MIT. Ayrıntılar için [LICENSE](LICENSE).
