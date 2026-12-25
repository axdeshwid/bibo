# İlk duyuru gönderisi (Türkçe)

GitHub Discussions -> Announcements kategorisine yapıştırabilirsin. İngilizcesi: [docs/github/announcement.md](../github/announcement.md)

**Başlık:** Python ile sıfırdan küçük bir programlama dili yazıyorum: Bibo

---

Merhaba, ben Axdesh. Programlama dillerinin nasıl çalıştığını öğrenmek için
Python ile sıfırdan bir dil yazıyorum. Son sürüm v0.4.0.

Bibo artık sözdizimi ağacını gezmek yerine bir bytecode derleyici ve küçük bir
yığın sanal makinesiyle çalışıyor. Yazması da kolaylaştı: girinti serbest,
satırlar işlemlerden sonra devam ediyor, koşullar her değeri kabul ediyor, `+`
metinle sayıyı birleştiriyor ve `*` metni ve listeyi tekrarlıyor. Uygulama
yaklaşık 2.890 satır Python; harici bağımlılık yok ve 344 test var.

```bibo
name = "Bibo"
age =
    3 +
    4
print("Hello, " + name + "! Age: " + age)

if "ready" and [1, 2] {
    print("ready: " + "ok" * 2)
} elif
    false
{
    print("never")
}
```

Özyinelemeli `fib(25)` bu sürümde v0.3.0'a göre yaklaşık 2,7 kat, 200.000 turluk
`while` döngüsü yaklaşık 2,6 kat daha hızlı. Her Bibo komutu Python koduyla
çalıştırıldığı için CPython'dan hâlâ `fib(25)`'te yaklaşık 18 kat, döngüde 9 kat
yavaş.

İki konuda geri bildirim istiyorum:

1. Denediysen hangi hata mesajı ya da örnek kafa karıştırıcıydı?
2. Sırada ne olsun: sözlükler, daha fazla metin fonksiyonu mu, modüller mi?

Repo: https://github.com/axdeshwid/bibo
