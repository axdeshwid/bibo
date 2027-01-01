# Bibo

[![CI](https://github.com/axdeshwid/bibo/actions/workflows/ci.yml/badge.svg)](https://github.com/axdeshwid/bibo/actions/workflows/ci.yml)
[![Bibo 2.11.0](https://img.shields.io/badge/Bibo-2.11.0-0f766e)](https://axdeshwid.github.io/bibo/)

[English](README.md) | **Türkçe**

> **Bibo'yu ilk kez kullanacaksan:** sıfırdan adım adım anlatan [docs/tr/getting-started.md](docs/tr/getting-started.md) rehberinden başla (Türkçe). İçinde hazır bir `first_program.bibo` dosyası ve çift tıklamalık `bibo.cmd` başlatıcısı da var.

**Website: [axdeshwid.github.io/bibo](https://axdeshwid.github.io/bibo/)** her web sürümünü canlı tarayıcı önizlemesi ve kaynak koduyla, tüm sürüm zaman çizelgesini, hız ve kolaylık karşılaştırmalarını ve kısa bir dil turunu gösterir. Sitede sürüm yazıları için bir **[Bibo Blog](https://axdeshwid.github.io/bibo/blog/)** var ve site Bibo'nun kendi teal ve mint tasarımını, Açık/Koyu/Sistem tema düğmesini kullanıyor. Siteyi Bibo'nun kendisi üretiyor: [`docs/website/site.bibo`](docs/website/site.bibo) ve [`docs/website/templates/`](docs/website/templates/) içindeki şablonlar `main` dalına her gönderimde siteyi yeniden oluşturuyor. Site iki dilli: kökte İngilizce, `tr/` altında Türkçe ve her sayfada dil değiştirme bağlantısı var.

Bibo, Python ile sıfırdan yazdığım küçük bir programlama dili. Bir dilin nasıl çalıştığını öğrenmek için başladım ve her sürümde biraz daha büyütüyorum.

Uygulama, harici bağımlılık olmadan Python 3.10+ ile yazılmış yaklaşık 29.900 satır: lexer, parser, bytecode derleyici, referans yığın sanal makinesi, hızlı Python arka ucu, `web` ve `sqlite` standart kütüphane motorları, şablon motoru, dil sunucusu, biçimlendirici, REPL, çevrimdışı kılavuz ve Python API belgeleri tarayıcısı, Visual Studio Code'dan esinlenmiş Tkinter IDE ve modül yükleyici. Standart kütüphane `bibo/lib/` içinde Bibo ile yazılmış on çekirdek modülden (`math`, `text`, `lists`, `random`, `maps`, `files`, `json`, `time`, `web`, `sqlite`), Python birlikte çalışabilirliği için `py` ([docs/tr/python-koprusu.md](docs/tr/python-koprusu.md)), harici programlar için `process` ve soketler ile TLS için `net` ([docs/tr/surec-ve-ag.md](docs/tr/surec-ve-ag.md)), C kütüphaneleri için `native` ([docs/tr/yerel-ffi.md](docs/tr/yerel-ffi.md)), masaüstü widget'ları, ses/video ile oyun matematiği için `gui`, `media`, `game` ([docs/tr/gui-medya-oyun.md](docs/tr/gui-medya-oyun.md)) ve diziler, doğrusal cebir ile küçük ML yardımcıları için `numeric` ([docs/tr/sayisal-ml.md](docs/tr/sayisal-ml.md)) modüllerinden oluşuyor; test sayısı 1227. Bellek, web, şablon ve SQLite çalışma zamanı benchmark'ları ile CI'da gürültüye dayanıklı bir performans kapısı var. `tools/vscode/` klasöründeki VS Code eklentisinin de Node.js ile çalışan 16 kontrolü, 4 sahte-host aktivasyon kontrolü ve gerçek bir VS Code Extension Host testi var.

**Güncel sürüm v2.11.0** iki motorda profil çıkarma, sabit bellekli aralıklar, toplu SQLite işlemleri ve bölünmüş IDE görünümü sunuyor. [Windows kurulumunu indir](https://github.com/axdeshwid/bibo/releases/latest/download/BiboSetup.exe) · [Sürüm notları](docs/github/release-v2.11.0-tr.md)

**v2.9.0'daki platform çalışmaları:** `py` modülü Python birlikte çalışabilirliği ekler; Bibo programları Tkinter, pygame, Pillow, NumPy, `ctypes` ve diğer kurulu paketleri kullanabilir. `process` FFmpeg ve Buildozer gibi harici araçları çalıştırır; `net` TCP, UDP ve TLS soketleri ekler; `native` yapılar, işaretçiler, diziler, tamponlar, geri çağrılar ve ham bellek üzerinden C kütüphanelerini çağırır; `gui` Tkinter widget'larını sarar, `media` WAV ses ve FFmpeg süreçlerini yönetir, `game` vektör, matris ve sabit adımlı döngü sağlar, `math` trigonometrik fonksiyonlar kazanır, `numeric` python/numpy/torch dizi arka uçlarıyla `matmul`, `softmax` ve `gradient_step` ekler; `bibo new` sekiz şablondan (`cli`, `web`, `api`, `gui`, `game2d`, `game3d`, `mobile`, `ml`) proje oluşturur, `bibo doctor` isteğe bağlı paketleri ve harici araçları kurulum ipuçlarıyla raporlar, `bibo build desktop|mobile` PyInstaller, Buildozer ve Briefcase paketlerini planlar ya da üretir ([docs/tr/proje-araclari.md](docs/tr/proje-araclari.md)), `bibo debug` referans VM'de kesme noktaları, `step`/`next`/`continue`, değişken inceleme ve geri izleme ile program adımlar, `bibo profile` VM'de Bibo fonksiyonu başına çağrı ve süre raporlar, diferansiyel fuzzer corpus'u 38 tohum içerir ([docs/tr/hata-ayiklama-profiler.md](docs/tr/hata-ayiklama-profiler.md)); `web.serve` ise TLS, paralel istek işleme, çok süreçli worker'lar, HTTP/1.1 keep-alive, istek zaman aşımları, proxy başlıkları, düzgün kapanma ve `web.wsgi` callable tanıtıcısı içeren bir üretim modu için seçenek map'i kabul eder (`tools/bench_web.py` verimi ölçer). Ayrıntılar [docs/tr/python-koprusu.md](docs/tr/python-koprusu.md), [docs/tr/surec-ve-ag.md](docs/tr/surec-ve-ag.md), [docs/tr/yerel-ffi.md](docs/tr/yerel-ffi.md), [docs/tr/gui-medya-oyun.md](docs/tr/gui-medya-oyun.md), [docs/tr/sayisal-ml.md](docs/tr/sayisal-ml.md), [docs/tr/web.md](docs/tr/web.md) ve [platform yol haritası](docs/tr/platform-yol-haritasi.md) dosyalarında.

**v2.10.0 performans iyileştirmeleri** tembel CLI ve `web` importları (launcher başlangıcı yeniden CPython seviyesinde), `append`, `pop`, `len`, `str` ve `type` için hızlı kod üretimi ve doğrudan metin/tam sayı karşılaştırmaları, içe aktarılan Bibo modülleri için sınırlı bytecode önbelleği, şablon ayrıştırma/ifade/birleştirme önbellekleri ve doğrudan noktalı yol aramaları, hızlı SQLite satır map'leri ve ince kütüphane kontrolleri, closure liste indeksleme ve sabit-soldaki ikili ifadeler için birleşik VM opcode'ları ve benchmark karşılaştırma aracı. Plan, taban ölçümler, hedefler ve dilim sonuçları için [docs/tr/performans-plani.md](docs/tr/performans-plani.md) dosyasına bakın.

**v2.10.0 kılavuzu ve IDE** `bibo docs` Markdown rehberlerini ve README dosyalarını 127.0.0.1 üzerinde çevrimdışı sunar; Türkçe uyumlu arama, içindekiler, uyumlu açık/koyu görünüm ve statik HTML dışa aktarma (`bibo docs --build DIR`) içerir. `bibo docs --search QUERY` terminalden arar; `bibo docs api [modül]` aynı yerel sunucuda `bibo` paketinin Python modülleri için API sayfaları açar. `bibo ide [dosya.bibo] [--folder KLASÖR]` resmi Bibo logosunu pencere ikonunda, üst çubukta, Karşılama sayfasında, Docs görünümünde ve Hakkında penceresinde taşıyan koyu, Visual Studio'dan esinlenmiş bir Tkinter çalışma alanıdır: özel menü çubuğu ve araç çubuğu, etkinlik çubuğu, `Belgeler/Bibo/<ad>/main.bibo` oluşturup açan New Project, tembel yüklenen klasör ağacı, satır içi dosya/klasör oluşturma, yeniden adlandırma ve silme ile fonksiyon Outline'lı Explorer, proje geneli arama, Ctrl+P hızlı açma, satır numaralı, minimap'li, parantez eşleştirmeli, otomatik girintili, bul/değiştirli, yorum aç/kapatlı ve yakınlaştırılabilir çok sekmeli editör, koyu Problems tablosu, Output paneli, Debug Console, gömülü Terminal (Bibo REPL) ve ilk kesme noktasına otomatik koşan, yüzen debug araç çubuklu, kenar kesme noktalı, adım/devam kontrollü debugger. `bibo repl` açık REPL girişidir; `:help`, `:vars`, `:quit` komutlarını ve readline tamamlamayı destekler. Ayrıntılar [docs/tr/cevrimdisi-kilavuz.md](docs/tr/cevrimdisi-kilavuz.md) ve [docs/tr/ide.md](docs/tr/ide.md) dosyalarında.

**Kaynak kopyadaki IDE** `Ctrl+Shift+P` ile komutları ara, `Ctrl+\` ile iki dosyayı yan yana düzenle. Bibo dil sunucusu yazarken öneriler ve açıklamalar sunar. `F12` ile tanıma git. [IDE kılavuzu](docs/tr/ide.md)

Repodaki v0.10.0 ve v0.12.0 gibi sürüm etiketleri tarihseldir: bir web özelliğinin hangi sürümde geldiğini, `docs/github/` içindeki eski sürüm notlarını ve karşılaştırma için saklanan benchmark dosyalarını gösterir. Güncel sürüm değildir; v2.11.0 bu özelliklerin hepsini içerir ve güncel benchmark sonuçları `tools/benchmarks/results/v1.0.0-python.json` ile `v1.0.0-vm.json` dosyalarındadır. VS Code eklentisinin sürümü ayrıdır (0.8.0); dil ve kurulum dosyası `2.11.0` bildirir.

GitHub'ın dil çubuğu `.bibo` henüz `github/linguist` içinde kayıtlı olmadığı için bu repoyu şu an Python olarak gösteriyor. TextMate grameri [axdeshwid/bibo-grammar](https://github.com/axdeshwid/bibo-grammar) deposunda; kullanım sayacı, hazırlık kontrol listesi ve gönderilmeye hazır Linguist pull request taslağı [`docs/tr/linguist-basvurusu.md`](docs/tr/linguist-basvurusu.md) dosyasında.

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

- Uygulama otuz sekiz küçük Python dosyasından oluşuyor; sade kod var, parser üreteci yok.
- Standart kütüphane Bibo'nun kendisiyle (`bibo/lib/`) yazıldı; programlarınla aynı motorlarda çalışır, aynı zamanda okuma malzemesi olur. Yalnızca `web` ve `sqlite` modüllerinin düşük seviyeli yardımcıları Python standart kütüphanesini kullanır.
- Bloklar yalnızca `{ }` ile yazılır, girinti önemli değildir. Bir satır işlemden sonra, `( )` / `[ ]` içinde ya da bir map yazımının `{ }` parantezleri içinde alt satıra devam edebilir.
- Bibo küçük konularda Python'dan daha rahattır: her değer koşul olabilir (`0`, `""`, `[]`, `{}` ve `null` yanlış sayılır), `+` metinle sayıyı birleştirir, `*` metni ve listeyi tekrarlar.
- Hatalar dosyayı, satırı, sütunu, ilgili kaynak satırını ve tam karakteri gösterir. Hata içe aktarılan bir modülün içindeyse gösterilen dosya o modülün dosyasıdır.
- Her sürümde testler, örnekler ve bir benchmark var; dokümanlardaki sayılar gerçekten ölçülen sayılar.

Varsayılan hızlı arka uç ve v1.0 launcher'ı ile Bibo, aşağıdaki benchmark'ları CPython süresinin 0,8-1,1 katında çalıştırıyor (süreç başlangıcı dahil); v0.6.0'da bu fark yaklaşık 3-40 kattı. `python -m bibo` yedeği Python'un `runpy` başlangıç yükünü ekler ve ayrıca raporlanır. Yine de yeni bir programlama yaklaşımı getirmiyor. Bugün en yüksek hız ya da geniş bir ekosistem gerekiyorsa Python, JavaScript veya Rust daha iyi birer araç. Bibo öğrenmek, küçük script'ler yazmak ve bir derleyicinin, sanal makinenin, ikinci bir çalıştırma arka ucunun ve küçük bir web çerçevesinin nasıl çalıştığını merak edenler için.

## v2.11.0 ile gelenler

`bibo profile --python --memory app.bibo` ile hızlı motorda fonksiyon sürelerini ve bellek tepe değerini ölç. `--vm` referans motorunu seçer. `lazy_range` tekrar kullanılabilir bir aralık oluşturur. `files.each_line` dosyayı satır satır okur. `sqlite.execute_many` parametre listelerini tek işlemde yazar. IDE'de Ctrl+Shift+P komut paletini, F12 tanımı açar. [Ölçümler ve örnekler](docs/tr/performans-plani.md)

## v2.10.0 ile gelenler

`bibo ide` komutuyla editörü aç. **New Project** ile bir klasör oluştur ve örneği F5 ile çalıştır. F9 ile kesme noktası koyup F8 ile hata ayıklamayı başlat. Terminalde `bibo docs --lang tr` kılavuzu, `bibo docs api` Python modüllerini açar. IDE için Tkinter gerekir.

## v2.9.0'da neler yeni?

- **Python köprüsü ve sistem programlama:** `py` otomatik değer dönüşümü, tanıtıcılar ve Bibo geri çağrılarıyla Python modülleri yükler; `process` harici programları varsayılan olarak kabuk olmadan çalıştırır; `net` TCP, UDP ve TLS soketleri sağlar; `native` yapılar, işaretçiler, diziler, tamponlar, geri çağrılar ve ham bellek üzerinden C kütüphanelerini çağırır. `examples/native/` altında C yapıştırıcı şablonu ve sürücü kontrol aracı örneği (Linux ioctl, Windows DeviceIoControl, kullanıcı alanı taklidi) var; [docs/tr/python-koprusu.md](docs/tr/python-koprusu.md), [docs/tr/surec-ve-ag.md](docs/tr/surec-ve-ag.md) ve [docs/tr/yerel-ffi.md](docs/tr/yerel-ffi.md) dosyalarına bakın
- **Masaüstü, oyun, ses ve video:** `gui` Tkinter widget'larını sarar, `media` WAV okuyup yazar ve FFmpeg süreçlerini yönetir, `game` vektör, 4x4 matris ve sabit adımlı döngü ekler, `math` trigonometri kazanır; [docs/tr/gui-medya-oyun.md](docs/tr/gui-medya-oyun.md) dosyasına bakın
- **Sayısal diziler ve küçük ML:** `numeric`, `array`, `zeros`, `ones`, `shape`, `dtype`, `tolist`, `item`, `matmul`, `dot`, `add`, `subtract`, `multiply`, `scale`, `transpose`, `sum`, `mean`, `softmax` ve `gradient_step` ile `python`, `numpy` (kuruluysa varsayılan) ve `torch` arka uçlarını destekler; çalışan doğrusal regresyon ve softmax örnekleri vardır; [docs/tr/sayisal-ml.md](docs/tr/sayisal-ml.md) dosyasına bakın
- **Üretim web seçenekleri:** `web.serve` TLS, paralel thread'ler, çok süreçli worker'lar, HTTP/1.1 keep-alive, istek zaman aşımları, proxy başlıkları, erişim günlükleri, düzgün kapanma ve `web.wsgi` callable'ı için seçenek map'i kabul eder; `tools/bench_web.py` verimi ölçer; [docs/tr/web.md](docs/tr/web.md) dosyasına bakın
- **Proje araçları ve paketleme:** `bibo new` `cli`, `web`, `api`, `gui`, `game2d`, `game3d`, `mobile` ve `ml` projeleri oluşturur; `bibo doctor` isteğe bağlı paketleri ve harici araçları raporlar; `bibo build desktop|mobile` PyInstaller, Buildozer ve Briefcase paketlerini sarar; [docs/tr/proje-araclari.md](docs/tr/proje-araclari.md) dosyasına bakın
- **Hata ayıklama, profiler ve fuzzing:** `bibo debug` VM kesme noktaları, adımlama, değişken inceleme ve geri izleme ekler; `bibo profile` Bibo fonksiyonu başına çağrı ve süre raporlar; diferansiyel fuzz corpus'u 38 tohum içerir; [docs/tr/hata-ayiklama-profiler.md](docs/tr/hata-ayiklama-profiler.md) dosyasına bakın
- **Testler ve dokümanlar:** toplam 797 test (C derleyicisi varsa C yapıştırıcı/sürücü taklidinin derlenmesi, iki motorlu numeric testleri, debugger/profiler testleri ve araç testleri dahil), 33 Python dosyası ve her modül için iki dilli rehberler

## v2.2.0'da neler yeniydi?

- **Lint (`bibo lint`):** kullanılmayan import'ları (W001), kullanılmayan yerel değişkenleri (W002), return/break/continue/raise sonrası ulaşılamayan kodu (W003), hazır fonksiyonları gölgeleyen yerel/parametre adlarını (W004) ve map literalindeki yinelenen anahtar kelimeleri (W005) bildirir; dosya, klasör, `--stdin` ve `--json` destekler ve dil sunucusu aynı uyarıları tanılama olarak yayınlar
- **Proje test çalıştırıcısı:** bir Bibo projesinde `bibo test`, `tests/test_*.bibo` dosyalarını bulur ve `test(ad, fn)`, `assert`, `assert_true`, `assert_false`, `assert_equal`, `assert_not_equal`, `fail(mesaj)` ile çalıştırır. Her testin kendi try/except bloğu vardır; bir hata diğerlerini gizlemez
- **Paketler ve noktalı import'lar:** `pkg/__init__.bibo` paket modülüdür; `import pkg.mod`, `pkg/mod.bibo` (ya da `pkg/mod/__init__.bibo`) dosyasını yükler ve `as` kullanılmadıysa son parçayı bağlar; `from pkg.mod import ad` ve döngüsel import denetimi eskisi gibi çalışır
- **Tarayıcı oyun alanı:** sitede, sabitlenmiş Pyodide ve site derleyicisinin ürettiği statik Bibo kaynak paketiyle küçük programları tarayıcıda çalıştıran bir Oyun alanı sayfası var
- **Paketleme ve dağıtım:** `tools/build_package.py` yalnızca standart kütüphaneyle saf Python tekerleği ve kaynak paketi üretir; `package` CI işi bunları üretip tekerleği temiz bir sanal ortama kurar ve `bibo --version` kontrolü yapar. Sürüm notları kurulum dosyası ve VSIX yanında wheel/sdist varlıklarını da listeler; [v2.2.0 sürüm notlarına](docs/github/release-v2.2.0.md) bak
- **Testler ve dokümanlar:** `tests/test_v22.py` paketleri, lint aracını, proje test çalıştırıcısını, paketlemeyi ve oyun alanı paketini kapsar; toplam 713 test

## v2.1.0'da neler yeniydi?

- **Yapılandırılmış hatalar ve `raise`:** catch değişkeni artık `kind`, `message`, `line`, `col`, `filename` ve `trace` alanlarına sahip metin uyumlu bir hata değeri; `raise "mesaj"`, `raise err` ve `raise("mesaj")` çalışma zamanı hatası fırlatır ya da yeniden fırlatır. Catch değişkenini yazdıran ya da metne ekleyen eski kod çalışmaya devam eder; `raise` yumuşak anahtar kelime olduğu için eski değişken ve fonksiyon adları da çalışır
- **İkili dosyalar:** `files.read_bytes`, `files.write_bytes` ve `files.append_bytes` 0-255 bayt değerleri listeleriyle çalışır; UTF-8 metin yardımcıları aynen kalır
- **Biçimlendirici ve dil sunucusu:** `bibo fmt` dosya, klasör ya da stdin biçimlendirir ve `--check` modu sunar; `bibo lsp` stdio üzerinden tanılama, tamamlama, hover, semboller, tanıma gitme ve biçimlendirme sağlar. VS Code eklentisi 0.8.0 ilgili istemciyi ve `bibo.lsp` ayarını ekler; ayrıntılar [v2.1.0 sürüm notlarında](docs/github/release-v2.1.0.md)
- **REPL:** tamamlanmış üst düzey `if` ve `try` blokları sonraki satırda `elif`/`else` ve `catch`/`finally` ile genişletilebilir; readline varsa komut geçmişi kaydedilir
- **Fuzz, lint ve testler:** `tools/fuzz.py` kayıtlı corpus ile üretilen ve değiştirilen programları iki motorda çalıştırır (CI'da çalıştırma numarasıyla tohumlanır); `pyproject.toml` ruff ve mypy ayarlarını içerir ve CI'da ayrı işler vardır; `tests/test_v21.py` yeni özellikleri kapsar
- **Site:** her sayfanın en üstünde 25 Aralık 2026 (UTC+3) tarihinden beri gün, saat, dakika ve saniyeyi gösteren canlı geliştirme sayacı var; derleme zamanı yedeği ve İngilizce/Türkçe etiketleri bulunur

## v2.0.0'da neler yeniydi?

- **Kırıcı varsayılanlarla major sürüm:** oturumlar artık en az 32 karakterlik sır ister ve eski oturum dosyaları geçersiz olur; `web.fetch` yalnızca HTTP(S) adreslerini kabul eder ve yanıtları sınırlar; varsayılan 500 sayfası iç hataları gizler; SQLite BLOB değerleri ham bayt döner; kurulum Bibo'nun oluşturmadığı dolu klasörleri reddeder. Mevcut uygulamaları [v2.0.0 sürüm notlarındaki](docs/github/release-v2.0.0.md) adımlarla güncelle
- **Güvenli web varsayılanları:** `web.sessions` varsayılan sırla gelmiyor; en az 32 karakterlik sır, sunucu taraflı son kullanma tarihi (`max_age`), `secure` çerezi ve `web.regenerate_session(req)` ile oturum yenileme var. Çerezlerde `secure` seçeneği ve `SameSite=None` için `secure` zorunluluğu, yanıt başlıklarında satır sonu doğrulaması, genel `500 - Internal server error` sayfası, `web.fetch` için yalnızca HTTP(S) ve 1 MB yanıt sınırı eklendi
- **SQLite ve şablon sertleştirmesi:** `sqlite.begin` / `commit` / `rollback` / `transaction`, satır sınırı, BLOB değerlerinin ham bayt olarak dönmesi, bağlantı kilidi ve `busy_timeout`; şablonlarda include döngüsü algılama ve sınırlı önbellek
- **Manifest tabanlı Windows kurulumu:** kurulum yabancı klasörü reddediyor, yükseltmede eski manifest dosyalarını temizliyor ve hata durumunda geri alıyor; kaldırma yalnızca Bibo dosyalarını siliyor ve kullanıcı dosyalarını koruyor. Exe sürüm meta verisi, DPI manifesti, kısayol ikonu, asenkron CLI okuma ve `tools/sign_installer.py` ile isteğe bağlı imzalama var
- **Test ve CI genişlemesi:** 671 test (14 sertleştirme, 4 site denetleyici, 4 performans kapısı), `tools/quality_check.py`, `tools/test_installer.py`, gerçek VS Code Extension Host testi, HTML/erişilebilirlik/dış bağlantı site denetleyicisi, Ubuntu 3.13'te kapsam raporu, Windows 3.10/3.13/3.14, macOS, SHA'ya sabitlenmiş GitHub Actions, test kapılı website yayını, CodeQL ve Dependabot
- **Çalışma zamanı benchmark'ları ve performans kapısı:** peak RSS bellek, yerel web throughput/gecikme, inline ve kalıtımlı şablon render ve SQLite işlem/sayfa okumaları; statik eşikler ve aynı platform taban çizgisi toleransları CI'da çalışır ve JSON sonuçları artifact olarak saklanır
- **VS Code eklentisi 0.7.0:** Marketplace meta verileri ve ikon, Code Runner için çözümlenen başlatıcı yolu, 14 yardımcı kontrolü, 4 sahte-host aktivasyon kontrolü ve gerçek VS Code Extension Host testi
- **Site, blog ve dokümantasyon:** blog dizini, yazılar, RSS (`feed.xml`, `tr/feed.xml`), sitemap ve JSON-LD tek bir `blog_posts()` listesinden üretiliyor; canonical ve varsayılan sosyal kart düzeltmeleri, tema menüsünde klavye desteği, `prefers-reduced-motion`, İngilizce/Türkçe v2.0.0 blog yazısı. README kısaltıldı; dil rehberi `docs/language.md` ve `docs/tr/dil-rehberi.md`, mimari `ARCHITECTURE.md`, katkı `CONTRIBUTING.md`, davranış kuralları `CODE_OF_CONDUCT.md`, dilbilgisi `docs/grammar.md`, İngilizce başlangıç ve test rehberleri eklendi

## v1.1.0'da neler yeniydi?

- **Bibo Blog:** sitede ayrı bir blog bölümü var: [axdeshwid.github.io/bibo/blog](https://axdeshwid.github.io/bibo/blog/) kart tabanlı son gönderiler listesiyle. Bibo 1.0.0 sürüm yazısı [blog/2026/12/26/Bibo-1.0.0](https://axdeshwid.github.io/bibo/blog/2026/12/26/Bibo-1.0.0/) adresinde ve Open Graph ile Twitter kartlarında Bibo 1.0.0 sosyal görselini kullanıyor
- **Yeni site tasarımı:** ana sayfalar ve blog, Bibo'nun teal ve mint paletini, kendi sunucumuzdaki Space Grotesk ve Manrope fontlarını, yuvarlak kartları, kompakt yapışkan başlığı, hap navigasyonu ve site genelinde ortak Açık/Koyu/Sistem tema düğmesini kullanıyor
- **Python tarzı kurulum sihirbazı:** `BiboSetup.exe` Install Now ve Customize installation sayfaları, Optional Features, Advanced Options, ilerleme günlüğü ve Setup was successful bitiş sayfası sunuyor; başlıkta gerçek Bibo `[B]` logosu var, kurulum ve kaldırıcı `tools/installer/bibo.ico` ikonunu kullanıyor
- **Windows Yüklü uygulamalar:** kurulum, **Bibo Language 1.1.0** kaydını Bibo Language yayıncısıyla; kurulum tarihi, bağlantılar, sürüm alanları ve Bibo ikonuyla yazıyor; Windows Ayarlar -> Yüklü uygulamalar aramasında `bibo` diye aratınca çıkıyor
- **VS Code eklentisi 0.6.0:** `.bibo` dosyaları için Gezgin'de Bibo `[B]` dosya ikonunu ekliyor; sözdizimi renklendirme, oynat düğmesi, REPL komutu ve Code Runner desteği de var (12 Node.js kontrolü); o sürüm `bibo-0.6.0.vsix` dosyasıyla geldi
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
- Başlat menüsüne bir "Bibo" klasörü koyar; içinde konsol (REPL), IDE, çevrimdışı kılavuz ve Python API belgeleri kısayolları bulunur. Windows Ayarlar → Yüklü uygulamalar listesine **Bibo Language 2.11.0** olarak kaydeder (`bibo` diye aratınca çıkar), Bibo ikonu ve çalışan bir kaldırma girdisiyle birlikte;
- VS Code kuruluysa (stable ya da Insiders) Bibo eklentisini VS Code'a kurar; böylece `.bibo` dosyaları renklenir ve oynat düğmesiyle çalışır.

Kurduktan sonra **yeni** bir terminal aç ve şunları çalıştır:

```powershell
bibo --version
bibo examples\hello.bibo
bibo
bibo docs
bibo docs api
bibo ide examples\hello.bibo
```

Kurulum ayrıca `/S` (sessiz), `/D=<klasör>` (başka bir klasöre kur), `/NOPATH`, `/NOSTARTMENU`, `/NOREG` ve `/NOVSCODE` (PATH, kısayol, kayıt defteri ya da VS Code eklentisini atla) seçeneklerini kabul eder. Sessizce kaldırmak için `"%LOCALAPPDATA%\Programs\Bibo\uninstall.exe" /UNINSTALL /S` komutunu çalıştır. Sessiz kurulum başarısız olursa `%TEMP%\BiboSetup-error.log` dosyasına hata yazar ve 1 koduyla çıkar.

### VS Code'da

Kurulum VS Code'u bulursa Bibo eklentisini kurar. VS Code'u yeniden aç (zaten açıksa **Developer: Reload Window** komutunu çalıştır), sonra herhangi bir `.bibo` dosyasını aç. `.bibo` dosyaları Gezgin'de `.py` dosyalarındaki Python ikonu gibi Bibo `[B]` dosya ikonuyla görünür. Dosya renklenir ve düzenleyici başlığında bir oynat düğmesi çıkar; bu düğme dosyayı kaydedip terminalde çalıştırır, yani `input()` kullanan programlar da çalışır. Komut paletinden **Bibo: Open Bibo REPL** komutuyla etkileşimli kabuğu açabilirsin.

Code Runner da kuruluysa **Run Code** düğmesi artık `.bibo` dosyalarıyla da çalışır. Bir `.bibo` dosyası açıldığında Bibo eklentisi, kullanıcı ayarlarındaki `code-runner.executorMapByFileExtension` ayarına `".bibo": "bibo"` girdisini ekler; kullanıcı, çalışma alanı ya da klasör ayarlarında `.bibo` girdisini zaten yazdıysa dokunmaz. Code Runner'ın diğer varsayılanları olduğu gibi kalır. Code Runner komutu varsayılan olarak Output panelinde çalıştırdığı için `input()` orada çalışmaz; girdi okuyan programlar için `code-runner.runInTerminal` ayarını `true` yap ya da her zaman terminal açan Bibo'nun oynat düğmesini kullan.

Bibo'nun kendisi hiç kurulu değilse (örneğin yalnızca eklentiyi kurduysan) Bibo'nun oynat düğmesi ve **Bibo: Open Bibo REPL** komutu, indirme bağlantısını gösteren bir uyarı ve **Open download page** düğmesi çıkarır.

Kurulum VS Code'u bulamadıysa ya da eklentiyi atladıysan [en son sürümden](https://github.com/axdeshwid/bibo/releases/latest) `bibo-0.8.0.vsix` dosyasını indir ve şu komutla kur:

```bash
code --install-extension bibo-0.8.0.vsix
```

VS Code içinde **Extensions: Install from VSIX...** komutuyla indirdiğin dosyayı seçmek de olur. Eklentiyi kaldırmak için `code --uninstall-extension axdeshwid.bibo` yazabilirsin.

Kaynak klasöründen kendin derlemek istersen:

```bash
python tools/build_vscode_extension.py
code --install-extension dist/bibo-0.8.0.vsix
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

# Çevrimdışı kılavuz, terminal araması ve Python API belgeleri
bibo.cmd docs
bibo.cmd docs --search "yerel ffi"
bibo.cmd docs api

# Tkinter editör, kabuk, çalıştırma ve debugger
bibo.cmd ide examples\hello.bibo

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

Bu komut .NET Framework 4.x ile gelen C# derleyicisini (`csc.exe`, Windows'ta) kullanır. `tools/build_vscode_extension.py` ile `dist/bibo-0.8.0.vsix` dosyasını yeniden üretir, `dist/BiboSetup.exe` dosyasını oluşturur ve ikisini de kurulumun içine gömer. Dışarıdan hiçbir şey indirmez.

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

## Dil K?lavuzu

Dil rehberinin tamam?, standart k?t?phane ba?vurusu, web rehberi ve g?ncel s?n?rlar [`docs/tr/dil-rehberi.md`](docs/tr/dil-rehberi.md) dosyas?nda. Bibo'ya yeni ba?l?yorsan k?sa [ba?lang?? rehberiyle](docs/tr/getting-started.md) ba?la ya da [`first_program.bibo`](first_program.bibo) dosyas?n? dene.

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
│   ├── build_vscode_extension.py # dist/bibo-0.8.0.vsix dosyasını üretir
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
bibo test                                                  # 1227 testin hepsi (pip ile kuruluysa)
.\bibo.cmd test                                            # Windows'ta kurulum yapmadan aynı komut
bibo new --list                                            # proje şablonları: cli, web, api, gui, game2d, game3d, mobile, ml
bibo doctor                                                # isteğe bağlı paketler ve harici araçlar, kurulum ipuçlarıyla
bibo build desktop myapp --dry-run                         # bir proje için PyInstaller komutunu göster
bibo debug examples/hello.bibo                             # referans VM'de etkileşimli hata ayıklayıcı
bibo profile examples/recursion.bibo                       # Bibo fonksiyonu başına çağrı ve süre (referans VM)
bibo docs                                                  # çevrimdışı kılavuzu aramayla 127.0.0.1 üzerinde sun
bibo docs --search debugger                                # kılavuzu terminalden ara
bibo docs api                                              # bibo paketi için Python API başvurusu
bibo ide examples/hello.bibo                               # Tkinter editör, kabuk, çalıştırma ve debugger
python -m unittest tests.test_docs tests.test_ide tests.test_repl_tools  # kılavuz, IDE ve REPL araç testleri
bibo test v06 -v                                           # map, try/catch, f-string, dosya testleri ...
bibo test v07 -v                                           # hızlı arka uç, VM eşdeğerliği, sıra, rastgele ifadeler, CLI
bibo test v08 -v                                           # web handle/sunucu, şablon, JSON, defter, fetch
bibo test v09 -v                                           # şablonlar, statik, oturum, yükleme, sqlite, notes sitesi
bibo test v10 -v                                           # yardımcılar, komutlar ve hızlı arka uç regresyon testleri
bibo test v11 -v                                           # bit düzeyi, kümeler, dilim adımları, finally, json ve time modülleri
bibo test v12 -v                                           # gövde sınırı, CSRF, for-else, şifre ve dosya yardımcıları, rastgele akışlar
bibo test website -v                                       # Bibo site derlemesi, önizlemeler, kaynaklar, Pages workflow
bibo fmt --check examples/hello.bibo                       # biçimi denetle (bibo fmt değişiklikleri yazar)
bibo lint examples/hello.bibo                               # kullanılmayan ad, ulaşılamayan kod ve gölgeleme uyarıları
python tools/build_package.py                               # dist/ içinde wheel ve sdist üret
bibo lsp                                                   # stdio üzerinde dil sunucusu
python -m unittest tests.test_v21                          # yapılandırılmış hatalar, fmt, LSP, REPL ve fuzz testleri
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
python tools/fuzz.py --iterations 100 --seed 1                    # diferansiyel fuzzing (corpus + üretilen + mutasyon)
ruff check . && mypy                                              # statik lint ve tip denetimi
node tools/test_vscode_extension.js                        # VS Code eklentisi için 16 kontrol
python tools/build_vscode_extension.py                     # dist/bibo-0.8.0.vsix oluştur
python tools/build_installer.py                            # dist/BiboSetup.exe oluştur (ve vsix)
```

Kurulum yapmadan kaynak klasörden çalıştırıyorsan yukarıdaki `bibo` komutlarının yerine `python -m bibo` (Windows'ta `bibo.cmd`) yaz; örneğin `python -m bibo test v08 -v`. `bibo test` komutu `python -m unittest` ile aynı testleri çalıştırır.

Testler aritmetiği, metinleri, değişkenleri, mantığı, `if` / `else if`, `while`, fonksiyonları, closure'ları, kapsamları, `break` / `continue`'yu, listeleri, indekslemeyi, `for` döngülerini, liste fonksiyonlarını, sözdizimi ve çalışma zamanı hatalarını, REPL'i, tüm örnek dosyaları, benchmark çıktılarını ve komut satırını denetler. `tests/test_v06.py` içindeki v0.6 testleri map'leri ve `maps` modülünü, dilimlemeyi, birleşik atamayı, `in` / `not in`, `**`, zincirleme karşılaştırmaları, `try` / `catch` (içinde `break`, `continue`, `return` dahil), varsayılan parametreleri, liste ayırmayı, f-string'leri, üç tırnaklı metinleri, tembel `range` döngülerini, `files`, `args`, `exit`, `is_number`, çağrı zinciri satırlarını, yazım önerilerini ve yeni standart kütüphane yardımcılarını denetler. `tests/test_v07.py` içindeki v0.7 testleri hızlı arka uçla VM'i tüm örnekler, benchmark'lar, hatalar, modül hataları, echo modu ve değerlendirme sırası durumlarında karşılaştırır; 120 belirli rastgele ifadeyi iki motorda dener; Python anahtar kelimesi ve Unicode isimleri, motorun tekrar kullanımını, `--emit-python`, `--vm`, `--python` ve dosyadan sonra gelen tireli argümanları denetler. `tests/test_v08.py` içindeki v0.8 testleri rota map'lerini ve `{name}` parametrelerini, `web.input` sırasını, HTML kaçışını, şablon hatalarını, JSON/form/başlık yanıtlarını, 404/405/500 davranışını, iki motorda gerçek HTTP sunucularını, defter örneğinin dosyaya yazmasını, istemci `web.get`/`web.post`/`web.fetch` işlemlerini ve Python karşılaştırma uygulamasını denetler. `tests/test_v09.py` içindeki v0.9 testleri şablon döngülerini/koşullarını/filtrelerini/kalıtımını/include'ları, şablon hata mesajlarını ve klasör güvenliğini, statik dosyaları ve yol geçişi engelini, çerezleri, imzalı oturumları ve kurcalamayı, flash mesajlarını, `before`/`after` kancalarını, özel 404/500 handler'larını, rota gruplarını ve joker rotaları, multipart yüklemeyi ve kaydetmeyi, SQLite sorgularını/parametrelerini/hatalarını ve tam notes sitesini iki motorda uçtan uca denetler. VS Code eklentisinin `tools/test_vscode_extension.js` dosyasında Node.js ile çalışan 16 kontrolü vardır; başlatıcı seçimini, PATH aramasını, argüman tırnaklamasını, Code Runner kurulumunu ve `.bibo` dosya ikonu katkılarını denetler. Code Runner kurulumu ayrıca VS Code içinde geçici bir profille test edildi (bir `.bibo` dosyası, Code Runner'ın kendi eşlemelerini silmeden `.bibo` çalıştırıcısını alıyor). `tests/test_v10.py` içindeki v1.0 testleri iki motorda yaprak fabrika çağrılarını (argüman hatası, yeniden atama, dallanan fabrikalar ve çağrı içeren fonksiyon döndüren fabrikalar), iki çağrılı özyinelemede paylaşılan derinlik kontrolünün hatalarını ve hızlı launcher komutunu denetler. `tests/test_v12.py` içindeki v0.12 testleri `web.max_body_size` ayarını `web.handle` ve canlı sunucuda (gövdeyi okumadan 413), sınır içindeki multipart yüklemeleri, form/JSON/başlıkta CSRF tokenlarını, şablon `for-else` dalını, şifre hash'leme ve denetlemeyi, `files.is_file` / `is_dir` yardımcılarını, 100 rastgele dil paketi ifadesini ve 40 rastgele finally akışını iki motorda denetler. `tests/test_v11.py` içindeki v0.11 testleri bit düzeyi işlemleri, kümeleri (literal, set(), add/remove/discard, işlemler, döngüler, şablonlar ve hatalar), dilim adımlarını, finally bloklarını (normal akış, hatalar, return/break/continue, exit, iç içe ve REPL satırları) ve json ile time modüllerini denetler. `tests/test_v10.py` içindeki v0.10 testleri `files.make_dir` / `list_dir` / `copy` / `remove`, `web.escape` / `json_parse` / `today`, `bibo run`, `bibo serve`, `bibo test` komutlarını ve hızlı arka uç iyileştirmelerini (yayımlanan üst düzey yereller, çıkarılan int/str yerelleri, doğrudan ve öz-yinelemeli çağrılar, satır içi indeks ve metin hızlı yolları, döngü koşulu tip kontrolünün döngü öncesine alınması ve hata eşdeğerliği) denetler. `tests/test_website.py` içindeki site testleri `docs/website/site.bibo` programını çalıştırıp tüm sayfaları ve yerel bağlantıları, vitrin önizlemelerini ve kopyalanan kaynakları, zaman çizelgesini ve benchmark sayılarını, önizleme betiklerini, kişisel veri bulunmadığını ve Pages iş akışını denetler.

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
| **v2.0.0** | Kırıcı varsayılanlarla major güvenlik ve güvenilirlik sertleştirmesi: zorunlu oturum sırrı, son kullanma ve yenileme, güvenli çerezler, başlık ve fetch sınırları, SQLite işlemleri ve BLOB, geri alınabilir manifest tabanlı kurulum, 670 test, gerçek VS Code Extension Host testi, site denetleyicisi, çalışma zamanı benchmark'ları ve performans kapısı, RSS ve JSON-LD'li veri odaklı blog, VS Code eklentisi 0.7.0 | Bitti |
| **v2.1.0** | Geliştirici araçları: yapılandırılmış hata değerleri ve `raise`, ikili `files` yardımcıları, `bibo fmt`, `bibo lsp`, VS Code eklentisi 0.8.0, REPL devamları ve geçmiş, diferansiyel fuzzing, ruff ve mypy CI, sitede geliştirme sayacı, 699 test | Bitti |
| **v2.2.0** | Proje araçları: `bibo lint`, hazır assertion'lı Bibo test dosyaları, paket klasörleri ve noktalı import'lar, tarayıcı oyun alanı, wheel/sdist paketleme ve paket CI, 713 test | Bitti |
| **v2.9.0** | Platform sürümü: `py`, `process`, `net`, üretim `web.serve`, C yapıştırıcı ve sürücü örneğiyle `native`, `gui`, `media`, `game`, `numeric`, `bibo new`/`doctor`/`build`, `bibo debug`/`profile`, 38 tohumlu fuzz corpus'u, 797 test | Bitti |
| **v2.10.0** | IDE, çevrimdışı belgeler, REPL komutları, performans ve yeni web sitesi | Bitti |
| **v2.11.0** | İki motorda profil, bellek yönetimi, toplu SQLite işlemleri, bölünmüş IDE | Bitti |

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
