# Sürüm duyurusu: v0.11.0 (Türkçe)

GitHub Discussions -> Announcements kategorisine yapıştırabilirsin. İngilizcesi: [docs/github/announcement.md](../github/announcement.md)

**Başlık:** Bibo v0.11.0: kümeler, bit düzeyi işlemler, dilim adımları, finally, json ve time modülleri

---

Merhaba, ben Axdesh. Programlama dillerinin nasıl çalıştığını öğrenmek için
Python ile sıfırdan bir dil yazıyorum. Son sürüm v0.11.0, dil paketi.

v0.11.0 yol haritasındaki sıradaki özellikleri ekliyor; hepsi hızlı arka uçta
ve referans VM'de aynı davranışı, hataları ve çağrı izlerini veriyor:

- **Kümeler:** sıralı yazdırma ve döngülerle `{1, 2, 3}`, `set()`, birleşim
  `|`, kesişim `&`, fark `-`, simetrik fark `^`, `add`, `remove`, `discard`,
  `len`, `in`, `for`, eşitlik ve `type(k) == "set"`. Kümeler sayı, metin,
  mantıksal değer ve null tutar; `1` ile `1.0` aynı elemandır, `true` ile `1`
  farklıdır.
- **Bit düzeyi işlemler:** tam sayılarda `&`, `|`, `^`, `~`, `<<`, `>>` ve
  birleşik biçimleri; Python benzeri öncelik, mantıksal değer, ondalık sayı ve
  negatif kaydırma için anlaşılır hatalar.
- **Dilim adımları:** liste ve metinlerde `items[bas:son:adim]`,
  `items[::-1]` ve `items[::2]` dahil.
- **`finally`:** `try { ... } catch err { ... } finally { ... }` ve
  `try { ... } finally { ... }`. Finally bloğu hatalarda, `return`, `break`,
  `continue` ve `exit()` sırasında çalışır; iç içe finally tam hata satırını
  ve çağrı izini korur.
- **`json` modülü:** `json.parse`, `json.stringify`, `json.stringify(value,
  true)` ve `json.pretty`.
- **`time` modülü:** `time.timestamp`, `time.today`, `time.now`,
  `time.clock` ve `time.sleep`.
- **VS Code eklentisi 0.4.0:** `finally`, bit düzeyi işlemler ve yeni küme
  fonksiyonlarını renklendirir.

Küçük bir tat:

```bibo
import json

etiketler = {"bibo", "web", "bibo"}
print(etiketler | {"ogrenme"})       # {"bibo", "web", "ogrenme"}

fn gecerli_toplama() {
    try {
        return 1 << 4
    } finally {
        print("temizlik her zaman calisir") # return, hata ve exit() dahil
    }
}

print(gecerli_toplama(), json.stringify({"dilimler": "abcdef"[::2]}))
```

v0.10.0'da Bibo'nun kendisiyle üretilen site, `bibo run` / `serve` / `test`
komutları ve daha hızlı arka uç aynen burada. Site vitrini ve karşılaştırma
sayfaları repodan otomatik güncelleniyor.

### Nasıl alınır?

- Windows kurulum dosyası: `BiboSetup.exe` (Python 3.10 veya üzeri gerekir) ve
  `bibo-0.4.0.vsix` VS Code eklentisi sürüm sayfasında.
- Kaynaktan: `bibo test` bütün 629 testi çalıştırır; `bibo test v11 -v` yeni
  dil paketi grubunu iki motorda çalıştırır.

Takip ettiğin için teşekkürler. Geri bildirim, hata bildirimi ve küçük
örnekler memnuniyetle karşılanır.
