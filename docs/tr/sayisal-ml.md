# Sayısal diziler ve makine öğrenmesi (`numeric`)

`numeric`, Bibo'ya dizi tanıtıcıları, matris işlemleri, sayısal olarak kararlı
bir softmax ve küçük makine öğrenmesi iş yükleri için gradyan adımı yardımcısı
ekler. Üç arka ucu destekler:

| Arka uç | Gereksinim | Notlar |
|---|---|---|
| `python` | yok | 1D ve 2D diziler için yerleşik saf Python yedeği. |
| `numpy` | `python -m pip install numpy` | NumPy dizileri, istenen boyut; NumPy kuruluysa varsayılan arka uç. |
| `torch` | `python -m pip install torch` | PyTorch tensörleri; işlemler tensörün aygıtında çalışır. |

`numeric.backend()` varsayılanı döndürür (NumPy kuruluysa `numpy`, değilse
`python`). `numeric.backends()` kullanılabilir arka uçları listeler,
`numeric.available(ad)` birini kontrol eder. Açık seçim için seçenek map'inde
`{"backend": "python"}` (veya `"numpy"` / `"torch"`) verin; `dtype` seçeneği
`float64` (varsayılan), `float32`, `int64` ve `int32` kabul eder.

Diziler opak tanıtıcılardır. Veri arka uçta kalır; yalnızca `shape`, `dtype`,
`tolist` ve `item` bilgiyi Bibo'ya taşır. Bir işlemin iki operandı da aynı arka
uçtan olmalıdır. Modül iki motorda çalışır; saf Python testleri her yerde
koşar, NumPy testleri NumPy yoksa atlanır.

## API

| Fonksiyon | Anlamı |
|---|---|
| `numeric.backend()`, `numeric.backends()`, `numeric.available(ad)` | Arka uç keşfi. |
| `numeric.array(data, options = {})` | Sayı veya iç içe sayı listesinden dizi oluşturur. Python arka ucu 1D/2D; NumPy ve Torch 8 boyuta kadar kabul eder. |
| `numeric.zeros(shape, options = {})`, `numeric.ones(shape, options = {})` | Sabit diziler; `shape` `[2, 3]` gibi bir listedir. |
| `numeric.shape(a)`, `numeric.dtype(a)` | Şekil tam sayı listesi ve normalize dtype metni. |
| `numeric.tolist(a)` | İç içe Bibo sayı listelerine çevirir. |
| `numeric.item(a)` | Tek öğeli dizinin sayısını döndürür; aksi halde hata. |
| `numeric.matmul(a, b)` | İç boyutları uyan iki 2D matrisin çarpımı. |
| `numeric.dot(a, b)` | İki 1D vektörün nokta çarpımı (sayı). |
| `numeric.add(a, b)`, `numeric.subtract(a, b)`, `numeric.multiply(a, b)` | Aynı şekilli dizilerde öğe bazlı işlemler. |
| `numeric.scale(a, factor)` | Her öğeyi bir sayıyla çarpar. |
| `numeric.transpose(a)` | 2D dizinin transpozu. |
| `numeric.sum(a, axis = null)`, `numeric.mean(a, axis = null)` | Sayıya indirgeme (`axis` null) veya `0`/`1` ekseninde diziye indirgeme. |
| `numeric.softmax(a, axis = null)` | Varsayılan son eksende ya da `0`/`1` ekseninde sayısal olarak kararlı softmax. |
| `numeric.gradient_step(parameters, gradients, learning_rate)` | Girdileri değiştirmeden yeni parametreler `p - learning_rate * g` döndürür; tek dizi çifti ya da aynı uzunlukta iki tanıtıcı listesi verin. |

Seçenek map'leri doğrulanır: bilinmeyen anahtar, bilinmeyen arka uç, geçersiz
dtype, düzensiz iç içe listeler, sonlu olmayan sayılar, şekil uyuşmazlıkları ve
eksik isteğe bağlı arka uçlar net çalışma zamanı hataları verir.

## Örnek: matris işlemleri

```bibo
import numeric

a = numeric.array([[1, 2], [3, 4]])
b = numeric.array([[5, 6], [7, 8]])
print(numeric.backend(), numeric.shape(a), numeric.dtype(a))
print(numeric.tolist(numeric.matmul(a, b)))    # [[19, 22], [43, 50]]
print(numeric.tolist(numeric.transpose(a)))    # [[1, 3], [2, 4]]
print(numeric.sum(a), numeric.tolist(numeric.sum(a, 0)), numeric.tolist(numeric.mean(a, 1)))
print(numeric.dot(numeric.array([1, 2, 3]), numeric.array([4, 5, 6])))   # 32
```

## Örnek: softmax

`softmax`, üs almadan önce seçilen eksende maksimumu çıkarır; böylece büyük
logitler taşmaz.

```bibo
import numeric

logits = numeric.array([1.0, 2.0, 3.0])
print(numeric.tolist(numeric.softmax(logits)))     # yaklaşık [0.09003, 0.24473, 0.66524]
rows = numeric.array([[1.0, 2.0], [0.0, 0.0]])
print(numeric.tolist(numeric.softmax(rows, 1)))    # her satır 1'e toplanır
```

Sonuç her zaman `float64`dür; Python yedeği 2D giriş için satır ya da sütun
geçişleriyle aynı formülü hesaplar.

## Örnek: gradyan adımı ve doğrusal regresyon

`gradient_step` otomatik türev motoru değil, düz bir parametre güncellemesidir:
gradyanları açık sayısal işlemlerle (ya da arka uçta PyTorch/NumPy ile)
hesaplayıp verin. Girdiler değiştirilmez.

Yalnızca sayısal işlemlerle `y = 2x + 1` için tam doğrusal regresyon:

```bibo
import numeric

x = numeric.array([[0.0, 1.0], [1.0, 1.0], [2.0, 1.0], [3.0, 1.0]])
y = numeric.array([[1.0], [3.0], [5.0], [7.0]])
weights = numeric.zeros([2, 1])

i = 0
while i < 500 {
    prediction = numeric.matmul(x, weights)
    error = numeric.subtract(prediction, y)
    loss = numeric.mean(numeric.multiply(error, error))
    gradient = numeric.scale(numeric.matmul(numeric.transpose(x), error), 2.0 / 4.0)
    weights = numeric.gradient_step(weights, gradient, 0.1)
    i = i + 1
}
print(numeric.tolist(weights))   # [[2], [1]] değerine yakın
```

Aynı örnek `python` ve `numpy` arka uçlarında aynı sonuçları verir;
`examples/numeric/linear_regression.bibo`, `softmax.bibo` ve `matmul.bibo`
dosyalarına bakın.

## PyTorch kullanımı

PyTorch kuruluysa dizileri `{"backend": "torch"}` ile oluşturun. Tensörler
tanıtıcı olarak kalır ve işlemler tensörün aygıtındaki PyTorch çekirdekleriyle
çalışır. `tolist` ve `item` değeri CPU'ya taşıyıp ayırır. `gradient_step` düz
güncelleme yapar; PyTorch otomatik türevini kullanmak için tensörlerle `py`
üzerinden gradyan hesaplayın ya da değerleri `tolist` ile dönüştürüp geri
verin.

## Sınırlar

- Python arka ucu yalnızca 1D ve 2D dizileri ve eşit şekilli öğe bazlı
  işlemleri destekler; yedekte yayınlama (broadcasting) yoktur. Daha yüksek
  boyut veya yayınlama tarzı kod için NumPy ya da Torch kullanın.
- `numeric`, NumPy ve Torch üzerinde de ikili işlemler için yayınlamayı reddeder;
  şekiller eşleşmelidir (`matmul` iç boyutları hariç).
- Büyük diziler arka uçta kalır, ancak `tolist` tüm diziyi Bibo listelerine
  kopyalar. Çağrı başına diziler 10.000.000 öğeyle sınırlıdır.
- Otomatik türev, optimize edici durumu, veri yükleyici veya GPU bellek yönetimi
  yoktur. Büyük eğitim işleri için PyTorch'u doğrudan `py` ile kullanın ve
  tensörleri tanıtıcı olarak tutun.
- NumPy ve PyTorch, Bibo'yu çalıştıran aynı Python'a kurulan isteğe bağlı
  paketlerdir (`bibo.cmd` ve launcher, `numeric` veya `py` import edilince
  site-packages dizinlerini tembel olarak etkinleştirir).
