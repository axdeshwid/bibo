# Masaüstü GUI, medya ve oyunlar (`gui`, `media`, `game`)

v2.6.0, `py`, `process` ve `math` temelleri üzerine üç standart kütüphane modülü
ekler:

- `gui`: pencereler, widget'lar, yerleşim, diyaloglar ve zamanlayıcılar için
  ince bir Tkinter sarmalayıcısı. Tkinter kuruluysa ek paket gerekmez.
- `media`: Python standart kütüphanesiyle WAV okuma/yazma ve ton üretimi, ayrıca
  prob, dönüştürme, küçük resim ve ses çıkarma için FFmpeg süreç sarmalayıcıları.
- `game`: 2D/3D mantığı için `vec2`, `vec3`, 4x4 matrisler ve sabit adımlı
  döngü. Çizimi `py` ile yüklenen pygame, ModernGL, Panda3D veya başka bir araç
  setiyle yapın.

Üçü de iki motorda çalışır ve yalnızca Python standart kütüphanesini kullanır.
`gui` ve FFmpeg, aşağıda anlatıldığı gibi isteğe bağlı yazılım ister (Tkinter
veya FFmpeg).

## 2.12.0 ile etkileşimli çizim

Tk kurulu bir masaüstünde `bibo run examples/libraries/court.bibo` komutunu çalıştır. Düğmeyle topu durdurup yeniden hareket ettir. Dosya adından sonra `smoke` yazarsan pencere kendiliğinden kapanır.

- `gui.rectangle(c, x, y, genişlik, yükseklik)`, `gui.circle(c, x, y, yarıçap)` ve `gui.line(c, x1, y1, x2, y2)` son parametre olarak isteğe bağlı Tk ayarlarını kabul eder. Dönen kimliği çizim alanıyla birlikte `move`, `style`, `coords` ve `clear` işlevlerine ver. Kimlik olmadan `clear` tüm şekilleri siler.
- Pencereye uyum için `gui.grid_weights`, seçenekler için `gui.configure` ve girişleri açıp kapatmak için `gui.enabled` kullan. Form ve listeler için `dropdown`, `progress`, `append_items` ve `selected_items` var.
- `gui.bind(widget, event, callback)` sonucunu sakla ve `gui.unbind(widget, event, id)` ile bağlantıyı kaldır. Olayı yalnızca geri çağrı içinde oku. `after` zamanlayıcısını `gui.cancel_after(widget, id)` ile iptal et.
- `game.rect` sol, üst, genişlik ve yükseklik alır. `overlaps` pozitif kesişim alanı arar. `contains_point` sağ ve alt kenarı dışarıda bırakır. `circles_touch` teğet daireleri kabul eder. `move_towards` yolu sınırlar. `reflect` sıfırdan farklı normal gerektirir.
- `game.loop` içinde `max_steps` ile kare başına adım sayısını sınırla. Fazla tam adımlar atılır. Geri çağrı `false` döndürürse döngü durur. Sonuç çizilen kare sayısıdır.
- `media.wav_info(path)` ses örneklerini çözmeden WAV başlığını okur.

## `gui`

`gui`, küçük araçların ihtiyaç duyduğu Tkinter widget'larını sarar. Her fonksiyon
bir py tanıtıcısı döndürür veya alır. Bibo çağrıları konumsaldır; isteğe bağlı
parametrelerin varsayılanları vardır.

```bibo
import gui

if not gui.available() {
    print("Tkinter kurulu değil")
    exit(0)
}

root = gui.window("Sayaç", 260, 140)
count = {"value": 0}
label = gui.label(root, "Tıklama: 0")

fn add_click() {
    count["value"] = count["value"] + 1
    gui.set_text(label, "Tıklama: " + str(count["value"]))
}

button = gui.button(root, "Bana bas", add_click)
gui.pack(label, 12, 8)
gui.pack(button, 12, 4)
gui.run(root)
```

| Fonksiyon | Anlamı |
|---|---|
| `gui.available()` | Tkinter import edilebiliyorsa `true`. |
| `gui.window(title = "Bibo", width = null, height = null)` | Tk penceresi oluşturur; isteğe bağlı boyut pikseldir. |
| `gui.hide(window)`, `gui.show(window)` | Pencereyi gizler veya gösterir. |
| `gui.set_title(window, title)`, `gui.set_size(window, width, height)` | Başlığı veya boyutu değiştirir. |
| `gui.label(parent, text = "")` | Metin etiketi. |
| `gui.button(parent, text, command)` | Düğme; `command` parametresiz bir Bibo fonksiyonudur. |
| `gui.entry(parent, value = "", on_change = null)` | Tek satır giriş; `on_change` `KeyRelease` olayına bağlanır ve olayı alır. |
| `gui.text(parent, content = "", height = 5, width = 40)` | Çok satırlı metin kutusu. |
| `gui.listbox(parent, items = [], height = null)` | Öğelerle doldurulmuş liste kutusu. |
| `gui.canvas(parent, width, height)` | Çizim tuvali. |
| `gui.frame(parent)` | Kapsayıcı çerçeve. |
| `gui.pack(widget, padx = 0, pady = 0, side = "top", fill = "none", expand = false)` | Pack yerleşimi; yaygın kullanım `gui.pack(widget, 12, 8)`. |
| `gui.grid(widget, row, column, padx = 0, pady = 0, sticky = "")` | Grid yerleşimi. |
| `gui.get_text(widget)`, `gui.set_text(widget, value)` | Entry, Text, Label veya Button metnini okur ya da değiştirir. |
| `gui.on_click(widget, command)` | Düğme komutunu ayarlar ya da değiştirir. |
| `gui.invoke(widget)` | Düğmeye programla basar (kısayollar ve duman testleri). |
| `gui.after(widget, milliseconds, callback)` | Bir Bibo fonksiyonunu Tk olay döngüsünde sonra çalıştırır. |
| `gui.update(widget)` | Ana döngüye girmeden bekleyen Tk olaylarını işler. |
| `gui.destroy(widget)`, `gui.run(window)` | Widget'ı yok eder veya Tk ana döngüsünü başlatır. |
| `gui.info(title, message)`, `gui.alert(title, message)`, `gui.error_box(title, message)`, `gui.confirm(title, message)` | Mesaj diyalogları; `confirm` boolean döndürür. |

Notlar:

- Aynı üst widget içinde `pack` ve `grid` karıştırılmamalıdır; Tkinter bu
  birleşimi reddeder. Karıştırmak için alt bir `frame` kullanın.
- Düğme geri çağrısı parametre almaz; `entry` için `on_change` geri çağrısı
  gerekirse olay değerini alır.
- Tkinter Windows ve macOS resmi Python kurulumlarında gelir; Debian ve
  Ubuntu'da `python3-tk` kurun. Gerçek pencere için ekran gerekir. Başsız
  sunucuda `gui.window`, Tcl mesajını içeren çalışma zamanı hatası verir
  (`no display name and no $DISPLAY environment variable`).
- Yerel widget gerektiğinde PySide6 ve PyQt6 `py` ile kullanılabilir; `gui`
  yaygın Tkinter alt kümesine odaklanır.

## `media`

### WAV ses

WAV yardımcıları Python'un `wave` ve `struct` modüllerini kullanır ve FFmpeg
gerektirmez.

| Fonksiyon | Anlamı |
|---|---|
| `media.wav_write(path, samples, options = {})` | -1..1 arası örnekleri 16 bit PCM WAV olarak yazar. Seçenekler: `sample_rate` (44100), `channels` (1). |
| `media.wav_read(path)` | 8 veya 16 bit PCM WAV'ı normalize örnekler olarak okur. `path`, `sample_rate`, `channels`, `sample_width`, `frames`, `samples`, `seconds` döndürür. |
| `media.wav_tone(path, frequency = 440, seconds = 0.5, options = {})` | Ton üretip 16 bit PCM WAV olarak yazar. Seçenekler: `sample_rate`, `channels`, `amplitude` (0..1, varsayılan 0.5), `shape` (`"sine"` veya `"square"`). |
| `media.parse_probe(text)` | FFmpeg `-i` çıktısını `ok`, `duration`, `width`, `height`, `video_codec`, `audio_codec` alanlarına ayırır. |

```bibo
import media

written = media.wav_tone("tone.wav", 440, 0.25, {"sample_rate": 22050, "shape": "sine", "amplitude": 0.4})
info = media.wav_read("tone.wav")
print(written["frames"], info["sample_rate"], info["channels"], info["seconds"])
```

Kurallar ve sınırlar:

- Örnekler -1 ile 1 arası sayılardır; aralık dışı değerler kırpılır, NaN ve
  sonsuz reddedilir. Kanal sayısı 1-8'dir ve örnek sayısı kanal sayısına tam
  bölünmelidir. Çağrı başına en fazla 5.000.000 örnek.
- `wav_read` 8 bit işaretsiz ve 16 bit işaretli PCM WAV destekler. Daha geniş
  veya sıkıştırılmış WAV dosyaları hata verir; önce FFmpeg ile dönüştürün.
- Stereo ve çok kanallı veri iç içedir: sol, sağ, sol, sağ.
- `wav_tone` en fazla 120 saniye ses üretir.

### FFmpeg sarmalayıcıları

FFmpeg sarmalayıcıları argüman listesi kurar (kabuk yok) ve çalıştırılabiliri
`process.run` ile çalıştırır. FFmpeg'i `PATH`e kurun veya `options["ffmpeg"]`
ile yolunu verin. Seçenekler: `ffmpeg`, `timeout` (saniye), `overwrite`
(varsayılan `true`), `args` (ek FFmpeg argümanları listesi).

| Fonksiyon | Anlamı |
|---|---|
| `media.ffmpeg_path()`, `media.available()` | FFmpeg'i `PATH` üzerinde bulur. |
| `media.ffmpeg_run(args, options = {})` | FFmpeg'i ham argüman listesiyle çalıştırır; `process.run` sonuç map'ini döndürür. |
| `media.probe(input_path, options = {})` | `ffmpeg -hide_banner -i input` çalıştırır, `parse_probe` alanlarına `status` ekleyip döndürür. |
| `media.transcode(input_path, output_path, options = {})` | Dosyayı dönüştürür veya remux eder; ek kodek bayrakları `options["args"]` içine. |
| `media.thumbnail(input_path, output_path, at_seconds = 0, options = {})` | `at_seconds` anındaki bir kareyi görüntü olarak yazar. |
| `media.extract_audio(input_path, output_path, options = {})` | Videoyu atıp ses akışını yazar. |

```bibo
import media

if media.available() {
    info = media.probe("clip.mp4")
    if info["ok"] {
        print(info["duration"], info["width"], info["height"], info["video_codec"], info["audio_codec"])
    }
    result = media.transcode("clip.mp4", "small.mp4", {"args": ["-c:v", "libx264", "-crf", "28"]})
    if result["ok"] {
        print("tamam:", result["status"])
    }
    media.thumbnail("clip.mp4", "thumb.jpg", 1.5)
    media.extract_audio("clip.mp4", "audio.m4a")
} else {
    print("FFmpeg kurulu değil")
}
```

Notlar:

- `probe`, FFmpeg dosyayı okuyamazsa alanları `null` ve `ok: false` döndürür;
  değerleri kullanmadan önce `ok` kontrol edin.
- Video kodekleri, filtreler ve kapsayıcılar FFmpeg'e aittir; Bibo kodek
  paketlemez. `media` kabuk başlatmaz, argümanları liste öğesi olarak geçin.
- Kamera yakalama veya kare kare görüntü işleme için OpenCV, PyAV veya
  Pillow'u `py` ile yükleyin; `media` dosya düzeyinde ses/video işlemlerini
  kapsar.

## `game`

`game`, saf Bibo vektör ve matris yardımcılarıyla sabit adımlı döngü sağlar.
Vektörler düz listelerdir (`[x, y]`, `[x, y, z]`); matrisler satır öncelikli 16
sayılık listelerdir. Matris yardımcılarında açılar derecedir.

### Vektörler

```bibo
import game

position = game.vec3(1, 2, 3)
velocity = game.vec3(2, 0, -1)
print(game.vec3_add(position, velocity))
print(game.vec3_dot(position, velocity))
print(game.vec3_cross(game.vec3(1, 0, 0), game.vec3(0, 1, 0)))
```

- Oluşturma: `vec2(x, y)`, `vec3(x, y, z)`.
- vec2: `vec2_add`, `vec2_sub`, `vec2_scale`, `vec2_dot`, `vec2_length`,
  `vec2_normalize`, `vec2_lerp`, `vec2_distance`.
- vec3: `vec3_add`, `vec3_sub`, `vec3_scale`, `vec3_dot`, `vec3_cross`,
  `vec3_length`, `vec3_normalize`, `vec3_lerp`, `vec3_distance`.
- Skalerler: `clamp(value, low, high)`, `lerp(a, b, t)`.
- Sıfır vektörünü normalize etmek sıfır vektörünü döndürür.

### Matrisler

- `mat4_identity()`, `mat4_multiply(a, b)` (önce `b`, sonra `a` uygulanır).
- `mat4_translate(x, y, z)`, `mat4_scale(x, y, z)`.
- `mat4_rotate_x(degrees)`, `mat4_rotate_y(degrees)`, `mat4_rotate_z(degrees)`.
- `mat4_perspective(fov_degrees, aspect, near, far)` (OpenGL tarzı projeksiyon).
- `mat4_transform_vec3(matrix, vector)` vektörü `w = 1` sütunu olarak alır ve
  `w` 0 ya da 1 değilse `w`ya böler. Öteleme satır öncelikli matrisin 3, 7 ve 11.
  öğelerindedir.

```bibo
import game

model = game.mat4_multiply(game.mat4_translate(0, 5, 0), game.mat4_rotate_z(90))
point = game.mat4_transform_vec3(model, game.vec3(1, 0, 0))
print(point)   # kayan nokta yuvarlamasıyla [0, 6, 0]
projection = game.mat4_perspective(60, 16.0 / 9.0, 0.1, 100.0)
```

### Sabit adımlı döngü

`game.accumulate(accumulator, frame_delta, fixed_step, max_delta = 0.25)` saf bir
fonksiyondur: bir kare deltasını biriktiriciye ekler ve kalan `accumulator` ile
tam `steps` sayısını içeren bir map döndürür. Uzun kareler `max_delta` ile
kırpılır; böylece bir duraklama güncelleme fırtınasına yol açmaz.

`game.loop(update, render, options = {})` gerçek zamanlı sabit adımlı döngü
çalıştırır:

| Seçenek | Varsayılan | Anlamı |
|---|---|---|
| `fixed_step` | `1 / 60` | Güncelleme adımı başına saniye. |
| `max_delta` | `0.25` | Biriktiriciye verilen en büyük kare deltası. |
| `fps` | `60` | Hedef kare hızı; `0` uyumayı kapatır. |
| `max_frames` | `null` | Bu kadar kareden sonra durur; `null` ise bir geri çağrı `exit()` çağırana veya hata verene kadar sürer. |

`update(dt)` her sabit adımda bir kez; `render(alpha)` her karede bir kez
`alpha = accumulator / fixed_step` (0-1) ile çalışır. Döngü `time.clock` ve
`time.sleep` kullanır; deterministik tekrarlar için doğrudan `accumulate`
çağırın.

Çizim ve girdi hâlâ `py` ile yüklenen bir araç setinden gelir: 2D için pygame,
3D için ModernGL/Panda3D/Ursina, masaüstü araçları için `gui`/Tkinter.
`examples/interop/pygame_draw.bibo` başsız bir pygame karesi gösterir;
`examples/game/vector_demo.bibo` vektörleri, matrisleri ve döngüyü gösterir.

## `math` içinde trigonometri

Oyun modülü aynı sürümde eklenen yeni `math` fonksiyonlarına dayanır: `sin`,
`cos`, `tan`, `asin`, `acos`, `atan`, `atan2`, `degrees` ve `radians`
(trigonometrik fonksiyonlarda giriş ve çıkış radyandır). Python'un `math`
modülünü tembel bir yardımcıyla kullanırlar ve iki motorda çalışırlar.

## Sınırlar

- `gui` Tkinter ve grafik ekran ister. Tkinter widget'larını sarar; özel çizimli
  oyunlar pygame, ModernGL veya benzeri bir araç seti ister.
- `media` kodek paketlemez. FFmpeg kurulu olmalıdır; WAV yardımcıları 8 ve 16
  bit PCM kapsar.
- `game` yalnızca matematik ve döngü mantığıdır; pencere veya GPU bağlamı açmaz.
  Matris yardımcıları satır öncelikli listeler kullanır; dış kütüphanelerin
  sütun öncelikli verisini karıştırmadan önce dönüştürün.
- Bu modüller zorunlu bağımlılık eklemez: Bibo'yu veya modülleri import etmek,
  ihtiyaç duyan fonksiyonları çağırmadıkça Tkinter, FFmpeg veya üçüncü taraf
  paket istemez.
