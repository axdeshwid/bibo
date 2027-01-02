# Bibo dil rehberi

Bu rehberde Bibo'nun değer türlerini, işlemlerini ve döngülerini örneklerle öğrenebilirsin. Listeler, map'ler, kümeler, metinler, fonksiyonlar, closure'lar ve modüllerin ardından standart kütüphane, web uygulamaları, REPL, hatalar ve dilin sınırları ele alınıyor. İlk programını yazmak için [başlangıç rehberine](getting-started.md) bakabilirsin. [İngilizce dil rehberi](../language.md) de mevcut.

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
| 14 | `=`, `+=`, `-=`, `*=`, `/=`, `%=`, `**=`, `&=`, `|=`, `^=`, `<<=`, `>>=` | atama (ifade değil, ayrı bir deyimdir) |

Notlar:

- `not x == 5` demek `not (x == 5)` demektir; `x + 1 == 6` demek `(x + 1) == 6` demektir.
- **Kuvvet:** `2 ** 10` → `1024`. `**` tekli eksiden daha sıkı bağlar: `-2 ** 2` → `-4`, `(-2) ** 2` → `4`. Negatif üs ondalıklı sonuç verir (`2 ** -1` → `0.5`). `(-1) ** 0.5` hata verir, çünkü sonuç gerçek bir sayı değildir.
- `//` Bibo'da yorum başlatır (`7 // 2` sadece bir yorum satırıdır). Aşağı yuvarlanan tam sayı bölmesi için `math.idiv(7, 2)` kullan.
- **Zincirleme karşılaştırma:** `0 <= x < 10` demek `0 <= x and x < 10` demektir; ama `x` yalnızca bir kez hesaplanır. Sonraki terimler yalnızca o ana kadarki karşılaştırmalar doğruyken hesaplanır. `in` ve `not in` dahil her karşılaştırma zincirlenebilir: `0 < count in [1, 2, 3]`.
- **`in` ve `not in`:** `2 in [1, 2, 3]` liste elemanlarını `==` ile aynı eşitlik kurallarıyla arar; `"bi" in "bibo"` metin içinde parça arar (sol taraf metin olmalıdır); `"name" in user` map anahtarlarına bakar; `2 in {1, 2}` küme elemanlarını arar. Sağ taraf liste, metin, map, küme veya tembel aralık olabilir.
- **Birleşik atama:** `total += 1`, `total = total + 1` demenin kısasıdır. `-=`, `*=`, `/=`, `%=`, `**=` ve bit düzeyi `&=`, `|=`, `^=`, `<<=`, `>>=` aynı şekilde çalışır; değişkenlerde, liste elemanlarında ve map girdilerinde kullanılabilir (`items[0] += 5`, `user["age"] += 1`). Eleman için liste ya da map ve indeks yalnızca bir kez hesaplanır. `items += [4]` yeni bir liste oluşturur (`items = items + [4]` gibi), bu yüzden eski listeye işaret eden başka değişkenler değişmez.
- Geliştirme sürümünde (v2.11.0 sonrası) `x **= 3` ifadesi `x = x ** 3` ile aynı sonucu verir. `liste[i] **= 2` hedefi ve indeksi bir kez hesaplar. İşlem başarısız olursa atama yapılmaz.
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

- `import ad` bir modülü yükler ve `ad` değişkenine bağlar. `import pkg.mathx` gibi noktalı bir ad `pkg/mathx.bibo` (ya da `pkg/mathx/__init__.bibo`) dosyasını yükler ve son parçayı, yani `mathx` adını bağlar.
- `import ad as takma` başka bir isim kullanır. `import a, b` tek satırda birkaç modül yükler.
- `from ad import üye` tek bir açık üyeyi değişkene kopyalar. `from ad import üye as takma` ismini değiştirir. `from ad import *` desteklenmiyor.
- `modül.üye` bir üyeyi okur; bu bir fonksiyon ya da `math.pi` gibi bir değer olabilir. Yalnızca modüllerin üyeleri vardır: sayı üzerinde `x.y` çalışma zamanı hatası verir. Üyeye atama yapmak (`math.pi = 3`) sözdizimi hatasıdır.
- Modül bir değerdir ve türü `"module"`dür. `print(math)` ekrana `<module math>` yazar. Aynı modülü tekrar içe aktarmak aynı modülü döndürür ve dosya ikinci kez çalışmaz; böylece modülün içindeki isimler ve listeler değerlerini korur.
- `_` ile başlayan isimler özeldir. `text._lowercase` ve `from text import _lowercase` hata verir. Bu kural standart kütüphane için de geçerlidir.
- Bibo önce standart kütüphaneye (`bibo/lib/`), sonra program klasöründe `ad.bibo`, `ad/__init__.bibo` ya da `pkg/mod.bibo` paket dosyasına bakar. Standart kütüphane isimleri (`files`, `json`, `lists`, `maps`, `math`, `random`, `sqlite`, `text`, `time`, `web`) ayrılmıştır; bu yüzden klasördeki bir `math.bibo` gerçek `math` modülünün yerini alamaz. Bir modül bulunamazsa hata mesajı standart kütüphane isimlerini sıralar.
- Modüller başka modülleri içe aktarabilir. Döngüsel içe aktarma yasaktır: `a`, `b`'yi içe aktarırken `b` de `a`'yı içe aktarırsa program `Circular import: a -> b -> a.` mesajıyla durur.
- Bir fonksiyonun içindeki `import`, diğer atamalar gibi o fonksiyon çağrısına özeldir. İsim dışarıda görünmez; `import` satırından önce okumak `Variable '...' is not defined yet.` hatası verir.
- Bir modülün içindeki kod hata verirse hata mesajı o modülün kendi dosyasını, satırını ve kaynak satırını gösterir.
- Paket klasörleri ek ayar gerektirmez: `pkg/__init__.bibo` paket modülüdür; `import pkg.mod` ya da `from pkg.mod import ad` çağrıları `pkg/mod.bibo` (ya da `pkg/mod/__init__.bibo`) dosyasını yükler. Başka bir bağlama adı için `import pkg.mod as takma` kullan.
- Yerel bir modül hazır bir fonksiyonun adıyla kendi fonksiyonunu tanımlayabilir; örneğin `files` modülü `append(path, text)` ve `read(path)` tanımlar.

[Standart kütüphanede](stdlib.md) 20 modül var. Tabloda her modülden örnek üyeler yer alıyor. Web ve SQLite örnekleri için [Web uygulamaları](#web-uygulamaları) bölümüne bak.

| Modül | Seçili üyeler |
|---|---|
| [`csv`](stdlib.md#csv) | `parse`, `stringify`, `each_row` |
| [`files`](stdlib.md#files) | `read`, `write`, `append`, `read_bytes`, `remove`, `each_line`, `size`, `read_lines` |
| [`game`](stdlib.md#game) | `clamp`, `lerp`, `vec2`, `vec2_add`, `move_towards`, `reflect`, `intersection`, `vec2_rotate` |
| [`gui`](stdlib.md#gui) | `available`, `window`, `hide`, `show`, `clear`, `set_items`, `select_item`, `set_coords` |
| [`json`](stdlib.md#json) | `parse`, `stringify`, `pretty`, `each_line`, `read`, `write` |
| [`lists`](stdlib.md#lists) | `sum`, `min`, `max`, `contains`, `find`, `any`, `all`, `partition` |
| [`maps`](stdlib.md#maps) | `keys`, `values`, `items`, `get`, `remove`, `merge`, `from_items`, `pick` |
| [`math`](stdlib.md#math) | `pi`, `e`, `power`, `idiv`, `sqrt`, `hypot`, `is_close` |
| [`media`](stdlib.md#media) | `ffmpeg_path`, `available`, `wav_write`, `wav_info`, `transcode`, `thumbnail`, `extract_audio`, `wav_channel` |
| [`native`](stdlib.md#native) | `load`, `function`, `call`, `struct`, `errno`, `set_errno`, `release`, `with_buffer` |
| [`net`](stdlib.md#net) | `tcp_listen`, `tcp_accept`, `tcp_connect`, `local_port`, `udp_socket`, `udp_send`, `udp_recv`, `recv_exact` |
| [`numeric`](stdlib.md#numeric) | `backend`, `backends`, `available`, `array`, `softmax`, `gradient_step`, `release`, `squared_distance` |
| [`paths`](stdlib.md#paths) | `join`, `normalize`, `name`, `parent`, `extension`, `stem`, `is_absolute` |
| [`process`](stdlib.md#process) | `run`, `start`, `wait`, `poll`, `pid`, `release`, `which`, `checked` |
| [`py`](stdlib.md#py) | `load`, `available`, `attr`, `set_attr`, `describe`, `bytes`, `tuple`, `call_module` |
| [`random`](stdlib.md#random) | `seed`, `random`, `randint`, `choice`, `shuffle`, `sample`, `uniform` |
| [`sqlite`](stdlib.md#sqlite) | `open`, `execute`, `execute_many`, `query`, `last_id`, `close`, `each_row`, `query_one` |
| [`text`](stdlib.md#text) | `upper`, `lower`, `capitalize`, `trim_left`, `pad_right`, `lines`, `casefold`, `normalize` |
| [`time`](stdlib.md#time) | `timestamp`, `today`, `now`, `clock`, `sleep`, `utc_iso`, `parse_iso` |
| [`web`](stdlib.md#web) | `html`, `text`, `json`, `json_parse`, `fetch`, `get`, `post`, `problem` |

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
| `sort(liste)` | Geliştirme sürümünde kararlı doğal birleştirmeli sıralama ile küçükten büyüğe sıralı yeni bir liste, asıl liste değişmez. Tüm elemanlar sayı ya da tümü metin olmalı |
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

`files` UTF-8 metinlerini (`read`, `write`, `append`) ve 0-255 bayt değerleri listeleriyle ham ikili veriyi (`read_bytes`, `write_bytes`, `append_bytes`) okur ve yazar. Göreli yollar programı başlattığın klasöre göre hesaplanır.

| Fonksiyon | Görevi |
|---|---|
| `read(yol)` | Dosyanın tamamını metin olarak döndürür. Dosya yoksa `File 'notes.txt' was not found.` hatası verir |
| `write(yol, metin)` | Dosyayı oluşturur ya da içeriğini `metin` ile değiştirir |
| `append(yol, metin)` | Dosyanın sonuna `metin` ekler; dosya yoksa oluşturur |
| `exists(yol)` | Yol varsa `true` |
| `is_file(yol)` | Yol var olan bir dosyaysa (klasör değilse) `true` |
| `is_dir(yol)` | Yol var olan bir klasörse (dosya değilse) `true` |
| `read_bytes(yol)` | Dosyanın tamamını bayt değerleri (0-255 tam sayıları) listesi olarak döndürür |
| `write_bytes(yol, veri)` | Dosyayı oluşturur ya da içeriğini 0-255 bayt listesiyle değiştirir |
| `append_bytes(yol, veri)` | Dosyanın sonuna 0-255 bayt değerleri ekler |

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

`web` artık yerel siteler ve JSON API'leri için eksiksiz bir standart kütüphane modülü. Yalnızca Bibo ve Python standart kütüphanesiyle çalışır; kurulacak paket yoktur. Tam rehber [`docs/tr/web.md`](web.md) dosyasında.

En iyi örnek [`examples/web/notes_site.bibo`](../../examples/web/notes_site.bibo): şablonlar, statik CSS/JavaScript, SQLite, oturumlar, CSRF korumalı formlar, gövde sınırı, flash mesajları, arama, düzenleme/silme, JSON API ve özel 404 ile 403 sayfaları olan tam bir not defteri sitesi:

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

Bibo'nun web tarzı Python çerçevelerinden bilerek farklı: sınıf ve dekoratör yok, yalnızca rota map'leri ve sıradan fonksiyonlar var. Handler içindeki hatalar sunucuyu durdurmaz, `500` yanıtına döner; özel 500 sayfası yoksa istemci yalnızca `500 - Internal server error` görür. Varsayılan kip istekleri sırayla işler. Eşzamanlı çalıştırma seçenekleri için [web rehberine](web.md) bak. Python ile yan yana karşılaştırma için [`karsilastirma.md`](karsilastirma.md) ve [`comparisons.md`](../comparisons.md) sayfalarına bak.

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
| `raise(deger)` | Programı `deger` mesajıyla durdurur ya da yakalanmış hata değerini yeniden fırlatır; `raise deger` deyim biçimidir | `raise("Not allowed")` |
| `exit(kod?)` | Programı verilen çıkış koduyla hemen durdurur (varsayılan 0). `try` / `catch` bunu yakalamaz | `exit(1)` |
| `assert(kosul, mesaj?)` | Test yardımcısı: `kosul` yanlışsa geçerli testi durdurur | `assert(total == 3)` |
| `assert_true(deger, mesaj?)` / `assert_false(deger, mesaj?)` | Boolean beklentileri için test yardımcıları | `assert_true(hazir)` |
| `assert_equal(gercek, beklenen, mesaj?)` / `assert_not_equal(gercek, beklenmeyen, mesaj?)` | İki Bibo değerini karşılaştıran test yardımcıları | `assert_equal(add(2, 3), 5)` |
| `test(ad, fonksiyon)` | Proje test dosyasında `bibo test` için adlandırılmış test kaydeder | `test("toplama", test_add)` |
| `fail(mesaj?)` | Geçerli testi başarısız olarak durdurur | `fail("uygulanmadı")` |

`error(mesaj)` standart kütüphanenin hatalı argümanları bildirme şeklidir. Kendi fonksiyonlarında da çağırabilirsin; örneğin `if age < 0 { error("Age cannot be negative.") }` programı bu cümleyle, dosya, satır ve `^` işaretçisiyle durdurur.

`args`, betik adından sonra yazılan komut satırı argümanlarının metin listesidir. `bibo greet.bibo Sam 18` için `args == ["Sam", "18"]` olur. Argüman verilmezse ve REPL'de boş listedir.

### Etkileşimli kabuk (REPL)

`bibo` komutunu (ya da kaynak klasörde `python -m bibo` komutunu) argümansız çalıştırınca ya da açıkça `bibo repl` yazınca REPL açılır. Yazdığın her satırı hemen çalıştırır ve ifadelerin sonucunu ekrana yazar:

```text
Bibo 2.11.0 - interactive shell
Press Ctrl+D (on Windows: Ctrl+Z, then Enter) to exit, or type :help.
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

REPL, `(`, `[` ya da `{` kapanmamışken ve satır bir işlemle (`+`, `**`, `+=` gibi), `and`, `or`, `not`, `in`, `else`, `elif`, `catch` ya da `finally` ile bittiğinde `... ` istemiyle okumaya devam eder. Tamamlanmış üst düzey bir `if` sonraki satırda `elif` ya da `else` ile, tamamlanmış bir `try` ise `catch` ya da `finally` ile genişletilebilir; sonraki satır yeni bir deyimse bekleyen blok önce çalışır. Hemen çalışmasını istiyorsan `} else {` ya da `} catch err {` kısmını kapanış satırına yaz. REPL komutları için `:help`, oturumda tanımlanan değişken ve fonksiyonlar için `:vars`, çıkmak için `:quit` (ya da `:exit`) yazabilirsin; `exit()` de kabuktan çıkar ve çıkış kodunu döndürür. Python'un `readline` modülü varsa Tab anahtar kelimeleri, yerleşikleri ve oturum adlarını tamamlar; komut geçmişi `~/.bibo_history` dosyasına kaydedilir. [Bibo IDE](ide.md) (`bibo ide`) aynı REPL'i Terminal sekmesinde çalıştırır ve Windows'ta da geçmişte gezinmeyi sağlar.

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

`try` / `catch` çalışma zamanı hatasını yakalar. `catch` değişkeni metinle uyumlu bir hata değeridir: yazdırma ve metin birleştirmede mesajı kullanır; ayrıca `err.kind`, `err.message`, `err.line`, `err.col`, `err.filename` ve `err.trace` alanları vardır. `trace`, `function`, `line` ve `column` anahtarlı map'lerden oluşan bir listedir:

```bibo
try {
    print(10 / 0)
} catch err {
    print(err)                     # Division by zero is not allowed.
    print(err.kind, err.line)      # RuntimeError 2
    print("problem: " + err.message)
}
```

Çalışma zamanı hatası fırlatmak için `raise deger`, `raise(err)` ya da `raise("mesaj")` kullan. `catch` bloğu içinde `raise err` yakalanan hatayı türü, mesajı, satırı ve sütunu koruyarak yeniden fırlatır. `raise` yumuşak bir anahtar kelimedir: eski kod `raise` adını değişken ya da fonksiyon olarak kullanmaya devam edebilir ve `raise("...")` hazır fonksiyonu çağırır.

```bibo
try {
    raise "Bad input"
} catch err {
    print(err.kind, err.message, err.line)   # RuntimeError Bad input 2
    raise err
}
```

Hata mesajları dilin hedef kitlesi uluslararası olduğu için İngilizcedir.

### Bilinen sınırlar (v2.2.0)

- VS Code eklentisi 0.8.0 bir dil sunucusu istemcisi içerir (tanılama, tamamlama, hover, semboller, tanıma gitme ve biçimlendirme). `bibo lsp` Language Server Protocol'ü stdio üzerinden konuşur, yani diğer editörler bağlanabilir; ancak hazır eklenti yalnızca VS Code içindir.
- Tuple yok. Kümeler var (`{1, 2}`, `set()`); map'ler her zaman metin anahtarı kullanır ve `maps.items` `[anahtar, deger]` listeleri döndürür.
- Liste ve metin metotları yok (`"abc".upper()` çalışmaz). Bunun yerine standart kütüphane fonksiyonlarını ve modülleri kullan.
- Dilimler `bas:son:adim` biçimini destekler; dilime atama (`items[1:2] = [9]`) ve map dilimleme desteklenmiyor.
- Bibo `//` işaretini yorum için kullanır; `7 // 2` bir yorumdur, taban bölme değildir. `math.idiv(7, 2)` kullan.
- `**` negatif bir sayının ondalıklı kuvvetinde hata verir (`(-1) ** 0.5`).
- `try` / `catch` yalnızca çalışma zamanı hatalarını yakalar. `catch` değişkeni alanları olan metin uyumlu bir hata değeridir, ama tüm hataların türü `RuntimeError`'dır (özel hata türleri henüz yok). `finally` `catch` ile ya da tek başına çalışır. Programın kendi sözdizimi hataları yakalanmaz; içe aktarılan bir modülün sözdizimi hatası yakalanır.
- `range` yalnızca doğrudan bir `for` döngüsünün içinde tembeldir. `numbers = range(1000000)` yine gerçek bir liste oluşturur; saklanan çok büyük aralıklar bellek kullanır.
- Anahtar kelimeli argüman, isimsiz fonksiyon (`fn(x) { ... }`) ya da lambda yoktur.
- Varsayılan parametre değerleri tanım anında bir kez hesaplanır. Varsayılan olarak kullanılan liste ya da map tüm çağrılar tarafından paylaşılır (Python'daki gibi).
- `global` veya `nonlocal` yok: bir fonksiyon dıştaki değişkene atama yapamaz. Yeni değeri `return` ile döndür. Fonksiyon içinde atanan bir isim tüm çağrı boyunca yereldir; bu yüzden yerel değişkeni atadıktan sonra oku.
- Sınıf ya da nesne yoktur. Yalnızca modüllerin ve yakalanmış hata değerlerinin üyeleri vardır; liste, metin, map ve `lazy_range` değerleri indekslenebilir.
- Paket klasörleri ve noktalı import'lar (`import pkg.mod`, `from pkg.mod import ad`) çalışır; ancak `from x import *` desteklenmiyor ve döngüsel içe aktarma yasak. Paket alt modülleri doğrudan `pkg/mod.bibo` ya da `pkg/mod/__init__.bibo` dosyasından yüklenir; `pkg/__init__.bibo` yalnızca `pkg` kendisi içe aktarıldığında çalışır.
- Standart kütüphane isimleri (`files`, `json`, `lists`, `maps`, `math`, `random`, `sqlite`, `text`, `time`, `web`) ayrılmıştır; aynı adlı bir yerel dosya bunların yerini alamaz.
- İçe aktarılan modül dosyaları yalnızca standart kütüphanede ve program klasöründe (oradaki paket klasörleri dahil) aranır.
- `files` metin yardımcıları yalnızca UTF-8 kullanır; ikili veri için 0-255 bayt listeleriyle `read_bytes`, `write_bytes` ve `append_bytes` kullanılır. Göreli yollar betiğin klasörüne değil, programı başlattığın klasöre göredir.
- REPL referans VM'i kullanır (CLI ve `run()` hızlı arka ucu kullanır) ve geçmişi yalnızca Python'un `readline` modülü varsa tutar. Tamamlanmış bir `if` ya da `try` bloğu, sonraki satırda `elif`/`else` ya da `catch`/`finally` ile genişletilebilsin diye bir satır bekler; boş satır ya da sonraki deyim onu çalıştırır.
- Atama bir deyimdir: `x = y = 1` çalışmaz ve `=` ifade içinde kullanılamaz.
- Sayılarda ondalık ayırıcı noktadır: `3,14` değil `3.14`.
- Özyineleme korumalıdır; sonsuz özyineleme temiz bir hata verir. İki motor da 1.000 iç içe çağrıda durur ve aynı Bibo hatasını bildirir.
- `python -m bibo` yedeği Python'un `runpy` başlangıç yükünü ekler; en hızlı başlangıç için `bibo` / `bibo.cmd` ya da `python -S bibo/launcher.py` kullan.
- Hızlı arka uç yalnızca program çalıştırmada ve `run()` çağrısında varsayılandır. Etkileşimli REPL hâlâ referans VM'i kullanır.
- `web.serve` varsayılan olarak yerel HTTP ile çalışır. Seçeneklerle TLS, paralel istek işleme ve birden çok işçi süreç kullanılabilir. [Web rehberi](web.md) bu ayarları açıklar.
- Web oturumları var; `web.password_hash` / `web.verify_password` ve CSRF yardımcıları şifre saklama ile formları korumayı kapsar, ancak kullanıcı hesabı sistemi, hız sınırlama ve yönetim paneli yoktur. Oturumlar bir klasörde JSON dosyaları kullanır; en az 32 karakterlik zorunlu bir sır ve sunucu tarafında son kullanma tarihi vardır. `web.random_secret()` kullan, klasörü gizli tut ve HTTPS arkasında `secure = true` ver.
- Şablonlar bilerek küçüktür: özel filtre, makro, bloklarda `super` ve rastgele fonksiyon çağrısı yoktur. `{% for %}` boş döngüler için `{% else %}` dalını destekler.
- Yüklenen dosyalar belleğe okunur; `web.max_body_size` gövde ve yüklemeleri sınırlar (varsayılan 2 MB; sınırı kapatmak için `0` ya da `null` ver), virüs taraması yoktur. Tek veritabanı modülü SQLite'tır; ORM veya migration sistemi yoktur.
- `web.fetch` yalnızca `http://` ve `https://` adreslerini çağırır, http/https yönlendirmelerini izler, yanıt boyutunu sınırlar (varsayılan 1 MB) ve son yanıtı döndürür; çerez, vekil sunucu veya akış desteği yoktur. Makinenin ulaşabildiği her adrese erişebilir; herkese açık bir sunucudan güvenilmeyen adresleri ona verme. Basit HTTP istekleri ve öğrenme içindir, tam bir HTTP istemcisi değildir.
- Bibo kodu onu çalıştıran kullanıcının izinleriyle çalışır. `files.*` kullanıcının erişebildiği her dosyayı okuyabilir, yazabilir ve silebilir; güvenilmeyen Bibo programlarını yalnızca işletim sistemi düzeyinde sandbox içinde çalıştır. `run()` çağrılarını birden çok iş parçacığından kullanmak test paketiyle desteklenir; her çağrı kendi stdout/stdin nesnelerini kullanmalı ve değiştirilebilir değer paylaşılmamalıdır.
- `files` metin yardımcıları yalnızca UTF-8 okur ve yazar. Ham baytlar için `read_bytes`/`write_bytes`, yüklenen baytlar için yükleme yardımcılarını, yapılandırılmış veri için SQLite'ı kullan.

## 2.12.0 ile veri gruplama

`lists.chunks(items, 3)` listeyi en fazla üçer elemanlık parçalara ayırır. `lists.group_by(items, key_fn)` metin anahtarlarına göre gruplarken giriş sırasını korur. `maps.merge(base, overrides)` yüzeysel kopya oluşturur ve çakışmada ikinci haritanın değerini alır.

## v2.11.0 ile bellek ve toplu işlemler

- `lazy_range(start, stop, step)` değişmez bir aralıktır. Sınırlar `range` ile aynıdır. Adım sıfır olamaz. Tekrar dolaşılabilir ve dilimlenebilir.
- `files.each_line(path, callback)` her UTF-8 satırını sonlandırıcısı olmadan iletir. İşlev `false` döndürünce okuma durur. Sonuç işlenen satır sayısıdır.
- `numeric.release(a)` diziyi kayıttan çıkarır. Diğer adlar da geçersiz olur.
- `sqlite.execute_many(db, sql, rows)` bir parametre listeleri listesi alır ve etkilenen satır sayısını döndürür. Hata halinde grup geri alınır. SQLite `OR ROLLBACK` tüm işlemi sonlandırabilir.

## v2.12.0 ile büyük veri

`sqlite.each_row(db, sql, callback, params = [], batch_size = 256)` her satır için yeni bir map verir. 1 ile 4096 arasında tam sayı büyüklüğünde gruplar okur. Yalnızca `false` dönerse durur. Sonuç, son satır dahil iletilen satır sayısıdır. Sıra önemliyse SQL sorguna `ORDER BY` ekle. Hata çağırana iletilir ve imleç kapatılır. Bağlantıyı açan kod `finally` içinde kapatmalıdır. Sonuçların hepsini saklayacaksan `sqlite.query` kullan. [Çalışan örnek](../../examples/stream_rows.bibo).

`lists.unique` ilk görülen değeri tutar. Örneğin `[true, 1, 1.0, 0, false]` girdisinden `[true, 1, 0, false]` çıkar. Sayı, metin, mantıksal değer ve null içeren listelerde ortalama süre doğrusal, ek bellek farklı değer sayısıyla orantılıdır. İç içe değerlerin karşılaştırılması kareli süre alabilir.
