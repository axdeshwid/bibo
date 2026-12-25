# First post (GitHub Discussions -> Announcements)

Create it at: repository -> Discussions -> New discussion -> Announcements.
If the Discussions tab is missing, enable it in Settings -> Features.

**Title:** I'm building a small programming language called Bibo

---

Hi, I'm Axdesh. I'm learning how programming languages work by building one
from scratch in Python. The latest release is v0.3.0.

Bibo now has lists, `for` loops and indexing, on top of functions, closures
and recursion from earlier releases. The interpreter is about 1,970 lines of
Python with no dependencies.

```bibo
fruits = ["apple", "banana", "cherry"]
append(fruits, "date")

for fruit in fruits {
    print(fruit)
}

print(fruits[0], fruits[-1])   // apple date
```

It is not fast yet. On recursive `fib(25)` it is about 48 times slower than
CPython, because it walks the syntax tree in Python. A bytecode VM is planned
for v1.0.

I'd like two kinds of feedback:

1. If you tried it, which error message or example was confusing?
2. What should come next: maps, more string functions, or modules?

Repo: https://github.com/axdeshwid/bibo

---

## Türkçe sürüm

**Başlık:** Python ile sıfırdan küçük bir programlama dili yazıyorum: Bibo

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
