# Bibo platform yol haritası: öğrenme dilinden tam kapsamlı dile

Durum: planlama belgesi, 28 Aralık 2026. Hedef sürümler: v2.3.0 - v2.9.0. v3.0.0 bu planın dışındadır.

## 1. Amaç

Bibo v2.2.0; öğrenme, küçük betikler, yardımcı araçlar ve küçük web uygulamaları için bağımlılıksız küçük bir dildir. Dokümantasyonu şu an masaüstü GUI, mobil uygulamalar, 2D/3D oyunlar, ses/video işleme, ağır makine öğrenmesi, sürücü/sistem programlama ve yüksek trafikli üretim web sunucularını "Bibo'nun alanı değil" diye anlatıyor. Bu ifade bugünkü eksik yetenekleri tarif ediyor; dilin kalıcı sınırı değil.

Bu yol haritası bu sınırları somut mimari, sürüm sırası, kabul kriterleri ve testlerle mühendislik işine çeviriyor. v2.9.0 sonrasında bir Bibo programcısı şunları yapıp çalıştırabilmelidir:

- Windows, Linux ve macOS üzerinde masaüstü GUI programları;
- desteklenen bir derleme yoluyla mobil uygulamalar;
- 2D ve 3D oyunlar ve görsel demolar;
- ses ve video işleme araçları;
- yerel hızlandırma kullanan sayısal ve makine öğrenmesi iş yükleri;
- kullanıcı alanında sistem araçları, yerel kütüphane bağları ve yerel eklentiler; çekirdek modu veya sürücüye yakın kod için belgelenmiş C yolu;
- TLS, gerçek eşzamanlılık, düzgün kapanma ve harici worker seçeneği olan yüksek trafikli web servisleri.

## 2. İlkeler

1. **Zorunlu bağımlılık yok.** Çekirdek yorumlayıcı ve dahili modüller hâlâ yalnızca standart kütüphaneyle Python 3.10+ üzerinde çalışır. İsteğe bağlı paketler (PySide6, Kivy, pygame, NumPy, PyTorch, FFmpeg, Gunicorn, Waitress vb.) Bibo'yu çalıştırmak için hiçbir zaman zorunlu olmaz.
2. **İki motor eşit kalır.** Her yeni hazır fonksiyon veya modül hem hızlı Python arka ucunda hem referans VM'de aynı sonucu ve hata mesajını verir. Testler aynı kaynağı iki motorda çalıştırır.
3. **Yerel güç açık rızayla gelir.** `py`, `process`, `native` veya `net` importu kaynakta görünür. Dosya okuyabilen, süreç başlatabilen, soket açabilen veya yerel kütüphane çağırabilen kod bunu dosyanın başında söyler.
4. **Dürüst iddialar.** "Mümkün" demek için API, dokümantasyon, çalıştırılabilir örnek ve test gerekir. "Üretim" demek için ölçülmüş eşzamanlılık, zaman aşımları, limitler, TLS ve düzgün kapanma gerekir. Harici araç zincirleri ve hesaplar (Android SDK, uygulama mağazaları, çekirdek derleme araçları, PyPI) ön koşul olarak açıkça yazılır.
5. **Anlamsal sürümleme.** v2.3 - v2.9 arası her minor sürüm geriye uyumludur. Kırıcı temizlikler v3.0.0'ı bekler; bu planda v3.0.0'a dokunulmaz.
6. **Küçük çekirdek, geniş erişim.** Bibo Qt, OpenGL, FFmpeg, BLAS veya Linux çekirdeğini yeniden yazmaz. Platform ve Python ekosistemi üzerine temiz köprüler ve ince, iyi test edilmiş kolaylık modülleri sağlar.
7. **Güvenlik varsayılmaz, yazılır.** Köprü ve FFI modülleri çalışan sürecin tüm izinlerini verir. Bibo'nun kum havuzu yoktur. Güvenilmeyen kod işletim sistemi kum havuzu ister; mevcut `files` modülüyle aynı kural.

## 3. Mevcut durum (v2.2.0)

- Çalışma zamanı: lexer, parser, bytecode derleyici, referans yığın VM ve hızlı Python arka ucu; üçüncü taraf importu olmayan yaklaşık 13.600 satır Python.
- Standart kütüphane: Bibo ile yazılmış on modül (`math`, `text`, `lists`, `random`, `maps`, `files`, `json`, `time`, `web`, `sqlite`) ve düşük seviyeli parçalar için tembel yüklenen Python yardımcıları.
- Web: rota map'leri, şablonlar, oturumlar, çerezler, CSRF yardımcıları, parola hash'i, dosya yükleme, statik dosyalar, SQLite ve HTTP istemcisi. Sunucu düz HTTP'dir ve thread'li modda bile işleyici çağrılarını sıraya sokar.
- Araçlar: `bibo run`, `bibo serve`, `bibo test`, `bibo fmt`, `bibo lint`, `bibo lsp`, VS Code eklentisi 0.8.0, tarayıcı playground'u, Windows kurulumu, wheel ve sdist.
- Bugün olmayanlar: FFI, alt süreçler, soketler, TLS sunucusu, yerel GUI, oyun döngüsü ve girdi, ses/video aygıtları ve kodekler, sayısal diziler ve GPU tensörleri, mobil paketleme, debugger ve profiler, üretim worker yönetimi.

## 4. Alan alan eksik analizi

| Alan | v2.2.0'daki engel | Çözümleyici | Hedef sürüm | Kabul kriteri |
|---|---|---|---|---|
| Masaüstü GUI | Pencere, widget veya olay API'si yok | Tkinter/PySide6/PyQt için `py` köprüsü ve isteğe bağlı `gui` yardımcıları | v2.3 köprü, v2.6 yardımcılar | Düğme geri çağrılı bir pencere uygulaması Windows, Linux ve macOS'ta çalışır |
| Mobil uygulamalar | Dokunma olayı ve mobil paketleme yok | Kivy/BeeWare için `py` köprüsü, proje şablonu ve derleme sarmalayıcısı | v2.3 köprü, v2.8 paketleme | Buildozer ve Android SDK varsa şablon Android APK üretir |
| 2D/3D oyunlar | Ekran, girdi, ses veya GPU erişimi yok | pygame/ModernGL/Panda3D için `py` köprüsü, Tkinter Canvas yedeği, oyun döngüsü zamanlaması ve vektör yardımcıları | v2.3 köprü, v2.6 araç seti | Pong ve dönen 3D küp örnekleri örnek galerisinden çalışır |
| Ses/video | Yalnızca ham bayt listeleri ve dosyalar | `wave`, `sounddevice`, PyAV/OpenCV için `py` köprüsü; FFmpeg için `process`; `media` yardımcıları | v2.3 köprü, v2.4 süreç, v2.6 yardımcılar | WAV tonu üretilip okunur; FFmpeg/OpenCV kuruluysa dönüştürme veya kare çıkarma yapılır |
| Ağır makine öğrenmesi | Dizi, tensör veya GPU yok | NumPy/PyTorch dizileri için öğe öğe kopyalamayan `py` tanıtıcıları; `numeric` yardımcıları | v2.3 köprü, v2.7 sayısal | NumPy ile matris çarpımı; PyTorch kuruluysa küçük bir eğitim adımı |
| Sürücüler ve sistem | FFI, süreç veya soket yok | `py` köprüsü (ctypes), birinci sınıf `native` FFI, `process`, `net`, C yapıştırıcı üreticisi ve dokümanlar | v2.3 köprü, v2.4 süreç/ağ, v2.5 native | libc/kernel32 çağırma, ctypes yapıları, paylaşılan kütüphane yükleme, süreç başlatma, TCP soketi; çekirdek modu sürücüler harici C araç zinciriyle |
| Yüksek trafikli üretim web | Tek süreç, sıraya sokulmuş işleyiciler, TLS yok, keep-alive yok, worker modeli yok | `web` üretim çalışma zamanı: worker süreçleri, TLS, keep-alive, zaman aşımları, proxy başlıkları, düzgün kapanma, WSGI adaptörü | v2.4 | Yavaş istekler worker'larda üst üste biner; TLS el sıkışması geçer; 1.000 istekli yük testi geçer; WSGI adaptörü Waitress veya Gunicorn altında çalışır |
| Araçlar ve başlangıç | Proje şablonu, bağımlılık doktoru ve debugger yok | `bibo new`, `bibo doctor`, debugger/profiler tasarımı, örnek galerisi | v2.8 ve v2.9 | Şablondan yeni proje çalışır ve testlerini geçer; doctor isteğe bağlı yetenekleri raporlar |

### 4.1 Masaüstü GUI

En hızlı yol Python köprüsüdür. Tkinter Windows ve macOS resmi Python kurulumlarında gelir, Linux'ta `python3-tk` paketiyle kurulur; PySide6, PyQt6 ve Kivy yerel widget veya mobil arayüz sağlayan isteğe bağlı paketlerdir. Köprü modülleri, sınıfları, metotları, anahtar kelimeli argümanları, sabitleri ve geri çağrıları sunar. Tkinter'ın `mainloop` çağrısı Python'daki gibi yorumlayıcıyı bloklar; geri çağrılar `engine.call_function` üzerinden Bibo'ya geri döner.

v2.6'daki ince `gui` modülü küçük araçların yüzde 90'ının ihtiyaç duyduğu Tkinter alt kümesini sarar (pencere, etiket, düğme, giriş, metin, liste kutusu, grid, diyalog, zamanlayıcı) ve Tk yoksa kurulum ipucuyla net hata verir. Daha büyük araç setleri her widget için sarmalayıcı beklemeden `py.load` ile kullanılabilir.

### 4.2 Mobil uygulamalar

Bibo CPython üzerinde çalıştığı için desteklenen mobil yol Python mobil araç zinciridir: Android ve iOS için Buildozer'lı Kivy veya yerel widget'lar için Briefcase'lı BeeWare/Toga. Köprü Kivy özelliklerine, widget'lara, Clock zamanlayıcılarına ve depolama API'lerine tam erişim verir. v2.8'deki `bibo new mobile` şablonu ve `bibo doctor` Java, Android SDK, NDK ve Buildozer varlığını kontrol eder; `tools/mobile_build.py` harici araç zincirini çağırır. Kod imzalama, uygulama mağazası hesapları ve sağlama profilleri her dilde olduğu gibi harici ön koşuldur.

### 4.3 2D ve 3D oyunlar

- 2D: köprüyle pygame (SDL2) veya ek paket istemeyen küçük oyunlar için Tkinter Canvas. Girdi, yüzeyler, sprite'lar, ses ve yazı tipleri tanıtıcı olarak tutulan pygame nesneleridir.
- 3D: köprüyle ModernGL (OpenGL 3.3+), Panda3D veya Ursina. Bibo tamponları ve matrisleri tanıtıcı olarak geçirir; köşe başına Python döngüsü olmaz.
- v2.6 çekirdek eklemeleri: kare zamanlaması için `time.clock` zaten var; `math` vektör yardımcıları veya ayrı `game` modülü `vec2`, `vec3`, `mat4`, lerp ve clamp ekler; şablonlarda sabit adımlı oyun döngüsü ve başsız test modu bulunur.
- Performans kuralı: oyun mantığı Bibo'da çalışır; köşe tamponları, fizik ve shader işi tanıtıcı olarak tutulan yerel kütüphanelerde kalır.

### 4.4 Ses ve video

- Ses üretimi ve WAV G/Ç köprüyle standart kütüphanede (`wave`, `struct`, `array`) çalışır; testler sinüs tonu üretip dosya başlığını ve örnek sayısını doğrular.
- Mikrofon, hoparlör ve düşük gecikmeli çalma isteğe bağlı `sounddevice` veya `pygame.mixer` kullanır; `bibo doctor` bunları raporlar.
- Video ve kodek işi v2.4'teki `process` modülüyle FFmpeg'e devredilir (kabuk yok, argv listesi); v2.6'daki `media` yardımcıları probe, dönüştürme, küçük resim ve kare çıkarmayı sarar. Köprüyle OpenCV ve PyAV kamera ve kare işlemeyi kapsar.
- Saf Bibo kodek uygulaması planlanmıyor; kodekleri sıfırdan yazmak dilin mantıklı kullanımı değil.

### 4.5 Ağır makine öğrenmesi

- NumPy dizileri ve PyTorch tensörleri Python tanıtıcısı olarak tutulur; `py.call` dilimleri, matrisleri ve toplu verileri referansla geçirir. Bibo yalnızca skalerleri ve küçük özet değerlerini kendi değerlerine çevirir.
- v2.3 köprüsü bayt tamponları için kopyasız yol ekler: Bibo bayt listesi `bytes` olur; tanıtıcılar `memoryview` ve buffer protokolü nesnelerini açar.
- v2.7 `numeric` diziler için yardımcı çağrılar ekler (shape, dtype, reshape, matmul, sum, mean, softmax, gradyan adımı); kurulu arka uca yönlendirir, hiçbiri yoksa kurulum ipucu verir. Küçük öğretici örnekler için saf Python yedeği vardır.
- GPU eğitimi ve büyük modeller kullanıcının CUDA/ROCm veya Metal çalışma zamanını gerektirir; Bibo bunu paketlemez.

### 4.6 Sürücüler ve sistem programlama

- v2.3 köprüsü `ctypes` yükler ve her C ABI fonksiyonunu çağırır: `CDLL`, `argtypes`, `restype`, yapılar, birlikler, işaretçiler, geri çağrılar, `errno`. Bu, işletim sistemi API'lerini (Win32, POSIX), donanım SDK DLL/paylaşılan kütüphanelerini, seri ve USB kütüphanelerini ve kullanıcı alanı sürücü arayüzlerini kapsar.
- v2.5 `native` bunu birinci sınıf yapar: tipli tanıtıcılar, `load`, `func`, `struct`, `buffer`, `pointer`, `callback`, `errno` ve daha güvenli yaşam döngüsü kuralları. Kütüphane derlenmiş bir yapıştırıcı gerektirdiğinde `bibo cstub` veya belgelenmiş şablon C kodunu üretir.
- Çekirdek modu sürücüler saf Bibo'dan üretilemez: C veya Rust, çekirdek başlıkları, imzalama ve ayrıcalıklı kurulum gerekir. Belgelenen yol, küçük bir C sürücüsü ve onu `native` ile `DeviceIoControl` veya `ioctl` üzerinden yöneten bir Bibo kullanıcı alanı aracıdır. Plan kullanıcı alanı sistem programlamasını tamamen mümkün kılar ve sürücülere gerçek, belgelenmiş bir köprü verir; Python üzerinde çalışan bir yorumlayıcının ring 0'da koşacağını iddia etmez.

### 4.7 Yüksek trafikli üretim web

Mevcut `web.serve` bir öğrenme sunucusudur. v2.4 basit API'yi bozmadan üretim modu ekler:

- **Worker'lar:** `web.serve(app, port, host, {options})` veya `bibo serve app.bibo --workers N --tls-cert cert.pem --tls-key key.pem --behind-proxy --access-log --graceful-timeout 15`. Her worker kendi Bibo motoru olan ayrı bir süreçtir; paylaşılan durum SQLite ve imzalı oturum dosyalarından geçer, tıpkı paylaşımsız WSGI dağıtımı gibi. Ana süreç soketi bağlar, worker'ları başlatır, çökeni yeniden başlatır ve SIGTERM/SIGINT'i düzgün kapanmaya iletir.
- **HTTP:** keep-alive bağlantıları, istek satırı ve başlık limitleri, gövde limitleri, yavaş istemci zaman aşımları, chunked aktarım reddi, doğru 405/413/431/503 yanıtları, yalnızca `behind_proxy` açıkken `X-Forwarded-For` ve `X-Forwarded-Proto` işleme, yapılandırılmış erişim günlükleri.
- **TLS:** Python `ssl` modülü; yapılandırılabilir sertifika, anahtar, en düşük sürüm ve isteğe bağlı istemci sertifikası doğrulaması. Sertifika temini paketle gelmez.
- **WSGI adaptörü:** `web.wsgi(app)` bir WSGI callable döndürür; aynı uygulama harici worker modeli isteyen Gunicorn, uWSGI veya Waitress altında çalışır.
- **Limit ve gözlemlenebilirlik:** istek sayaçları, sağlık kontrolü rota yardımcısı, rota başına zaman aşımı ve 1, 2, 4 worker için gecikme ve verimi ölçen `tools/bench_web.py`.
- Kabul: iki worker ile iki adet 0,5 s'lik istek 0,8 s altında biter; kendinden imzalı test sertifikasıyla TLS el sıkışması çalışır; 1.000 sıralı istek sıfır hatayla 200 döner; SIGTERM devam eden istekleri boşaltıp çıkar.

## 5. Hedef mimari

```
Bibo kaynağı
  -> lexer/parser/compiler (değişmeyen çekirdek)
  -> hızlı arka uç veya VM (iki motor)
       -> Bibo ile yazılmış standart kütüphane (bibo/lib/*.bibo)
            -> bibo/*module.py içinde tembel Python yardımcıları
                 -> isteğe bağlı yerel/ekosistem katmanı
                      py      : kurulu her Python modülü (Tk, Kivy, pygame, NumPy, PyTorch, ...)
                      process : FFmpeg, Buildozer, git gibi harici programlar
                      net     : servisler ve istemciler için soketler ve TLS
                      native  : ctypes FFI, yapılar, tamponlar, geri çağrılar
                      web     : üretim sunucusu, TLS, worker'lar, WSGI adaptörü
                      media   : ses/video/görüntü yardımcıları (isteğe bağlı arka uçlar)
                      numeric : dizi ve tensör yardımcıları (isteğe bağlı arka uçlar)
```

### 5.1 Köprü çekirdeği (`py`, v2.3.0)

- API: `load`, `available`, `attr`, `set_attr`, `call` (konumsal liste ve anahtar kelime map'i), `invoke`, `item`, `set_item`, `callback`, `release`, `describe`.
- Değerler: Python `None`, bool, int, float ve str doğrudan eşlenir; list ve tuple Bibo listesi olur; bytes, bytearray ve memoryview bayt listesi olur; set'ler Bibo set'i olur; metin anahtarlı dict'ler Bibo map'i olur; geri kalan her şey (modüller, sınıflar, örnekler, callable'lar, metin dışı anahtarlı dict'ler, iterator'lar) opak tanıtıcı olur.
- Tanıtıcılar süreç genelinde iş parçacığı güvenli bir kayıt defteriyle desteklenen `{"__py_handle__": id}` map'leridir. `py.release` tanıtıcıyı siler. Eski tanıtıcıda hata Bibo çalışma zamanı hatasıdır.
- Python API'lerine geçirilen Bibo fonksiyonları Python callable'ı olarak sarılır; anahtar kelimeli argüman kabul etmez. Python istisnaları işlem, istisna türü ve mesajla `BiboRuntimeError` olur.
- `py.available(name)` isteğe bağlı arka uç kodu yazmanın desteklenen yoludur; paket yoksa program çökmez.

### 5.2 Süreç ve ağ (`process`, `net`, v2.4.0)

- `process.run(argv, options)`, tanıtıcı döndüren `process.start`, `process.wait`, `process.kill`, `process.stdout`, `process.stderr`, ortam ve çalışma klasörü map'leri. Varsayılan kabuk yok; `shell: true` açık ve belgelenmiş bir seçenektir.
- `net.tcp_listen`, `tcp_accept`, `tcp_connect`, `send`, `recv`, `close`, `udp_socket`, `tls_context`, `tls_wrap`; zaman aşımları ve bayt listesi verisiyle. Bunlar özel protokolleri, yerel servisleri ve üretim web testlerini çalıştırır.
- İki modül de yalnızca standart kütüphaneyi (`subprocess`, `socket`, `ssl`, `selectors`) kullanır ve iki motorda test edilir.

### 5.3 Yerel FFI (`native`, v2.5.0)

- `native.load(path veya null)`, `native.function(lib, name, restype, argtypes, calling_convention)`, `native.struct(fields)`, `native.new(struct_handle)`, `native.read`, `native.write`, `native.buffer`, `native.pointer`, `native.callback`, `native.errno`, `native.free`.
- `ctypes` üzerine ince tipli sarmalayıcılar; ham işaretçiler opak tanıtıcıdır. `memory` görünümü Bibo'nun bayt listelerinin tamponlardan okunup yazılmasını sağlar.
- Derlenmiş yapıştırıcı isteyen ekipler için `examples/native/` altında C şablonu ve belgelenmiş sürücü iş akışı (C çekirdek sürücüsü + Bibo kontrol aracı).

### 5.4 Üretim web (v2.4.0)

- Öğrenme için mevcut basit `web.serve(app, port, host, threaded)` davranışı korunur.
- Seçenek map'i, üretim çalıştırıcı modülü (`bibo/webserver.py`), TLS, keep-alive, erişim günlükleri, worker denetimi ve `web.wsgi` eklenir.
- Paylaşımsız kural belgelenir: işleyiciler bellekteki global değişkenlere değil SQLite'a ve imzalı oturum dosyalarına güvenebilir.
- CI'ya ölçümler ve tutucu eşikli yük testleri eklenir.

### 5.5 Medya, grafik ve GUI (v2.6.0)

- `gui`: pencereler, widget'lar, diyaloglar ve zamanlayıcılar için Tkinter sarmalayıcısı; Tk yoksa net hata.
- `media`: WAV okuma/yazma yardımcıları ve FFmpeg süreç sarmalayıcıları (probe, dönüştürme, küçük resim, ses çıkarma) ve kullanılabilirlik kontrolleri.
- `game`: sabit adımlı döngü, `vec2`, `vec3`, `mat4` yardımcıları ve pygame/ModernGL şablonları.
- Örnekler: `hello_gui.bibo`, `pong.bibo`, `cube3d.bibo`, `wav_tone.bibo`, `video_thumbnail.bibo`.

### 5.6 Sayısal ve makine öğrenmesi (v2.7.0)

- `numeric`: `backend()`, `array(data, dtype)`, `shape`, `reshape`, `matmul`, `sum`, `mean`, `softmax`, `gradient_step`, `to_list`.
- Arka uçlar: NumPy, tensörler ve otomatik türev için isteğe bağlı PyTorch, küçük öğretici örnekler için saf Python yedeği. Her arka uç kontrolü `py.available` kullanır; yoksa kurulum komutunu listeleyen net hata verir.
- Örnekler: `linear_regression.bibo`, `mnist_mlp.bibo` (NumPy), `torch_train_step.bibo` (isteğe bağlı PyTorch).

### 5.7 Paketleme, şablonlar ve araçlar (v2.8.0 ve v2.9.0)

- `bibo new <tür> <klasör>` şablonları: `cli`, `web`, `api`, `gui`, `game2d`, `game3d`, `mobile`, `ml`.
- `bibo doctor` Python sürümünü, isteğe bağlı paketleri, Tk'yı, FFmpeg'i, derleyicileri ve Android araçlarını kontrol eder ve her yeteneğin neye ihtiyacı olduğunu raporlar. Sır aramaz, izinsiz kurulum yapmaz.
- `bibo serve` üretim bayrakları; PyInstaller, Kivy/Buildozer ve Briefcase kuruluysa `bibo build` sarmalayıcıları.
- v2.9.0: debugger/profiler tasarımı ve ilk uygulaması (`bibo debug` VM üzerinden kesme noktaları, `bibo profile` çağrı sayıları ve süreler), genişletilmiş fuzzing, benchmark paketi, son yetenek matrisi ve dokümantasyon denetimi.

## 6. Sürüm planı

### v2.3.0: Python birlikte çalışabilirliği ve isteğe bağlı ekosistem (devam ediyor)

Durum (28 Aralık 2026): `main` üzerinde uygulandı ve push edildi (`c413f92`, test düzeltmesi `489c8c2`); sürüm etiketi, CHANGELOG kaydı, blog yazısı ve release varlıkları henüz kesilmedi.

Çıktılar: `py` modülü, iki motor testleri, iki dilli dokümanlar, Tkinter GUI, ctypes, WAV ses, NumPy matematik ve pygame başsız duman testi için çalıştırılabilir örnekler, LSP modül dokümanları, README sayı güncellemeleri.
Çıkış kriteri: mevcut tüm testler geçer; yeni testler iki motorda geçer; örnekler bu makinede çalışır; paket yoksa isteğe bağlı testler temiz atlanır; yeni zorunlu bağımlılık yok.

### v2.4.0: Süreç, ağ ve üretim web

Durum (28 Aralık 2026): `main` üzerinde uygulandı (`bibo/processmodule.py`, `bibo/netmodule.py`, `bibo/webserver.py`, `tools/bench_web.py`, testler `tests/test_v24.py`, dokümanlar `docs/tr/surec-ve-ag.md` ve `docs/tr/web.md`): TLS, paralel istek thread'leri, çökünce yeniden başlatan ve sinyali düzgün ileten çok süreçli worker'lar, HTTP/1.1 keep-alive, istek zaman aşımları, proxy başlıkları, yapılandırılmış erişim günlükleri, SIGINT/SIGTERM/SIGBREAK ile düzgün kapanma, `web.wsgi` callable tanıtıcısı ve HTTP yük ölçüm aracı. Sürüm etiketi ve varlıkları henüz kesilmedi.

Çıktılar: `process`, `net`, `web` üretim seçenekleri, TLS, keep-alive, worker denetimi, WSGI adaptörü, yük testi ve ölçümler, dokümanlar.
Çıkış kriteri: eşzamanlılık, TLS, düzgün kapanma, 1.000 istekli yük testi ve WSGI sunucu testi geçer; öğrenme sunucusu davranışı değişmez.

### v2.5.0: Yerel sistemler ve FFI

Durum (28 Aralık 2026): `native` `main` üzerinde uygulandı (`bibo/nativemodule.py`, `bibo/lib/native.bibo`, testler `tests/test_v25.py`, dokümanlar `docs/tr/yerel-ffi.md`): kütüphane yükleme, dönüş ve argüman türleriyle fonksiyon bildirimi, yapılar, işaretçiler, diziler, tamponlar, geri çağrılar, ham değer okuma/yazma ve errno iki motorda. C yapıştırıcı şablonu ve sürücü kontrol aracı örneği kaldı.

Çıktılar: `native` modülü, C şablonu, sürücü kontrol aracı örneği, dokümanlar.
Çıkış kriteri: libc ve kernel32 fonksiyonlarını çağırma, yapı ve geri çağrı kullanımı, paylaşılan kütüphane yükleme, kullanıcı alanı aygıt sorgu örneği; testler Windows ve Linux'ta geçer.

### v2.6.0: GUI, grafik, ses ve video

Durum (28 Aralık 2026): `gui` (Tkinter widget'ları, yerleşim, diyaloglar, zamanlayıcılar), `media` (WAV okuma/yazma/ton, FFmpeg sarmalayıcıları, prob ayrıştırıcı) ve `game` (`vec2`, `vec3`, matrisler, sabit adımlı biriktirici ve döngü) `main` üzerinde uygulandı; `math` trigonometri fonksiyonları eklendi, testler `tests/test_v26.py`, örnekler `examples/gui`, `examples/media`, `examples/game`, dokümanlar `docs/tr/gui-medya-oyun.md` içinde. Çizim hâlâ `py` ile yüklenen pygame/ModernGL/Panda3D üzerinden; özel oyun şablonları v2.8.0 ile gelecek.

Çıktılar: `gui`, `media`, `game` modülleri, örnekler ve şablonlar, başsız test modları, dokümanlar.
Çıkış kriteri: Tkinter örneği CI'da xvfb altında çalışır; pygame Pong başsız duman testi geçer; WAV tonu doğrulanır; FFmpeg sarmalayıcısı FFmpeg varsa test edilir, yoksa ipucuyla atlanır.

### v2.7.0: Sayısal ve makine öğrenmesi

Durum (28 Aralık 2026): `numeric` `main` üzerinde uygulandı (`bibo/numericmodule.py`, `bibo/lib/numeric.bibo`, testler `tests/test_v27.py`, dokümanlar `docs/tr/sayisal-ml.md`): saf Python 1D/2D yedeği, NumPy ve PyTorch arka uç yolları; array, zeros, ones, shape, dtype, tolist, item, matmul, dot, add, subtract, multiply, scale, transpose, sum, mean, softmax ve gradient_step; örnekler `examples/numeric` altında. PyTorch isteğe bağlıdır ve yalnızca kuruluysa test edilir; NumPy yoksa NumPy testleri atlanır.

Çıktılar: `numeric` modülü, NumPy ve isteğe bağlı PyTorch arka uçları, örnekler, ölçüm notları.
Çıkış kriteri: matris çarpımı, doğrusal regresyon ve softmax NumPy sonuçlarıyla doğrulanır; PyTorch yoksa test atlanır; saf Python yedeği geçer.

### v2.8.0: Mobil ve paketleme

Durum (28 Aralık 2026): `bibo new`, `bibo doctor` ve `bibo build desktop|mobile` `main` üzerinde uygulandı (`bibo/devtools.py`, `bibo/__main__.py` CLI bağlantısı, testler `tests/test_v28.py`, dokümanlar `docs/tr/proje-araclari.md`): sekiz şablon (`cli`, `web`, `api`, `gui`, `game2d`, `game3d`, `mobile`, `ml`), `--json` ve `--strict` destekli ortam raporu, proje `.bibo` modüllerini ve `bibo/lib` dizinini paketleyen PyInstaller tek dosya masaüstü sarmalayıcısı, `--dry-run` ve `--release` destekli Buildozer ve Briefcase mobil sarmalayıcıları. Sahte PyInstaller/Buildozer/Briefcase araçları çağrılan komutları ve çıkış kodu davranışını doğrular; PyInstaller 6.20 ile `cli` şablonunun gerçek derlemesi Windows'ta argüman alan çalışan bir `DesktopDemo.exe` üretti. Buildozer/Briefcase ve Kivy bu ortamda kurulu değil, gerçek APK/IPA derlemeleri harici araçlara bağlı.

Çıktılar: `bibo new` şablonları, `bibo doctor`, mobil ve masaüstü paketleme sarmalayıcıları, dokümanlar.
Çıkış kriteri: her şablon oluşturulur, çalışır ve duman testini geçer; doctor eksik araçları doğru raporlar; Kivy/Buildozer sarmalayıcı testleri harici komutları taklit eder, araç yoksa atlanır.

### v2.9.0: Debugger, profiler ve sağlamlaştırma

Durum (28 Aralık 2026): `bibo debug` ve `bibo profile` `main` üzerinde uygulandı (`bibo/debugger.py`, `bibo/vm.py` kancaları, `bibo/__main__.py` CLI bağlantısı, testler `tests/test_v29.py`, dokümanlar `docs/tr/hata-ayiklama-profiler.md`). Hata ayıklayıcı referans VM'de ana dosyada satır kesme noktaları, `step`, `next`, `continue`, `print`, `locals`, `globals`, `bt`, `list`, `clear`, `breakpoints`, `help` ve `quit` komutlarıyla çalışır; kesme noktaları ve adımlama içe aktarılan modüllerde de çalışır. Profiler Bibo fonksiyonu başına çağrı, toplam süre, kendi süresi ve ortalama süreyi `--sort`, `--limit`, `--json` ve tablo çıktısıyla raporlar. Fuzz corpus'u 20 tohumdan 38 tohuma çıktı: bit düzeyi işlemler, dilimler, kümeler, closure'lar, açma, zincirleme karşılaştırmalar, artırılmış atama, f-string'ler, `finally` akışları, hata izleri, üst mertebeden fonksiyonlar, `math` ve `numeric`. `tools/fuzz.py --iterations 40 --seed 7` 78 durumu geçti; CI her push'ta 120 üretilmiş/değiştirilmiş durum çalıştırır. Denetim notları: VM kancaları varsayılan olarak `None`'dır ve normal çalıştırmada komut başına yalnızca bir `None` kontrolü ekler, zamanlama yapmaz; hata ayıklayıcı ve profiler yalnızca standart kütüphaneyi kullanır, kimlik bilgisi yazdırmaz veya saklamaz, `quit` ve çıkış kodları testlerle kapsanmıştır; `process` varsayılan olarak `shell=false` kullanır, `native` sandbox'sız güven modelini belgeler, web sunucusu v2.0/v2.4 güvenli varsayılanlarını korur. C yapıştırıcı şablonu ve sürücü kontrol aracı (ikisi de kullanıcı alanı taklidi ve derleyici varsa derleyen testlerle) v2.5.0 sistem iş akışını tamamlar.

Çıktılar: `bibo debug`, `bibo profile`, genişletilmiş fuzz corpus'u, performans ve güvenlik denetimleri, son yetenek matrisi.
Çıkış kriteri: kesme noktaları ve adımlama VM'de çalışır; profiler fonksiyon başına süre ve çağrı raporlar; tüm testler Windows, Linux ve macOS'ta yeşildir; dokümanlarda örneği veya belgelenmiş harici ön koşulu olmayan "yapılamaz" iddiası kalmaz.

## 7. Test ve CI stratejisi

- Dile görünen her yeni testi iki motorda çalıştırıp sonuçları karşılaştır.
- İsteğe bağlı arka uç testlerini çalışma zamanı kullanılabilirlik kontrolüyle (`py.available`) işaretle ve net gerekçeyle atla; CI Linux'ta bir isteğe bağlı paket seti (Tk, pygame, NumPy) kurar, Windows/macOS matrisi yalnızca standart kütüphaneyle kalır.
- Tk için sanal ekran (xvfb), pygame için SDL dummy sürücüsü kullan.
- FFmpeg sarmalayıcı testleri yalnızca `ffmpeg` PATH'teyse çalışır; sarmalayıcı mantığı sahte bir çalıştırılabilirle birim test edilir.
- Web sunucusu için performans kapıları korunur, mevcut benchmark'larda gerileme olmaz.
- Her sürümde `tools/release_check.py`, `tools/quality_check.py` ve site testleri geçer; belgelenen test, satır ve dosya sayıları kodla aynı commit'te güncellenir.

## 8. Güvenlik ve risk kaydı

| Risk | Önlem |
|---|---|
| Python köprüsü ve FFI sürecin tüm izinlerini verir | Açık import, dokümantasyon, kum havuzu vaadi yok, kod incelemesi, tanıtıcı doğrulama, serbest bırakma |
| Yerel kütüphane yorumlayıcıyı çökertir | ctypes sarmalayıcıları ince tutulur, çökmeler süreç düzeyi hata olarak belgelenir, testler alt süreçte çalıştırılır |
| Üretim web yanlış yapılandırması (TLS yok, açık proxy başlıkları) | Güvenli varsayılanlar (`127.0.0.1`, düz HTTP, `behind_proxy` yoksa forwarded başlıkları yok), kendinden imzalı sertifikayla TLS testleri, net başlangıç günlüğü |
| Worker modeli durumu yanlış paylaşır | Paylaşımsız dokümantasyon, SQLite ve imzalı oturum dosyaları, bellek içi global uyarısı, çok worker'lı testler |
| İsteğe bağlı bağımlılık kayması | `available` kontrolleri, dokümanlarda sürüm sabitleme, kurulum ipuçları, paketli ve paketsiz testler |
| Mobil/masaüstü paketleme büyük SDK ister | Şablonlar ve doctor kontrolleri, sahte komut testleri, belgelenmiş ön koşullar, otomatik indirme yok |
| Çekirdek sürücüleri güvensiz ve işletim sistemine özgü | `examples/native/driver` içinde C sürücü iskeleti ve Bibo kontrol aracı örneği, saf Bibo çekirdek modu iddiası yok, imzalama ve kurulum depo dışında kalır |
| Köprü geri çağrıları yabancı thread'de çalışır | Belgelenir; testler aynı thread'de geri çağrı geçirir; thread güvenli motor havuzu gelecek işi olarak kalır ve v2.9.0 diliminin parçası değildir |

## 9. v2.9.0 sonrası yetenek matrisi

| Yetenek | Sonuç | Harici ön koşullar |
|---|---|---|
| Masaüstü GUI | `py` ve `gui` yardımcılarıyla mümkün | Tk (çoğu Python kurulumunda gelir) veya PySide6/PyQt6 |
| Mobil uygulamalar | Kivy/BeeWare şablonlarıyla mümkün | Buildozer + Android SDK/NDK veya Briefcase + Xcode; mağaza hesapları |
| 2D/3D oyunlar | pygame/ModernGL/Panda3D ve Tk Canvas yedeğiyle mümkün | 3D için pygame veya ModernGL/Panda3D; OpenGL sürücüsü |
| Ses/video | `wave`, `process` + FFmpeg, PyAV/OpenCV ile mümkün | FFmpeg çalıştırılabiliri, isteğe bağlı sounddevice/OpenCV |
| Ağır makine öğrenmesi | NumPy/PyTorch/JAX tanıtıcılarıyla mümkün | NumPy, PyTorch veya başka arka uç; istenirse GPU çalışma zamanı |
| Sistem programlama | Kullanıcı alanı yerel kod `native` ile tamamen mümkün; çekirdek sürücüleri C sürücü + Bibo kontrol aracıyla | Derlenmiş yapıştırıcı veya sürücü için C derleyicisi ve işletim sistemi SDK'sı |
| Yüksek trafikli web | TLS, worker, keep-alive ve düzgün kapanmalı dahili üretim sunucusu; harici WSGI sunucuları destekli | Sertifikalar; harici süreç yönetimi için Gunicorn/Waitress |
| Hata ayıklama, profiler, test | Yerleşik VM hata ayıklayıcı (`bibo debug`), fonksiyon profiler'ı (`bibo profile`), 38 tohumlu diferansiyel fuzzer, proje şablonları, `bibo doctor`, `bibo build` | Yalnızca geliştirici araçları; hata ayıklayıcı ve profiler referans VM'de çalışır |
| Zorunlu bağımlılık yok | Korunur | Çekirdek için hiçbiri |

## 10. Hemen v2.3.0 uygulama planı

1. Tanıtıcı kayıt defteri, dönüşümler, geri çağrılar ve hata eşlemesiyle `bibo/pymodule.py` ekle.
2. Özel hazır fonksiyonları `bibo/runtime.py` içine kaydet ve `bibo/lib/py.bibo` genel modülünü ekle.
3. `py` modülünü LSP modül dokümanlarına ekle.
4. İki motoru kapsayan `tests/test_v23.py` ekle: import, öznitelik, konumsal ve anahtar kelimeli çağrı, öğe erişimi, geri çağrı, dönüşümler, eski tanıtıcı, eksik modül, isteğe bağlı standart kütüphane demoları (mevcutsa tkinter, wave tonu, ctypes) ve kuruluysa isteğe bağlı NumPy doğrulaması.
5. GUI, oyun, ses, ML, yerel ve üretim web tarifleriyle `docs/python-interop.md` ve `docs/tr/python-koprusu.md` ekle.
6. `examples/interop/` altına çalıştırılabilir örnekler ekle ve bu makinede doğrula.
7. README sayılarını ve `tools/release_check.py` beklentilerini güncelle, böylece mevcut sürüm kontrolleri yeşil kalsın; tüm test paketini, kalite kontrolünü ve sürüm kontrolünü çalıştır.
