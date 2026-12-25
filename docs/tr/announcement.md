# İlk duyuru gönderisi (Türkçe)

GitHub Discussions -> Announcements kategorisine yapıştırabilirsin. İngilizcesi: [docs/github/announcement.md](../github/announcement.md)

**Başlık:** Python ile sıfırdan küçük bir programlama dili yazıyorum: Bibo

---

Merhaba, ben Axdesh. Programlama dillerinin nasıl çalıştığını öğrenmek için
Python ile sıfırdan bir dil yazıyorum. Son sürüm v0.3.0.

Bibo'da artık listeler, `for` döngüleri ve indeksleme var; önceki sürümlerden
fonksiyonlar, closure'lar ve özyineleme de gelmişti. Yorumlayıcı yaklaşık 1.970
satır Python; harici bağımlılık yok.

```bibo
fruits = ["apple", "banana", "cherry"]
append(fruits, "date")

for fruit in fruits {
    print(fruit)
}

print(fruits[0], fruits[-1])   // apple date
```

Henüz hızlı değil: özyinelemeli `fib(25)` CPython'dan yaklaşık 48 kat yavaş,
çünkü ağaç-gezen bir yorumlayıcı kullanıyorum. v1.0 için bytecode sanal
makinesi planlıyorum.

İki konuda geri bildirim istiyorum:

1. Denediysen hangi hata mesajı ya da örnek kafa karıştırıcıydı?
2. Sırada ne olsun: sözlükler, daha fazla metin fonksiyonu mu, modüller mi?

Repo: https://github.com/axdeshwid/bibo
