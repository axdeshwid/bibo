# Sürüm duyurusu: v0.9.0 (Türkçe)

GitHub Discussions -> Announcements kategorisine yapıştırabilirsin. İngilizcesi: [docs/github/announcement.md](../github/announcement.md)

**Başlık:** Bibo v0.9.0: şablonlar, oturumlar, SQLite ve tam bir not defteri sitesi

---

Merhaba, ben Axdesh. Programlama dillerinin nasıl çalıştığını öğrenmek için
Python ile sıfırdan bir dil yazıyorum. Son sürüm v0.9.0. v0.8.0 küçük bir
`web` modülü eklemişti; örnek site çok basit bulundu, bu yüzden bu sefer web
araç setini çok daha eksiksiz yaptım, yine harici paket olmadan.

Amiral gemisi örnek tam bir not defteri sitesi. Ana şablon ve alt şablonlar,
statik CSS ve JavaScript, SQLite veritabanı, flash mesajlı oturumlar, arama,
oluşturma/düzenleme/silme sayfaları, JSON API ve özel 404 sayfası var. Proje
kökünden çalıştır:

```powershell
python -m bibo examples/web/notes_site.bibo 8080
```

`http://127.0.0.1:8080/` adresini açınca hello world değil, gerçek bir küçük
uygulama görüyorsun.

### Web araç setinde neler var?

- **Şablonlar:** `{% extends %}` ve `{% block %}` kalıtımı, `{% include %}`,
  `{% if %}` / `{% elif %}` / `{% else %}` ve `loop.index`, `first`, `last`,
  `length` içeren `{% for %}`. `{{ name }}` değerleri varsayılan olarak HTML
  kaçışından geçer; `{{ value | raw }}` kaçışı kapatır. Filtreler: `upper`,
  `lower`, `title`, `trim`, `length`, `join`, `replace`, `default`. İfadeler
  küçük güvenli bir değerlendiriciyle çalışır; fonksiyon çağrısı ve rastgele
  Python yoktur.
- **Statik dosyalar:** `web.static(app, "/static", "public")`; doğru içerik
  türü, ikili dosyalar, index.html, engellenen klasör dışına çıkma ve özel
  404 sayfaları.
- **Çerezler ve oturumlar:** `web.sessions(app, "sessions", "secret")`
  oturum JSON dosyalarını sunucuda saklar, tarayıcıya imzalı HttpOnly çerez
  verir. `web.flash` ve `web.flashes` yönlendirme sonrası tek seferlik mesaj
  sağlar.
- **Ara katmanlar ve hatalar:** `web.before`, `web.after`,
  `web.on_error(app, 404, handler)` ile özel hata sayfaları ve
  `web.log_requests(app, true)`.
- **Dosya yükleme:** multipart formlar `req["files"]` içini doldurur;
  `web.upload`, `web.upload_text`, `web.save_upload` dosyaları okur ve kaydeder.
- **SQLite standart kütüphane modülü:** `sqlite.open`, `sqlite.execute`,
  `sqlite.query`, `sqlite.last_id`, `sqlite.close`; `?` parametreleri ve Bibo
  dostu hatalarla Python'un yerleşik sqlite3'ünü sarar.
- **Rota ekstraları:** `{path...}` joker parçaları, `web.mount` rota grupları
  ve GET rotaları için HEAD desteği.

Bibo'nun web tarzı hâlâ Python çerçevelerinden farklı: sınıf ve dekoratör
yok. Rotalar düz bir Bibo map'i, handler'lar sıradan fonksiyonlar.

Artık 575 Python testi var. `tests/test_v09.py` içindeki 12 yeni test
şablonları, statik dosyaları, çerez ayrıştırmayı, imzalı oturumları ve
kurcalamaya direnci, flash mesajlarını, before/after kancalarını, özel
404/500 sayfalarını, joker rotaları, rota gruplarını, yüklemeyi, SQLite'ı ve
not defteri sitesini hem hızlı Python arka ucunda hem referans VM'de uçtan
uca denetliyor.

Hız sayıları v0.7.0'dan beri aynı: `fib(25)` Bibo'da 0,217 sn, CPython
3.11'de 0,078 sn; 200.000 turluk döngü 0,189 sn'ye 0,090 sn; başlangıç
0,106 sn'ye 0,062 sn. Bibo bu benchmark'larda CPython'dan yaklaşık 1,7 ile
4,2 kat yavaş ve dokümanlar bunu açıkça söylüyor. `COMPARISONS.md` ve
README'nin üstündeki karşılaştırma merkezi hem hızı hem kolaylığı gösteriyor.

Web sunucusu hâlâ tek iş parçacıklı yerel bir geliştirme sunucusu, üretim
sunucusu değil. HTTPS, kullanıcı hesabı sistemi, CSRF yardımcısı veya yönetim
paneli yok. Gerçek bir herkese açık site için üretim çerçevesi ve sunucusu
kullan. Öğrenmek, küçük araçlar ve tam küçük kişisel siteler için Bibo artık
çok daha yetenekli bir yer.

Not defteri sitesini dene ve söyle:

1. Şablonlar, oturumlar ve SQLite ile ne yapardın?
2. Sıradaki web özelliği ne olmalı: tarayıcı oyun alanı, yönetim paneli yoksa
   daha fazla şablon özelliği mi?

Repo: https://github.com/axdeshwid/bibo
Sürüm: https://github.com/axdeshwid/bibo/releases/tag/v0.9.0

---

Bu yazının İngilizcesi [docs/github/announcement.md](../github/announcement.md) dosyasında.
