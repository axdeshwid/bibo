# Yerel C kütüphaneleri (`native`)

`native` modülü Python standart kütüphanesindeki `ctypes` üzerinden C
kütüphanelerini doğrudan çağırır. v2.5.0 için eklenen birinci sınıf sistem
katmanıdır: paylaşılan kütüphane veya DLL yükle, bir fonksiyonu dönüş ve argüman
türleriyle bildir, C yapıları ve dizileri oluştur, tampon geçir, geri çağrı
kaydet ve ham belleği oku ya da yaz. İki motorda da çalışır ve bağımlılık
eklemez.

Yerel çağrılar sürecin tüm izinleriyle çalışır. Güvenilen programlar içindir.
Yanlış tür, argüman sayısı veya adres yorumlayıcıyı çökertebilir; bildirimler
C kütüphanesiyle tam eşleşmelidir. Bibo'nun kum havuzu yoktur.

## API

| Fonksiyon | Anlamı |
|---|---|
| `native.load(path = null)` | Kütüphaneyi ad veya yolla açar; `null` platform destekliyorsa geçerli süreci açar. |
| `native.function(library, symbol, restype = "int", argtypes = [])` | C fonksiyonu bildirir. `restype` tür adı, tür tanıtıcısı veya `"void"`; `argtypes` tür listesidir. |
| `native.call(function_handle, args = [])` | Bildirilen fonksiyonu argüman listesiyle çağırır ve dönüştürülmüş sonucu döndürür. |
| `native.struct(fields)` | Sıralı alan adı -> tür map'inden C yapı türü tanımlar. |
| `native.pointer(type_spec)` | Başka türe işaretçi türü; `"void"` türsüz işaretçi. |
| `native.array(type_spec, count)` | Sabit boyutlu C dizi türü. |
| `native.new(type_handle)` | Sıfırlanmış yapı veya dizi örneği ayırır. |
| `native.get(struct_handle, field)` | Alan okur. |
| `native.set(struct_handle, field, value)` | Alan yazar; dizi alanları liste kabul eder. |
| `native.item(array_handle, index)` | Dizi veya tampon öğesi okur. |
| `native.set_item(array_handle, index, value)` | Dizi veya tampon öğesi yazar. |
| `native.address(handle)` | Tampon, yapı, dizi, geri çağrı, fonksiyon veya kütüphane tanıtıcısının bellek adresi. |
| `native.buffer(size_or_data)` | Bayt tamponu ayırır: pozitif boyut sıfır bayt, metin veya bayt listesi içerik verir. |
| `native.bytes(buffer_handle, length = null)` | Ham baytları 0-255 listesi olarak okur. |
| `native.write(buffer_handle, offset, data)` | Metin veya baytları tampon, dizi ya da yapıya bayt ofsetinde yazar. |
| `native.read_value(type_spec, address)` | Ham adresten sayısal, boolean, char veya işaretçi değer okur. |
| `native.write_value(type_spec, address, value)` | Ham adrese sayısal, boolean, char veya işaretçi değer yazar. |
| `native.callback(restype, argtypes, function_value)` | Bibo fonksiyonunu C fonksiyon işaretçisi olarak sarar. |
| `native.errno()` / `native.set_errno(value)` | `native.load` ile yüklenen kütüphanelerin yakaladığı C `errno` değerini okur veya yazar. |
| `native.release(handle)` | Tanıtıcıyı bırakır. C kodu işaretçisini hâlâ tutarken geri çağrıyı bırakma. |

## Tür adları

| C türü | Bibo tür adı |
|---|---|
| `void` | `"void"` (yalnızca dönüş türü) |
| işaretli / işaretsiz int | `"int"`, `"uint"`, `"int32"`, `"uint32"` |
| short / long / long long | `"short"`, `"ushort"`, `"long"`, `"ulong"`, `"longlong"`, `"ulonglong"`, `"int16"`, `"uint16"`, `"int64"`, `"uint64"` |
| 8 bit değerler | `"int8"`, `"uint8"`, `"byte"`, `"uchar"`, `"char"`, `"schar"` |
| kayan nokta | `"float"`, `"double"` |
| boolean | `"bool"` |
| boyutlar | `"size_t"`, `"ssize_t"` |
| C metni ve işaretçiler | `"string"`, `"cstring"`, `"pointer"`, `"voidp"` |
| yapı, işaretçi, dizi | `native.struct`, `native.pointer`, `native.array` tanıtıcıları |

`"string"` argümanları metin (UTF-8 kodlanır) veya `null` kabul eder; metin
dönüşleri metin ya da `null` olur. `"pointer"` argümanları adres, tampon/yapı/dizi/geri
çağrı tanıtıcısı veya `null` kabul eder; işaretçi sonuçları adrestir (NULL için
0). Tamsayı argümanlar tam sayı, kayan nokta argümanları sayı ister; `"bool"`
`true` veya `false` ister.

## C fonksiyonlarını çağırma

```bibo
import native

lib = native.load("msvcrt")                              # Linux veya macOS'ta "libc.so.6"
strlen = native.function(lib, "strlen", "size_t", ["string"])
print(native.call(strlen, ["Bibo"]))                     # 4

memset = native.function(lib, "memset", "pointer", ["pointer", "int", "size_t"])
buffer = native.buffer(5)
native.call(memset, [buffer, 65, 5])
print(native.bytes(buffer))                              # [65, 65, 65, 65, 65]
```

Türsüz işaretçiler için `native.pointer("void")` veya `"pointer"` kullanın.
İşaretçi döndüren fonksiyon adresi sayı olarak döndürür; bu sayıyı başka bir
`"pointer"` argümanına geri verebilir ya da belleği incelemek için
`native.read_value` / `native.write_value` kullanabilirsiniz.

## Yapılar, diziler ve tamponlar

```bibo
import native

Vector = native.struct({"x": "double", "y": "double", "label": "string"})
point = native.new(Vector)
native.set(point, "x", 3.5)
native.set(point, "y", -2.0)
native.set(point, "label", "origin")
print(native.get(point, "x"), native.get(point, "label"))
print(native.address(point) > 0)

Ints = native.array("int", 4)
items = native.new(Ints)
native.set_item(items, 0, 7)
print(native.item(items, 0), native.address(items) > 0)

raw = native.buffer(8)
native.write(raw, 2, [1, 2, 3])
print(native.bytes(raw))
native.write_value("int", native.address(raw), 16909060)
print(native.read_value("int", native.address(raw)))
```

`native.get` yapı değerli bir alanda yapı kopyasına tanıtıcı, dizi değerli bir
alanda alan belleğini paylaşan dizi tanıtıcısı döndürür. `native.pointer(BenimYapim)`
argüman türünü kullanıp yapı tanıtıcısını doğrudan geçebilirsiniz; ctypes
yapıya işaretçi geçirir.

## Geri çağrılar

```bibo
import native

fn compare(left, right) {
    a = native.read_value("int", left)
    b = native.read_value("int", right)
    if a < b { return 0 - 1 }
    if a > b { return 1 }
    return 0
}

lib = native.load("msvcrt")
array = native.buffer(16)
base = native.address(array)
values = [40, 10, 30, 20]
i = 0
for value in values {
    native.write_value("int", base + i * 4, value)
    i = i + 1
}
comparator = native.callback("int", ["pointer", "pointer"], compare)
qsort = native.function(lib, "qsort", "void", ["pointer", "size_t", "size_t", "pointer"])
native.call(qsort, [array, 4, 4, comparator])
```

C kodu işaretçisini tutarken geri çağrı tanıtıcısını yaşatın
(`native.release` çağırmayın). Geri çağrı argümanları ve dönüş değerleri
bildirilen fonksiyonlarla aynı tür dönüşümünü kullanır; geri çağrılar yalnızca
konumsal argüman alır.

## Sistem ve sürücü iş akışı

- **Kullanıcı alanı araçları ve yerel kütüphaneler:** DLL, paylaşılan nesne veya
  framework'ü doğrudan yükleyin, başlıkları için yapılar tanımlayın ve
  fonksiyonlarını çağırın. Bu Win32 ve POSIX API'lerini, donanım SDK'larını,
  seri/USB kütüphanelerini ve kullanıcı alanı sürücü arayüzlerini kapsar
  (örneğin Windows'ta `DeviceIoControl` veya Linux'ta sistem C kütüphanesi
  üzerinden `ioctl`).
- **Derlenmiş yapıştırıcılar:** bir kütüphane başlıklarıyla derlenen sarmalayıcı
  istiyorsa düz C ABI fonksiyonları sunan küçük bir C yapıştırıcısı yazın ve
  onu `native` ile yükleyin. `examples/native/shim/` kopyalanmaya hazır bir
  şablon (`bibo_shim.h`, `bibo_shim.c`), Linux, macOS ve Windows derleme
  komutları ve her fonksiyonu `native` ile çağıran `shim_demo.bibo` içerir.
  `tests/test_v25.py`, C derleyicisi varsa yapıştırıcıyı derleyip demoyu iki
  motorda çalıştırır.
- **Çekirdek modu sürücüler:** çekirdek sürücüsü C veya Rust, çekirdek
  başlıkları, imzalama ve ayrıcalıklı kurulum ister. Bibo çekirdek modunda
  çalışmaz. Desteklenen yol, C çekirdek sürücüsü ve onunla `native` üzerinden
  haberleşen bir Bibo kullanıcı alanı kontrol aracıdır. `examples/native/driver/`
  tüm iş akışını içerir: ioctl kodları ve istek yapısıyla `protocol.h`, Linux
  misc device çekirdek modülü iskeleti (`bibo_demo_driver.c` ve `Makefile`),
  `README.md` içinde Windows sürücü ana hattı, kullanıcı alanı taklit
  kütüphanesi (`mock_device.c`) ve Bibo kontrol aracı `device_control.bibo`.
  Araç Linux'ta `ioctl`, Windows'ta `DeviceIoControl`, sürücü olmadan
  geliştirme için `--mock` kullanır; `demo`, `read`, `write`, `reset` ve
  `version` komutları iki motorda test edilir. Saf Bibo imzalı çekirdek
  sürücüsü üretemez.

## Hatalar ve sınırlar

- `native.load` eksik kütüphaneyi ad veya yolla birlikte bildirir.
- `native.function` eksik sembolleri bildirir; yanlış argüman sayısı, bilinmeyen
  tür adı ve geçersiz tanıtıcı işlemi adlandıran çalışma zamanı hatası verir.
- Ham bellek erişimi (`read_value`, `write_value`, `address`, `write`) verdiğiniz
  adres ve ofsetlere güvenir. Yanlış adres süreci çökertebilir.
- Kütüphane yaşam döngüsü süreç tarafından yönetilir; tanıtıcılar
  `native.release` veya süreç çıkışına kadar yaşar.
- Platform varsayılanı `cdecl` dışındaki çağrı kuralları (örneğin 32 bit
  Windows'ta `stdcall`) henüz seçilemez; 64 bit platformlarda çağrı kuralı
  birleşiktir.
- Bu modül `ctypes` sarmalayıcısıdır; union, bitfield ve değişken argümanlı
  fonksiyonlar henüz açık değildir. Gerektiğinde küçük bir C yapıştırıcısı
  kullanın.
- Kum havuzu yoktur. Yalnızca güvendiğiniz kütüphaneleri yükleyin ve adresleri
  çağırın.
