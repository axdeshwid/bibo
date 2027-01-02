# Bibo 2.9.0 sürüm notları

Bibo kendi söz dizimi, derleyicisi, sanal makinesi ve standart kütüphanesi olan bir programlama dilidir. Çalışma ortamı Python gerektirir. 2.9.0, v2.3.0 - v2.9.0 platform kilometre
taşlarını tek bir geriye dönük uyumlu minor sürümde toplar. Bibo'nun daha önce
uygun olmadığı söylenen alanları belgelenmiş ve test edilmiş iş akışlarına
çevirir: masaüstü GUI, mobil paketleme, 2D/3D oyunlar, ses/video, küçük makine
öğrenmesi, C kütüphaneleri ve sürücü kontrol araçları, üretim web sunumu,
yerleşik hata ayıklama ve profiler. Mevcut programların değişmesi gerekmez;
yeni modül ve komutların hepsi eklemeli veya isteğe bağlıdır.

## Öne çıkanlar

- **Python köprüsü `py`:** Python modüllerini ve özniteliklerini yükler,
  fonksiyon ve metotları konumsal veya anahtar kelimeli argümanlarla çağırır,
  değerleri dönüştürür, opak tanıtıcılar kullanır ve Bibo fonksiyonlarını geri
  çağrı olarak geçirir. Tkinter, pygame, Pillow, NumPy, `ctypes` ve diğer
  kurulu paketler Bibo'dan kullanılabilir; `python -S` launcher'ı site-packages
  dizinlerini gerektiğinde bulur.
- **Süreçler ve ağ:** `process` FFmpeg ve Buildozer gibi harici programları
  varsayılan olarak kabuk olmadan çalıştırır; çıktı yakalama, zaman aşımı,
  çalışma klasörü ve ortam değişkenleri destekler. `net` TCP ve UDP soketleri,
  TLS istemci ve sunucuları ile adres yardımcıları ekler.
- **Üretim web seçenekleri:** `web.serve` TLS sertifikaları, paralel istek
  thread'leri, tek dinleme soketini paylaşan çok süreçli worker'lar, HTTP/1.1
  keep-alive, istek zaman aşımları, güvenilen proxy başlıkları, yapılandırılmış
  erişim günlükleri ve düzgün kapanma için seçenek map'i kabul eder.
  `web.wsgi(app)` bir Bibo uygulamasını WSGI callable olarak sunar;
  `tools/bench_web.py` verimi ölçer.
- **Yerel C kütüphaneleri `native`:** C fonksiyonlarını dönüş ve argüman
  tipleriyle bildirip çağırır; yapılar, işaretçiler, diziler, tamponlar, ham
  bellek okuma/yazma, C fonksiyon işaretçisi olarak Bibo geri çağrıları ve
  `errno` desteklenir.
- **C yapıştırıcı ve sürücü kontrol aracı:** `examples/native/shim/` Linux,
  macOS ve Windows derleme komutlarıyla kopyalanabilir bir C yapıştırıcı
  şablonudur; `examples/native/driver/` ortak ioctl protokolü, Linux misc
  device çekirdek modülü iskeleti, Windows sürücü ana hattı, kullanıcı alanı
  taklit kütüphanesi ve `device_control.bibo` aracını içerir (Linux'ta ioctl,
  Windows'ta DeviceIoControl, sürücü olmadan `--mock`). Çekirdek sürücüleri C
  kodudur; Bibo onları kullanıcı alanından kontrol eder.
- **Masaüstü, oyun, ses ve video:** `gui` Tkinter pencerelerini, widget'ları,
  yerleşimi, olayları ve diyalogları sarar; `media` WAV dosyalarını standart
  kütüphaneyle okuyup yazar, FFmpeg ile medyayı inceler, dönüştürür ve keser;
  `game` vec2, vec3, mat4, perspektif izdüşüm ve sabit adımlı döngü sağlar;
  `math` trigonometrik fonksiyonlar kazanır.
- **Sayısal diziler ve küçük ML `numeric`:** `array`, `zeros`, `ones`, `shape`,
  `dtype`, `tolist`, `item`, `matmul`, `dot`, `add`, `subtract`, `multiply`,
  `scale`, `transpose`, `sum`, `mean`, `softmax` ve `gradient_step`; `python`
  (1D/2D yedek), `numpy` (kuruluysa varsayılan) ve isteğe bağlı `torch`
  arka uçları. Matris işlemleri, softmax ve gradyan inişli doğrusal regresyon
  örnekleri vardır.
- **Proje araçları `bibo new`, `bibo doctor`, `bibo build`:** sekiz şablon
  (`cli`, `web`, `api`, `gui`, `game2d`, `game3d`, `mobile`, `ml`), isteğe
  bağlı paketler ve harici araçlar için ortam raporu (`--json`, `--strict`),
  PyInstaller masaüstü ve Buildozer/Briefcase mobil paketleme sarmalayıcıları
  (`--dry-run`, `--release`).
- **Hata ayıklayıcı, profiler ve fuzzing:** `bibo debug` programları referans
  VM'de satır kesme noktaları, `run`, `continue`, `step`, `next`, `print`,
  `locals`, `globals`, `bt`, `list`, `clear`, `breakpoints`, `help` ve `quit`
  komutlarıyla çalıştırır; içe aktarılan modül fonksiyonları da adımlanır.
  `bibo profile` Bibo fonksiyonu başına çağrı, toplam süre, kendi süresi ve
  ortalama süreyi `--sort`, `--limit` ve `--json` ile raporlar. Diferansiyel
  fuzz corpus'u 20 tohumdan 38 tohuma çıktı.

## Testler ve dokümanlar

- Toplam 797 test (2.2.0'dan bu yana 84 yeni), 33 Python dosyası ve `bibo/`
  içinde yaklaşık 19.700 satır Python. Her yeni modül iki motorda test edilir;
  NumPy, pygame, Tkinter, FFmpeg veya C derleyicisi yoksa isteğe bağlı testler
  atlanır; PyInstaller masaüstü derlemesi Windows'ta gerçek çalıştırılabilir
  dosyayla doğrulandı.
- İki dilli rehberler: `docs/tr/python-koprusu.md`, `docs/tr/surec-ve-ag.md`,
  `docs/tr/yerel-ffi.md`, `docs/tr/gui-medya-oyun.md`, `docs/tr/sayisal-ml.md`,
  `docs/tr/proje-araclari.md`, `docs/tr/hata-ayiklama-profiler.md`,
  `docs/tr/web.md` ve güncellenmiş platform yol haritası ile yetenek matrisi.
- VS Code eklentisi 0.8.0 değişmedi; 16 Node.js kontrolü, 4 sahte-host
  aktivasyon kontrolü ve gerçek Extension Host testi çalışmaya devam ediyor.

## Harici ön koşullar

Çekirdek dil ve tüm yeni modüller yalnızca Python 3.10+ ve standart kütüphane
ister. İsteğe bağlı iş akışları rehberlerde belgelenen araçlara ihtiyaç duyar:
`gui` için Tkinter; `media` video/ses için FFmpeg; daha hızlı `numeric` dizileri
için NumPy veya PyTorch; oyun çizimi için pygame/ModernGL/Panda3D; Android
paketi için Java, Android SDK ve NDK ile Buildozer; iOS ve macOS paketi için
Xcode ile Briefcase; C yapıştırıcı ve sürücüler için C derleyicisi ve işletim
sistemi SDK'sı; üretimde HTTPS için TLS sertifikaları. Gerçek Android/iOS
paketleri ve imzalı çekirdek sürücüleri, bu harici araç zincirleri ve imzalama
anahtarları CI'da bulunmadığı için CI'da üretilmedi; komutlar, dry-run planları,
sahte araç çağrıları ve kullanıcı alanı taklit yolları test edildi.

## 2.2.0'dan yükseltme

Mevcut hiçbir programın değişmesi gerekmez. 2.2.0 önceki sürüm olarak kalır;
kurulum dosyasını veya wheel'i değiştirip `bibo --version` çalıştırdığında
`Bibo 2.9.0` görürsün. VS Code eklentisi 0.8.0'da kalır.

## Varlıklar ve SHA-256

- `BiboSetup.exe` (1467 KB, 2.9.0 çalışma zamanı, örnekler, dokümanlar ve VS Code
  eklentisi 0.8.0 ile Windows kurulum dosyası), SHA-256 `755c37b80dbb352d1a5e59bbe1635cde4a622a639e1fbd3278d58b8889247af0`
- `bibo-0.8.0.vsix` (VS Code eklentisi), SHA-256 `93b281f09b5416af53b9253e0da80b9f041aa628f667bc78b18adf6e8e57d395`
- `bibo_lang-2.9.0-py3-none-any.whl` (saf Python wheel), SHA-256 `3132643d0579a96bd961152b5d5558fc7f73c09f49581b77d76d8a1d9539532f`
- `bibo_lang-2.9.0.tar.gz` (kaynak paketi), SHA-256 `0a85dcc032a65e30706060588bedf3302e922d939be9d093b47864040324c3e0`

Kurulum dosyası, derleme sırasında Authenticode sırları verilmedikçe imzalı
değildir; Windows SmartScreen uyarı gösterebilir. Derleme betikleri tüm SHA-256
özetlerini yazdırır; `python tools/release_check.py --installer` kontrolü
tekrarlar.
