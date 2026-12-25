# Sürüm duyurusu: v0.6.0 (Türkçe)

GitHub Discussions -> Announcements kategorisine yapıştırabilirsin. İngilizcesi: [docs/github/announcement.md](../github/announcement.md)

**Başlık:** Bibo v0.6.0: map'ler, dilimleme, try/catch, f-string'ler ve dosyalar

---

Merhaba, ben Axdesh. Programlama dillerinin nasıl çalıştığını öğrenmek için
Python ile sıfırdan bir dil yazıyorum. Son sürüm v0.6.0; şimdiye kadarki en
büyük dil güncellemesi.

Bibo'nun hâlâ nesi eksik diye yazınca liste uzundu: map'ler, dilimleme,
`+=`, `in`, `**`, varsayılan parametreler, liste ayırma, f-string'ler, çok
satırlı metinler, hata yakalama ve dosya okuma/yazma. v0.6.0 hepsini içeriyor.

```bibo
import maps

scores = {"Ada": 90, "Sam": 75, "Lee": 84}
scores["Sam"] = 80
scores["Kai"] = 88

for name in scores {
    print(f"{name}: {scores[name]}")
}
print("names:", maps.keys(scores))
```

Map'ler metin anahtarı kullanır ve eklenme sırasını korur. `maps` modülü
`keys`, `values`, `items`, `get` ve `remove` ekler. Dilimleme listelerde ve
metinlerde çalışır (`items[1:3]`, `text[:2]`, negatif konumlar).
`for n in range(...)` artık tembel gezer, önce liste oluşturmaz.

Hatalar yakalanabilir:

```bibo
try {
    print(10 / 0)
} catch err {
    print("Error:", err)   # Error: Division by zero is not allowed.
}
```

Yakalanmayan hatalar artık oraya gelen çağrıları (`called from line 5, in
run`) ve yazım hatalarında yakın bir adı (`Did you mean 'total'?`) gösteriyor.

Diğer yenilikler: varsayılan parametreler (`fn greet(name, greeting =
"Hello")`), liste ayırma (`a, b = [1, 2]`), f-string'ler (`f"Hello,
{name}!"`), satırlara yayılan üç tırnaklı metinler, `files` modülü (`read`,
`write`, `append`, `exists`), betik adından sonraki argümanları tutan `args`,
`exit(code)` ve `is_number(value)`. Standart kütüphane
`lists.map/filter/reduce/zip`, `text.slice/count/title/pad_left/pad_right/lines`
ve `math.idiv` ile büyüdü.

Etrafından dolaşmadığım bir çakışma var: Bibo ilk sürümden beri `//` işaretini
yorum için kullanıyor; bu yüzden `7 // 2` bir yorum olarak kalıyor ve taban
bölme `math.idiv(7, 2)` ile yapılıyor. Dilim adımı (`items[::2]`) ve dilime
atama da bu sürümde yok. Kalan bütün sınırları README.tr.md listeliyor.

Artık 516 Python testi var; 123'ü `tests/test_v06.py` içinde yeni. Windows
kurulum dosyası VS Code eklentisi 0.3.0'ı içeriyor; eklenti `try`, `catch`,
`is_number`, `exit`, `**` ve `+=` gibi işlemleri renklendiriyor.

Windows'ta Python 3.11.6 ile benchmark'lar (3 çalıştırmanın en iyisi, süreç
başlangıcı dahil): özyinelemeli `fib(25)` Bibo'da 1,657 saniye, CPython
3.11'de 0,081 saniye (yaklaşık 20 kat yavaş); 200.000 turluk `while` döngüsü
Bibo'da 0,886 saniye, CPython'da 0,094 saniye (yaklaşık 9 kat yavaş).
Benchmark programları yalnızca `while`, fonksiyon ve aritmetik kullanıyor;
ölçüm aynı makinede başka programlar açıkken yapıldı.

Denersen şunları merak ediyorum:

1. Hangi özellik programını daha kısa ya da daha anlaşılır yaptı?
2. Yazarken neyin eksikliğini hissettin?

Repo: https://github.com/axdeshwid/bibo
Sürüm: https://github.com/axdeshwid/bibo/releases/tag/v0.6.0
