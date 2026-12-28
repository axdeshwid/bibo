# Python birlikte çalışabilirliği (`py`)

`py` modülü Bibo programlarını kurulu Python modüllerine bağlar. Bibo Python
3.10+ üzerinde çalıştığı için standart kütüphane ve kurulu her paket Bibo
kodundan kullanılabilir: masaüstü pencereleri için Tkinter veya PySide6,
oyunlar için pygame veya ModernGL, ses ve video için `wave` ve FFmpeg, sayısal
iş için NumPy ve PyTorch, yerel kütüphaneler için `ctypes`, mobil uygulamalar
için Kivy veya BeeWare ve üretim web dağıtımı için WSGI sunucuları.

Modül isteğe bağlıdır. `py` import etmeyen programlar bağımlılıksız başlangıç
yolunu korur; `bibo.cmd` ve launcher Python'u `-S` ile çalıştırdığı için `py`
ilk `py.load` veya `py.available` çağrısında site-packages dizinlerini tembel
olarak etkinleştirir.

`py` kodu Python sürecinin tüm izinlerine sahiptir. Güvenilen programlar
içindir, güvenilmeyen kod çalıştırmak için değildir. Bibo'nun kum havuzu yoktur.

Bu modülün üzerine kurulacak sürüm planı için
[`docs/tr/platform-yol-haritasi.md`](platform-yol-haritasi.md) dosyasına bakın
(v2.4.0 süreçler ve üretim web, v2.5.0 yerel FFI, v2.6.0 GUI/medya yardımcıları,
v2.7.0 sayısal yardımcılar, v2.8.0 şablonlar ve mobil paketleme).

## Hızlı başlangıç

```bibo
import py

math = py.load("math")
print(py.call(math, "sqrt", [16]))          # 4
print(py.attr(math, "pi") > 3.14)           # true
print(py.available("numpy"))                # true veya false
```

Düğmeli ve Bibo geri çağrılı Tkinter penceresi:

```bibo
import py

tk = py.load("tkinter")
root = py.call(tk, "Tk", [])
py.call(root, "title", ["Bibo'dan merhaba"])

fn greet() {
    print("Düğmeye basıldı")
}

button = py.call(tk, "Button", [root], {"text": "Bana bas", "command": greet})
py.call(button, "pack", [], {"padx": 12, "pady": 12})
py.call(root, "mainloop", [])
```

Çalıştırılabilir örnekler [`examples/interop/`](../../examples/interop/README.md)
altında: `hello_gui.bibo`, `wav_tone.bibo`, `ctypes_call.bibo`,
`numpy_matmul.bibo`, `pygame_draw.bibo` ve `pillow_image.bibo`.

## API

| Fonksiyon | Anlamı |
|---|---|
| `py.load(module_name)` | Bir Python modülünü import edip tanıtıcı döndürür. `"math"` veya `"numpy.linalg"` gibi mutlak adlar alır. |
| `py.available(module_name)` | Modül import edilebiliyorsa `true` döndürür. İsteğe bağlı özelliklerden önce kullanın. |
| `py.attr(target, attribute)` | Tanıtıcıdan öznitelik okur. Callable'lar tanıtıcı olarak döner. |
| `py.set_attr(target, attribute, value)` | Tanıtıcıda öznitelik atar. |
| `py.call(target, method_name, args = [], kwargs = {})` | Tanıtıcının bir özniteliğini çağırır. `args` konumsal argüman listesi, `kwargs` adlandırılmış argüman map'idir. |
| `py.invoke(callable_value, args = [], kwargs = {})` | Bir tanıtıcıyı veya Bibo fonksiyonunu doğrudan çağırır. |
| `py.item(target, key)` | Tanıtıcıdan `target[key]` okur. |
| `py.set_item(target, key, value)` | Tanıtıcıda `target[key] = value` atar. |
| `py.callback(function_value)` | Bibo fonksiyonunu Python callable tanıtıcısı olarak sarar. |
| `py.bytes(byte_list)` | 0-255 değerli listeyi `wave.writeframes` veya C tamponları için Python `bytes` tanıtıcısı yapar. |
| `py.tuple(items)` | Değer listesini Pillow renkleri veya boyutları gibi tuple isteyen API'ler için Python tuple tanıtıcısı yapar. |
| `py.describe(handle)` | `module 'math'` veya `class 'builtins.list'` gibi kısa ve belirli tür açıklaması döndürür. |
| `py.release(handle)` | Tanıtıcıyı bırakır ve Python nesnesinin serbest kalmasına izin verir. |

`py.call` argümanları tek tek değil, argüman listesi olarak alır.
`py.call(math, "sqrt", [16])` tek argüman olarak `16` geçirir.
`py.call(np, "array", [[[1, 2], [3, 4]]])` 2'ye 2 listeyi tek argüman
olarak geçirir; `py.call(f, "reduce", [add, [1, 2, 3]])` iki argüman geçirir.

## Değer dönüşümü

Bibo'dan Python'a:

| Bibo değeri | Python değeri |
|---|---|
| `null` | `None` |
| boolean | `bool` |
| sayı | `int` veya `float` |
| metin | `str` |
| liste | `list`, özyinelemeli dönüşür |
| map | `dict`, özyinelemeli dönüşür; tanıtıcı olan map'ler açılır |
| set | `set` |
| fonksiyon | Bibo fonksiyonunu çağıran Python callable'ı |
| tanıtıcı | özgün Python nesnesi |

Python'dan Bibo'ya:

| Python değeri | Bibo değeri |
|---|---|
| `None`, `bool`, `int`, `float`, `str` | `null`, boolean, sayı, sayı, metin |
| `list`, `tuple` | liste, özyinelemeli dönüşür |
| `bytes`, `bytearray`, `memoryview` | 0-255 bayt listesi |
| `set`, `frozenset` | öğeleri set öğesi olabiliyorsa Bibo set'i, olmuyorsa tanıtıcı |
| metin anahtarlı `dict` | map, özyinelemeli dönüşür |
| başka anahtarlı `dict`, modül, sınıf, örnek, callable, NumPy skaleri | opak tanıtıcı |

Bilinmesi gereken sonuçlar:

- `numpy.int64` gibi NumPy skalerleri tanıtıcıdır. `py.call(builtins, "int", [deger])` veya `py.call(deger, "item", [])` ile dönüştürün.
- Tuple veya bytes-like nesne isteyen Python API'leri `py.tuple([...])` ya da `py.bytes([...])` ister. Düz Bibo listeleri Python listesi olur.
- NumPy dizileri, PyTorch tensörleri, Tk widget'ları, pygame yüzeyleri ve OpenGL nesneleri tanıtıcı olarak kalır; büyük veri her çağrıda Bibo listesine kopyalanmaz.
- Bibo listelerinde veya map'lerinde döngü varsa net bir çalışma zamanı hatası verilir.

## Tanıtıcılar ve hatalar

Tanıtıcı `{"__py_handle__": 12}` gibi bir map olarak yazdırılır. Opak kabul edin:
`py.call`, `py.attr`, `py.item` ve benzerlerine geçirin, iş bitince
`py.release` ile bırakın. Tanıtıcılar süreç genelinde iş parçacığı güvenli bir
kayıt defterinde tutulur. Bırakılmış tanıtıcıyı kullanmak çalışma zamanı
hatasıdır.

Python istisnaları işlem, istisna türü ve mesajı içeren Bibo çalışma zamanı
hatasına dönüşür:

```text
py.call('sqrt') failed: ValueError: math domain error
```

Eksik modüller kurulum ipucu verir:

```text
py.load could not import 'numpy': No module named 'numpy'. Install the optional package or check the name.
```

## Geri çağrılar

Argüman olarak geçirilen Bibo fonksiyonu Python callable'ı olarak sarılır.
Python kodu onu yalnızca konumsal argümanlarla çağırabilir; anahtar kelimeli
argüman `TypeError` verir.

```bibo
import py

fn add(a, b) {
    return a + b
}

fn negative(n) {
    return 0 - n
}

functools = py.load("functools")
print(py.call(functools, "reduce", [add, [1, 2, 3, 4, 5]]))   # 15

builtins = py.load("builtins")
print(py.call(builtins, "sorted", [[3, 1, 4, 1, 5]], {"key": negative}))
```

Geri çağrılar Python'un çağırdığı thread'de çalışır. Kısa tutun ve değiştirilebilir
Bibo global'lerini thread'ler arasında paylaşmayın; motorun thread güvenli havuzu
henüz yoktur (platform yol haritasında v2.9.0 takibinde).

## Tarifler

### Tkinter ile masaüstü GUI

```bibo
import py

tk = py.load("tkinter")
root = py.call(tk, "Tk", [])
py.call(root, "title", ["Bibo GUI"])
name = py.call(tk, "StringVar", [root])
py.call(name, "set", ["Bibo"])
entry = py.call(tk, "Entry", [root], {"textvariable": name})
output = py.call(tk, "Label", [root], {"text": ""})

fn greet() {
    py.call(output, "configure", [], {"text": "Merhaba, " + py.call(name, "get", []) + "!"})
}

button = py.call(tk, "Button", [root], {"text": "Selamla", "command": greet})
py.call(entry, "pack", [], {"padx": 8, "pady": 8})
py.call(button, "pack", [], {"padx": 8, "pady": 4})
py.call(output, "pack", [], {"padx": 8, "pady": 8})
py.call(root, "mainloop", [])
```

PySide6 ve PyQt6 aynı şekilde çalışır (`py.load("PySide6.QtWidgets")`);
sinyal bağlantıları Bibo geri çağrılarını kabul eder. Tkinter Windows ve macOS
resmi Python kurulumlarında gelir; Debian ve Ubuntu'da `python3-tk` kurun.

### 2D ve 3D oyunlar

2D oyunlar için `pygame` yükleyin; ekran, yüzeyler, saat ve yazı tipleri tanıtıcı
olarak kalır:

```bibo
import py

pd = py.load("pygame")
py.call(pd, "init", [])
display = py.load("pygame.display")
surface = py.call(display, "set_mode", [[640, 360]])
clock = py.call(py.load("pygame.time"), "Clock", [])
surface.fill([16, 24, 32])
py.call(py.load("pygame.image"), "save", [surface, "screen.bmp"])
py.call(pd, "quit", [])
```

3D için ModernGL (`py.load("moderngl")`), Panda3D (`py.load("panda3d")`) veya
Ursina yükleyin. Köşe tamponlarını, dokuları, shader'ları ve matrisleri tanıtıcı
olarak tutun; köşe başına işi yerel kütüphane yapsın. Başsız testler için
`SDL_VIDEODRIVER=dummy` ayarlayın; `examples/interop/pygame_draw.bibo --headless`
örneğine bakın.

### Ses ve video

`wave` standart kütüphaneyle WAV yazar ve okur. Çerçeve tamponu için `py.bytes`
kullanın:

```bibo
import py

wave = py.load("wave")
w = py.call(wave, "open", ["tone.wav", "wb"])
py.call(w, "setnchannels", [1])
py.call(w, "setsampwidth", [2])
py.call(w, "setframerate", [8000])
py.call(w, "writeframes", [py.bytes([16, 39, 16, 39])])
py.call(w, "close", [])
```

Diğer biçimler için v2.4.0 ile eklenen `process` modülüyle FFmpeg'i çağırın
(bkz. [`docs/tr/surec-ve-ag.md`](surec-ve-ag.md)):

```bibo
import process

ffmpeg = process.which("ffmpeg")
if ffmpeg != null {
    result = process.run([ffmpeg, "-version"])
    print(result["ok"])
    print(result["stdout"])
}
```

Mikrofon, hoparlör ve kamera kareleri aynı köprüyle isteğe bağlı `sounddevice`,
`pygame.mixer` veya OpenCV kullanır.

### Sayısal ve makine öğrenmesi işleri

Dizileri ve tensörleri tanıtıcı olarak tutun, yalnızca küçük sonuçları çevirin:

```bibo
import py

np = py.load("numpy")
builtins = py.load("builtins")
a = py.call(np, "array", [[[[1, 2], [3, 4]], [[5, 6], [7, 8]]]])
print(py.attr(a, "shape"))                         # [2, 2, 2]
product = py.call(np, "matmul", [a, py.attr(a, "T")])
print(py.call(product, "tolist", []))              # [[[7, 19], ...]]
print(py.call(builtins, "int", [py.call(product, "sum", [])]))   # 348
```

`py.available("numpy")` ve `py.available("torch")` isteğe bağlı arka uçları
korur. Paketleri Bibo'yu çalıştıran aynı Python'a kurun
(`python -m pip install numpy`, `python -m pip install torch`). v2.7.0'da
planlanan `numeric` kolaylık modülü yaygın dizi ve tensör işlemlerini aynı
tanıtıcılar üzerine saracak.

### Yerel kütüphaneler ve sistem kodu

```bibo
import py

ct = py.load("ctypes")
os = py.load("os")
libname = "msvcrt"
if py.attr(os, "name") != "nt" {
    libname = py.call(py.load("ctypes.util"), "find_library", ["c"])
}
lib = py.call(ct, "CDLL", [libname])
print(py.call(lib, "strlen", [py.bytes([66, 105, 98, 111, 0])]))   # 4

value = py.call(ct, "c_int", [41])
print(py.attr(value, "value"))    # 41
py.set_attr(value, "value", 99)
print(py.attr(value, "value"))    # 99
```

`ctypes` yapılarını, `argtypes`, `restype` ve geri çağrıları her zamanki gibi
`py.attr` ve `py.call` ile kullanın. v2.5.0'daki `native` modülü tipli
kütüphaneleri, yapıları, tamponları ve geri çağrıları birinci sınıf yapacak.
Çekirdek modu sürücüler yine C veya Rust, çekirdek başlıkları ve imzalama
gerektirir; belgelenen yol küçük bir C sürücüsü ve Bibo kullanıcı alanı kontrol
aracıdır.

### Mobil uygulamalar

Kivy ve BeeWare/Toga Python paketleri olduğu için `py.load("kivy.app")`,
`py.load("kivy.uix.button")` ve özellikler bugün Bibo'dan çalışır. Buildozer
veya Briefcase ile paketleme, proje şablonları ve `bibo doctor` kontrolleri
v2.8.0'da planlandı.

### Üretim web

Varsayılan `web.serve` öğrenme sunucusu olarak kalır. Bir seçenek map'i vermek
v2.4.0 ile eklenen üretim modunu seçer: TLS, paralel istek thread'leri,
HTTP/1.1 keep-alive, istek zaman aşımları, proxy başlıkları, erişim günlükleri
ve düzgün kapanma. Ayrıntılar [`docs/tr/web.md`](web.md#üretim-modu)
dosyasında. Çok süreçli worker denetimi ve WSGI adaptörü
[`docs/tr/platform-yol-haritasi.md`](platform-yol-haritasi.md) içindeki kalan
v2.4.0 işleridir.

## İsteğe bağlı paketler

| Alan | Paket veya araç | Kontrol |
|---|---|---|
| GUI | Tkinter (çoğunlukla gelir), PySide6, PyQt6 | `py.available("tkinter")`, `py.available("PySide6")` |
| 2D oyunlar | pygame | `py.available("pygame")` |
| 3D oyunlar | ModernGL, Panda3D, Ursina | `py.available("moderngl")`, `py.available("panda3d")` |
| Ses | wave (standart), sounddevice | `py.available("wave")`, `py.available("sounddevice")` |
| Video | FFmpeg çalıştırılabiliri, OpenCV, PyAV | `py.available("cv2")`, `py.available("av")` ve PATH'te `ffmpeg` |
| ML | NumPy, PyTorch | `py.available("numpy")`, `py.available("torch")` |
| Görüntü | Pillow | `py.available("PIL")` |
| Yerel | ctypes (standart) | `py.available("ctypes")` |
| Mobil | Kivy, BeeWare/Toga | `py.available("kivy")`, `py.available("toga")` |

## Sınırlar

- Kum havuzu yok: `py` kullanıcının izinleriyle dosya okuyup yazabilir, süreç başlatabilir, soket açabilir ve yerel kod çağırabilir.
- Bırakılan tanıtıcılar tekrar kullanılamaz; Python nesneleri onlara başvurdukça tanıtıcıları yaşatın (örneğin Tk geri çağrıları).
- Geri çağrı olarak kullanılan Bibo fonksiyonları yalnızca konumsal argüman alır.
- İsteğe bağlı paketler Bibo'yu çalıştıran aynı Python yorumlayıcısına kurulmalıdır. Kurulum aracı Python 3.10+ kontrolü yapar, paket kurmaz.
- Yol haritasındaki `native` modülü, GUI/medya/sayısal yardımcılar, proje şablonları, mobil paketleme ve profiler henüz uygulanmadı; üretim web modu tek süreçte paralel thread'leri kapsar.
