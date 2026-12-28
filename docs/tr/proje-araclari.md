# Proje araçları: `bibo new`, `bibo doctor`, `bibo build`

Bu komutlar bir Bibo kaynak klasörünü çalıştırılabilir projeye dönüştürür ve
masaüstü ya da mobil için paketler. Çekirdek komut satırının parçasıdır ve
yalnızca Python standart kütüphanesine ihtiyaç duyar; paketleme, kuruluysa
isteğe bağlı araçları (PyInstaller, Buildozer veya Briefcase) kullanır.

## Proje oluşturma: `bibo new`

```bash
bibo new --list
bibo new cli aracim
bibo new web sitem
```

`bibo new <tür> <klasör>` klasörü oluşturur (klasör yoksa ya da boşsa) ve
şablon dosyalarını yazar. Var olan klasörler birleştirilmez, bilinmeyen tür
kullanılabilir türleri listeler.

| Tür | Dosyalar | Ne gösterir |
|---|---|---|
| `cli` | `main.bibo`, `lib.bibo`, `tests/test_lib.bibo`, `README.md` | `args` kullanan komut satırı programı, yeniden kullanılan fonksiyon ve Bibo testi. |
| `web` | `main.bibo`, `app.bibo`, `tests/test_app.bibo`, `README.md` | HTML rotası ve JSON sağlık rotası olan site; `web.serve` ile başlar. |
| `api` | `main.bibo`, `app.bibo`, `tests/test_app.bibo`, `README.md` | Sağlık, sorgu parametresi ve POST echo uçları olan JSON API. |
| `gui` | `main.bibo`, `README.md` | `gui` modülüyle etiket ve düğme içeren Tkinter penceresi. |
| `game2d` | `main.bibo`, `lib.bibo`, `tests/test_lib.bibo`, `README.md` | `game.vec2`, sabit adımlı döngü ve test edilen sekme fonksiyonu ile pygame demosu. `--headless` pencere açmadan 60 kare çalıştırır. |
| `game3d` | `main.bibo`, `lib.bibo`, `tests/test_lib.bibo`, `README.md` | `game.mat4_*` yardımcılarıyla yansıtılan tel kafes küp; pygame ile çizer, `--headless` 60 kare çalıştırır. |
| `mobile` | `main.bibo`, `main.py`, `buildozer.spec`, `README.md` | Python giriş noktasıyla (`main.py`) başlatılan Kivy uygulaması; `bibo build mobile` için hazır. |
| `ml` | `main.bibo`, `lib.bibo`, `tests/test_ml.bibo`, `README.md` | `numeric` modülüyle softmax olasılıkları ve sayısal diziler. |

Her şablon hemen çalışır; isteğe bağlı bir paket eksikse (pygame, Kivy)
program kurulum komutunu yazdırır ve 0 koduyla çıkar:

```bash
cd aracim
bibo run main.bibo Ada
bibo test
```

`bibo new` oluşturulan dosyaları ve sonraki komutu yazdırır. `main.bibo`
içermeyen şablonlar (`mobile`) `python main.py` ile başlatılır ya da
`bibo build mobile` ile paketlenir.

## Ortamı denetleme: `bibo doctor`

`bibo doctor` Python sürümünü, isteğe bağlı Python paketlerini ve Bibo
projelerinin sık kullandığı harici araçları eksik olanlar için kurulum ipucuyla
raporlar:

```bash
bibo doctor
bibo doctor --json
bibo doctor --strict
```

- `python -S` launcher altında bile site-packages dizinlerini etkinleştirip
  denetler; aynı Python'a kurulu paketler görünür.
- Paketler: `tkinter`, `numpy`, `torch`, `PIL`, `pygame`, `kivy`, `toga`,
  `waitress`, `gunicorn`, `uvicorn`, `moderngl`, `panda3d`, `sounddevice`,
  `cv2` ve `PyInstaller`. Dağıtım adı biliniyorsa sürümler
  `importlib.metadata` üzerinden okunur.
- Araçlar: `git`, `ffmpeg`, `ffprobe`, `openssl`, `code`, `node`, `npm`,
  `java`, `adb`, `buildozer`, `briefcase` ve `dotnet`; `PATH` üzerinde aranır.
- `--json`, `packages`, `tools`, `python` ve mevcut/eksik sayılarını içeren
  `summary` alanlarıyla kararlı bir rapor yazar. `--strict` isteğe bağlı bir şey
  eksikse 1 koduyla çıkar; kullanılmazsa minimal bir makinede bile çıkış kodu
  0'dır.
- Komut hiçbir şey kurmaz; yalnızca raporlar.

## Masaüstü paketi: `bibo build desktop`

```bash
bibo build desktop . --name Uygulamam             # dist/ içinde tek dosya çalıştırılabilir
bibo build desktop . --name Uygulamam --windowed  # Windows/macOS'ta konsol penceresi yok
bibo build desktop proje --dry-run                # yalnızca planı ve komutu yazdır
```

`bibo build desktop` projeyi PyInstaller ile sarar:

1. Proje klasöründe (varsayılan `.`) `main.bibo` ister.
2. `build/bibo_desktop_launcher.py` dosyasını yazar; bu küçük Python başlatıcı
   paketten `main.bibo` okur, `bibo.run` ile çalıştırır ve `sys.argv[1:]`
   değerini programın `args` listesine verir.
3. Projedeki tüm `.bibo` dosyalarını (`build`, `dist`, `tests`, `bin` ve sanal
   ortamlar hariç) ve `bibo/lib/*.bibo` dahil `bibo` paketini pakete ekler.
4. `python -m PyInstaller --onefile ...` komutunu çalıştırır ve çalıştırılabilir
   dosyayı Windows'ta `dist/<Ad>.exe`, Linux ve macOS'ta `dist/<Ad>` olarak
   yazar.

`--dry-run` başlatıcıyı yazar, tam komutu ve PyInstaller'ın kurulu olup
olmadığını yazdırır; derleme yapmaz. PyInstaller yoksa komut
`PyInstaller is not installed. Install it with: python -m pip install
pyinstaller` yazar ve 2 koduyla çıkar. PyInstaller'ı Bibo'yu çalıştıran aynı
Python'a kurun. Tkinter projesinde çalıştırılabilir dosya, derlemeyi yapan
yorumlayıcının Tcl/Tk kurulumunu gerektirir.

Windows'ta PyInstaller 6.20 ile doğrulandı: `cli` şablonundan paketlenen
`DesktopDemo.exe`, argümanla çalıştırılınca `Hello, Ada!`, argümansız
`Hello, world!` yazdırır.

## Mobil paket: `bibo build mobile`

```bash
bibo build mobile . --dry-run                  # Buildozer planını göster
bibo build mobile .                           # Buildozer ile hata ayıklama APK'sı
bibo build mobile . --release                 # Buildozer ile sürüm APK'sı
bibo build mobile . --tool briefcase          # Buildozer veya Briefcase
bibo build mobile . --tool briefcase --release
```

**Buildozer (Android, varsayılan).** Projede `buildozer.spec` gerekir (`mobile`
şablonu oluşturur). Sarmalayıcı proje klasöründe `buildozer -y android debug`
ya da `buildozer -y android release` komutunu çalıştırır; APK `bin/` altına
yazılır. Buildozer'ın kendisi Java, Android SDK ve NDK ister ve genelde Linux
ya da WSL üzerinde çalışır; `bibo build mobile`, `buildozer` komutunu `PATH`
üzerinde bulamazsa kurulum ipucuyla 2 koduyla çıkar.

**Briefcase (BeeWare, masaüstü ve mobil).** Projede `pyproject.toml` gerekir.
Sarmalayıcı sırayla `briefcase create`, `briefcase build` ve `--release` ile
birlikte `briefcase package` komutlarını çalıştırır. Briefcase aynı uygulamayı
masaüstü platformları için de paketler.

Paketlenen uygulama Python ortamında Bibo çalışma zamanına ihtiyaç duyar.
Üretilen `main.py` `bibo` paketini içe aktarıp `main.bibo` dosyasını çalıştırır;
Bibo kaynak klasöründe `python tools/build_package.py` ile wheel üretip
uygulamanın gereksinimlerine ekleyin ya da `bibo-lang` PyPI'da yayınlandıktan
sonra kurun. `mobile` şablonunun README dosyası iki adımı da anlatır. İmzalama
anahtarları, mağaza hesapları ve Android/iOS araç zincirleri Bibo dışındadır;
sarmalayıcı derleme komutlarını hazırlayıp çalıştırır ama hiçbir zaman kimlik
bilgisi saklamaz.

## Sınırlar

- `bibo build desktop` tek dosya PyInstaller paketi üretir; MSI ya da imzalı
  kurulum dosyası değildir. Bibo dilinin kendisi için Windows kurulum dosyası
  ayrıca `python tools/build_installer.py` ile üretilir.
- iOS derlemeleri macOS ve Xcode ister; `bibo build mobile --tool briefcase`
  Briefcase'ın ana makine platformunda desteklediği derlemeleri çalıştırır.
- Buildozer ve Briefcase Bibo CI koşucularında kurulu değildir; CI testleri
  şablon dosyalarını, dry-run planlarını, hata yollarını ve yalnızca
  PyInstaller varsa gerçek PyInstaller masaüstü derlemesini denetler. Araçlar
  kurulu bir makinede yerel çalıştırma tam derlemeyi yapar.
- Şablonlar başlangıç noktasıdır: önerilen modül kullanımını gösterir ve
  önemli mantığı pratik olduğunca ayrı, test edilmiş fonksiyonlarda tutar.
