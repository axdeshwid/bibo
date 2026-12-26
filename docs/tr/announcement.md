# Sürüm duyurusu: v0.8.0 (Türkçe)

GitHub Discussions -> Announcements kategorisine yapıştırabilirsin. İngilizcesi: [docs/github/announcement.md](../github/announcement.md)

**Başlık:** Bibo v0.8.0: rota map'i ve güvenli şablonlarla web uygulamaları

---

Merhaba, ben Axdesh. Programlama dillerinin nasıl çalıştığını öğrenmek için
Python ile sıfırdan bir dil yazıyorum. Son sürüm v0.8.0 ve bu sefer Bibo web
programlamayı öğrendi.

Standart kütüphanede artık küçük yerel siteler ve JSON API'leri için bir `web`
modülü var. Yalnızca Bibo ve Python standart kütüphanesi gerekiyor; kurulacak
bir şey yok. Bibo'nun web kodu kendi tarzına sahip: sınıf ve dekoratör yok.
Rota tablosu sıradan bir Bibo map'i, handler'lar sıradan Bibo fonksiyonları.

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
    "GET /greet": greet
})

web.serve(app, 8000)
```

Kolaylaştırmak istediğim birkaç şey:

- `web.input(req, "name", "guest")` rota parametreleri, query, form ve JSON
  gövdesini tek çağrıda okur.
- `web.render("...{{ name }}...", {"name": name})` değerleri varsayılan olarak
  HTML kaçışından geçirir; böylece `<script>` kazara script etiketi olmaz.
- `web.json(...)`, `web.html(...)`, `web.text(...)` ve `web.redirect(...)`
  durum kodu ve içerik türü dahil bütün yanıtı oluşturur.
- `web.handle(app, "GET", "/greet?name=Ada")` port açmadan isteği işler;
  testler ve öğrenmek için güzel.
- `web.serve(app, 8000)` yerel sunucuyu başlatır. `web.get`, `web.post` ve
  `web.fetch` dışarıya HTTP isteği yapar.

İki tam web örneği var: `examples/web/hello_site.bibo` ve
`examples/web/guestbook.bibo` (mesajları metin dosyasına kaydeder ve HTML'de
kaçırır). Rehber `docs/tr/web.md` ve `docs/web.md` dosyalarında.

GitHub'da Bibo ile Python'u hızlıca görmek için bir karşılaştırma merkezi de
ekledim:

- `COMPARISONS.md`, README'nin üstünde hız ve kolaylık tablolarıyla bağlı.
- `comparisons/ease.md` aynı küçük web uygulamasını Bibo ve Python standart
  kütüphanesiyle yan yana gösteriyor. Bibo sürümü 36 satır (22 kod satırı),
  Python sürümü 63 satır (52 kod satırı). Flask ile Python daha kısa
  olabilir ama kurulu bir paket gerekir.
- v0.7.0 hız sayıları aynı tabloda: `fib(25)` Bibo'da 0,217 sn, CPython
  3.11'de 0,078 sn; 200.000 turluk döngü 0,189 sn'ye 0,090 sn; başlangıç
  0,106 sn'ye 0,062 sn. Bibo bu testlerde CPython'dan yaklaşık 1,7 ile 4,2
  kat yavaş, daha hızlı değil. Sayfa bunu açıkça söylüyor.

Artık 563 Python testi var. `tests/test_v08.py` içindeki 17 yeni test web
uygulamasını iki motorda çalıştırıyor, gerçek HTTP sunucuları açıyor, kaçışı,
JSON ve form verisini, 404/405/500 yanıtlarını deniyor, defter örneğini
çalıştırıyor ve Python karşılaştırma uygulamasını denetliyor.

Bibo hâlâ küçük bir öğrenme dili, Python'un yerine geçmiyor. Web sunucusu
yerel bir geliştirme sunucusu, üretim sunucusu değil. Ama artık daha tam bir
küçük dünya: küçük bir site yazıp tarayıcıda açabilir ve nasıl çalıştığının
her parçasını okuyabilirsin.

`examples/web/hello_site.bibo` örneğini dene ve söyle:

1. `web` modülüyle ilk ne yapardın?
2. Sıradaki web özelliği ne olmalı: statik dosyalar, çerez/oturum yoksa
   tarayıcı oyun alanı mı?

Repo: https://github.com/axdeshwid/bibo
Sürüm: https://github.com/axdeshwid/bibo/releases/tag/v0.8.0

---

Bu yazının İngilizcesi [docs/github/announcement.md](../github/announcement.md) dosyasında.
