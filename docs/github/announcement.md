# First post (GitHub Discussions -> Announcements)

Create it at: repository -> Discussions -> New discussion -> Announcements.
If the Discussions tab is missing, enable it in Settings -> Features.

**Title:** I'm building a small programming language called Bibo

---

Hi, I'm Axdesh. I'm learning how programming languages work by building one
from scratch in Python, and I've just released v0.2.0.

Bibo has variables, `if`/`else`, `while`, functions, closures, recursion and
`break`/`continue`. The interpreter is about 1,650 lines of Python with no
dependencies.

```bibo
fn factorial(n) {
    if n <= 1 {
        return 1
    }
    return n * factorial(n - 1)
}

print(factorial(5))   // 120
```

It is not fast yet. On recursive `fib(25)` it is about 41 times slower than
CPython, because it walks the syntax tree in Python. A bytecode VM is planned
for v1.0.

I'd like two kinds of feedback:

1. If you tried it, which error message or example was confusing?
2. Which part of the code should I write about next: the lexer, the parser or
   the interpreter?

Repo: https://github.com/<your-username>/bibo

---

## Türkçe sürüm

**Başlık:** Python ile sıfırdan küçük bir programlama dili yazıyorum: Bibo

Merhaba, ben Axdesh. Programlama dillerinin nasıl çalıştığını öğrenmek için
Python ile sıfırdan bir dil yazıyorum ve v0.2.0 sürümünü yayınladım.

Bibo'da değişkenler, `if`/`else`, `while`, fonksiyonlar, closure'lar,
özyineleme ve `break`/`continue` var. Yorumlayıcı yaklaşık 1.650 satır Python;
harici bağımlılık yok.

```bibo
fn factorial(n) {
    if n <= 1 {
        return 1
    }
    return n * factorial(n - 1)
}

print(factorial(5))   // 120
```

Henüz hızlı değil: özyinelemeli `fib(25)` CPython'dan yaklaşık 41 kat yavaş,
çünkü ağaç-gezen bir yorumlayıcı kullanıyorum. v1.0 için bytecode sanal
makinesi planlıyorum.

İki konuda geri bildirim istiyorum:

1. Denediysen hangi hata mesajı ya da örnek kafa karıştırıcıydı?
2. Bir sonraki yazıda kodun hangi kısmını anlatayım: lexer, parser mı,
   interpreter mı?

Repo: https://github.com/<kullanici-adin>/bibo
