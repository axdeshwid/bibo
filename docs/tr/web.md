# Bibo ile web uygulamaları

Bibo v0.10.0 standart kütüphanede eksiksiz ve öğrenmesi kolay bir web araç
seti sunar. Yalnızca Bibo ve Python standart kütüphanesiyle çalışır; ek paket
kurmak gerekmez:

- rota map'leri, URL parametreleri, joker rotalar, rota grupları ve statik
  dosyalar
- döngü, koşul, filtre, include ve şablon kalıtımı olan güvenli HTML
  şablonları
- HTML, metin, JSON ve yönlendirme yanıtları
- çerezler, imzalı sunucu taraflı oturumlar ve flash mesajları
- `before` / `after` ara katmanları ve özel hata sayfaları
- dosya yükleme (`multipart/form-data`)
- gerçek veritabanlı uygulamalar için küçük bir SQLite modülü
- yerel HTTP sunucusu ve HTTP istemcisi
- `web.json_parse`, `web.escape` ve `web.today` yardımcıları
- port açmadan istek denemek için `web.handle`

Amiral gemisi örnek
[`examples/web/notes_site.bibo`](../../examples/web/notes_site.bibo):
şablonlar, statik CSS/JS, SQLite, oturumlar, flash mesajları, arama, JSON API
ve özel 404 sayfası olan eksiksiz bir not defteri. Proje kökünden çalıştır:

```powershell
bibo serve examples/web/notes_site.bibo 8080
```

Sonra `http://127.0.0.1:8080/` adresini aç.

## Hızlı başlangıç

```bibo
import web

fn home(req) {
    name = web.input(req, "name", "world")
    body = web.render("<h1>Merhaba, {{ name }}!</h1>", {"name": name})
    return web.html(web.page("Ana Sayfa", body))
}

fn hello(req) {
    return web.json({"mesaj": "Merhaba, " + web.input(req, "name", "world") + "!"})
}

app = web.app({
    "GET /": home,
    "GET /api/hello": hello
})

web.serve(app, 8080)
```

Bibo'nun web tarzında sınıf ve dekoratör yoktur. Rotalar düz bir Bibo map'i,
handler'lar sıradan fonksiyonlardır ve şablonlar değerleri varsayılan olarak
HTML kaçışından geçirir.

## Rotalar ve uygulamalar

`web.app(routes)` bir uygulama oluşturur. `routes` anahtarları
`"METHOD /yol"`, değerleri handler fonksiyonlarıdır. Rota kalıpları:

- `{name}`: tek yol parçası, URL'den çözülüp `req["params"]["name"]` içine
  konur
- sonda `{path...}`: eğik çizgiler dahil kalan yolu yakalar

```bibo
app = web.app({
    "GET /": home,
    "GET /users/{name}": user_page,
    "GET /files/{path...}": file_page,
    "POST /api/echo": echo
})
```

| Fonksiyon | Görevi |
|---|---|
| `web.app(routes)` | Rota map'inden uygulama oluşturur |
| `web.route(app, method, path, handler)` | Tek rota ekler |
| `web.mount(app, prefix, routes)` | Bir rota map'ini URL öneki altına ekler |
| `web.static(app, prefix, folder)` | `folder` içindeki dosyaları `prefix` altında güvenle sunar |
| `web.serve(app, port)` | `127.0.0.1` üzerinde yerel sunucu başlatır (varsayılan port 8000) |
| `web.handle(app, method, path, body, headers)` | Port açmadan tek isteği işler |

`web.serve(app)` varsayılan olarak 8000 portunu kullanır. 8000 doluysa 8080
gibi başka bir port ver.

### Statik dosyalar

```bibo
web.static(app, "/static", "public")
```

`public/style.css` dosyasını `/static/style.css`, `public/logo.png` dosyasını
`/static/logo.png`, `public/index.html` dosyasını `/static` ve `/static/`
adreslerinde sunar. İçerik türünü ayarlar, ikili dosyaları bayt olarak
gönderir, `..` ile klasör dışına çıkmayı engeller ve olmayan dosyalarda 404
döner. Özel 404 handler'ı burada da uygulanır.

## İstekler

Her handler bir istek map'i alır:

| Anahtar | Tür | Anlamı |
|---|---|---|
| `"method"` | metin | `"GET"`, `"POST"`, ... |
| `"path"` | metin | Çözülmüş URL yolu |
| `"url"` | metin | Özgün yol ve query |
| `"query"` | map | Query değerleri |
| `"params"` | map | `{name}` rota parçalarından gelen değerler |
| `"headers"` | map | İstek başlıkları, adlar küçük harfle |
| `"cookies"` | map | Çözülmüş çerezler (değerler URL'den çözülür) |
| `"body"` | metin | Ham gövde metni |
| `"form"` | map | URL-encoded veya multipart form alanları |
| `"json"` | değer veya null | Ayrıştırılmış JSON gövdesi |
| `"files"` | map | Form alanı adına göre yüklenen dosyalar |
| `"client"` | metin | İstemci IP'si (`web.handle` için `"local"`) |
| `"host"` | metin | Host başlığı |
| `"scheme"` | metin | Yerel sunucu için `"http"` |
| `"session"` | map | `web.sessions(app)` açıksa oturum verisi |
| `"error"` | metin | Özel hata handler'ında hata mesajı |

`web.input(req, key, default)` sırayla rota parametreleri, query, form ve JSON
nesnesine bakar:

```bibo
name = web.input(req, "name", "guest")
```

### Dosya yükleme

Multipart formlar `req["files"]` içine ayrıştırılır. Her dosya map'inde
`"filename"`, `"content_type"`, `"size"` ve `"data"` (ham baytlar) olur.

```bibo
fn upload(req) {
    file = web.upload(req, "file")
    if file == null {
        return web.text("Bir dosya seç.", 400)
    }
    text = web.upload_text(file)              # UTF-8 metin
    written = web.save_upload(file, "uploads/" + file["filename"])
    return web.json({"saved": written, "text": text})
}
```

## Yanıtlar

Handler düz metin (200 HTML yanıtı sayılır) veya şu yardımcıları döndürebilir:

| Yardımcı | Sonuç |
|---|---|
| `web.html(body, status = 200)` | HTML yanıtı |
| `web.text(body, status = 200)` | Düz metin yanıtı |
| `web.json(value, status = 200)` | JSON yanıtı |
| `web.redirect(url, status = 302)` | `Location` başlıklı yönlendirme |

Yanıt map'inde `"status"`, `"headers"`, `"body"` ve `"set_cookies"` olur.

### Çerezler

`web.cookie(response, name, value, max_age, path, http_only, same_site)`
bir `Set-Cookie` başlığı ekler. `web.delete_cookie(response, name)` çerezi
sona erdirir. Çerez değerleri otomatik URL kodlanır, `req["cookies"]`
içinde geri çözülür.

### JSON, kaçış ve tarih

- `web.json_parse(source)` JSON metnini Bibo map'leri, listeleri, metinleri,
  sayıları, boolean'ları ve null değerlerine çevirir. Bozuk JSON satır ve
  sütun bilgisiyle hata verir. Proje sitesi benchmark sonuçlarını
  `benchmarks/results/*.json` bu fonksiyonla okur.
- `web.escape(value)` elle Bibo koduyla kurulan HTML için bir değeri
  HTML-kaçışından geçirir. `web.render` şablon çıktısını zaten kaçırır.
- `web.today()` bugünün yerel tarihini `YYYY-MM-DD` olarak döndürür.

## Şablonlar

`web.render(template, values)` satır içi şablonu işler.
`web.render_file(name, values)` ise `web.set_templates(folder)` ile ayarlanan
klasörden dosya yükler. Satır içi şablonlar da bu klasörden dosya
içe aktarabilir.

```bibo
web.set_templates("templates")
html = web.render_file("home.html", {"title": "Merhaba", "items": [1, 2, 3]})
```

Desteklenen sözdizimi:

- `{{ value }}`: varsayılan olarak HTML kaçışlı çıktı. Nokta map anahtarı
  okur (`user.name`), `user["name"]` de çalışır. Eksik değer açık hata verir;
  `default` filtresi kullanılırsa vermez.
- Filtreler: `raw` / `safe`, `escape`, `upper`, `lower`, `title`, `trim`,
  `length` / `len`, `default(value)`, `join(separator)`, `replace(old, new)`.
- `{% if expr %}`, `{% elif expr %}`, `{% else %}`, `{% endif %}`;
  karşılaştırmalar, `and`, `or`, `not`, literaller ve matematik desteklenir.
- `{% for item in items %}` listeler, metinler, map anahtarları ve kümeler
  üzerinde. Özel `loop` map'inde `index`, `index0`, `first`, `last`,
  `length` olur.
- `{% for key, value in data %}` map veya iki elemanlı çiftler üzerinde.
- `{% include "partial.html" %}` ve `{% block name %}...{% endblock %}` ile
  `{% extends "base.html" %}` kalıtımı. Çocuk blok ebeveyn bloğunu ezer.
  Include ve ebeveynler şablon klasörünün dışına çıkamaz.
- `{# yorum #}` yorumları.

İfadeler küçük güvenli bir değerlendiriciyle çalışır: değer okuma, literal
(küme literalı `{1, 2}` dahil), karşılaştırma, mantık, temel matematik, bit
düzeyi işlemler ve küme işlemleri (`|`, `&`, `-`, `^`) var; fonksiyon çağrısı
veya rastgele Python yok. Küme değerleri sırayla gezilebilir ve
`{{ items }}` ile yazdırılabilir.

`web.page(title, body)` şablon dosyası olmadan küçük sayfalar için basit bir
tam sayfa sarıcıdır.

## Oturumlar ve flash mesajları

```bibo
web.sessions(app, folder = "sessions", secret = "bibo-dev-secret", cookie_name = "bibo_session")
```

Oturumlar `folder` içinde JSON dosyaları olarak saklanır. Tarayıcıya imzalı
bir oturum kimliği çerezi (`HttpOnly`, `SameSite=Lax`) verilir; veriyi
okuyamaz veya değiştiremez. `req["session"]` normal bir Bibo map'idir; `before`
kancalarından önce yüklenir, `after` kancalarından sonra kaydedilir. Boş
oturum çerezi siler.

```bibo
fn login(req) {
    req["session"]["user"] = web.input(req, "name", "guest")
    web.flash(req, "Hoş geldin!")
    return web.redirect("/profile")
}

fn profile(req) {
    messages = web.flashes(req)      # flash mesajlarını döndürür ve temizler
    return web.json({"user": req["session"]["user"], "messages": messages})
}
```

Gerçek bir sitede varsayılan sırrı değiştir ve oturum klasörünü gizli tut.
Üretim için üretim çerçevesi ve sunucusu kullan.

## Ara katmanlar ve özel hatalar

```bibo
fn require_login(req) {
    if req["path"] == "/private" and "user" not in req["session"] {
        return web.text("Yasak", 403)
    }
    return null
}

fn security_headers(req, response) {
    response["headers"]["X-Content-Type-Options"] = "nosniff"
    return response
}

fn custom_404(req) {
    return web.html(web.render_file("404.html", {"path": req["path"]}), 404)
}

web.before(app, require_login)       # erken durdurmak için yanıt döndür, yoksa null
web.after(app, security_headers)     # değiştirilmiş yanıt döndür, yoksa null
web.on_error(app, 404, custom_404)   # her durum kodu için özel sayfa
web.log_requests(app, true)          # METHOD path -> status yazdırır
```

Özel 500 handler'ında `req["error"]` hata mesajını taşır. Handler içindeki
hatalar yakalanır ve sunucuyu durdurmadan 500 yanıtına dönüşür.

## Sunucu açmadan istek deneme

`web.handle(app, method, path, body = "", headers = {})` tüm dispatch hattını
aynı süreçte çalıştırır: rotalar, statik dosyalar, ara katmanlar, oturumlar,
çerezler ve hata handler'ları dahil. Test paketi iki motoru da soket açmadan
böyle dener.

## HTTP istemcisi

```bibo
import web

response = web.get("https://example.com/")
print(response["status"])

response = web.post(
    "http://127.0.0.1:8080/api/notes",
    '{"title": "Merhaba", "body": "Bibo web"}',
    {"Content-Type": "application/json"}
)
print(response["status"], response["json"])
```

`web.fetch(url, method = "GET", body = "", headers = {})`; `"status"`,
`"headers"`, `"body"` ve `"json"` anahtarlı map döndürür. Bağlantı hataları
okunaklı Bibo hatasına döner. Yönlendirmeleri izler; çerez yönetimi ve akış
desteği yoktur.

## SQLite veritabanı modülü

`sqlite` standart kütüphane modülü Python'un yerleşik `sqlite3` modülünü sarar.
Kullanıcı değerlerini her zaman `?` yer tutucularıyla ver:

```bibo
import sqlite

db = sqlite.open("notes.db")
sqlite.execute(db, "CREATE TABLE IF NOT EXISTS notes (id INTEGER PRIMARY KEY AUTOINCREMENT, title TEXT, body TEXT)")
sqlite.execute(db, "INSERT INTO notes (title, body) VALUES (?, ?)", ["Merhaba", "Dünya"])
print(sqlite.last_id(db))                  # 1
rows = sqlite.query(db, "SELECT id, title FROM notes ORDER BY id")
print(rows)                                # [{"id": 1, "title": "Merhaba"}]
sqlite.close(db)
```

| Fonksiyon | Görevi |
|---|---|
| `sqlite.open(path)` | Veritabanı dosyasını açar/oluşturur; `":memory:"` geçicidir |
| `sqlite.execute(db, sql, params = [])` | INSERT, UPDATE, DELETE, CREATE TABLE, ... |
| `sqlite.query(db, sql, params = [])` | SELECT çalıştırır, satır map'leri listesi döndürür |
| `sqlite.last_id(db)` | Son INSERT'in satır kimliği |
| `sqlite.close(db)` | Bağlantıyı kapatır |

SQL hataları SQLite mesajıyla Bibo hatasına döner; `try` / `catch` çalışır.

## Notes örneği

`examples/web/notes_site.bibo` parçaların nasıl birleştiğini gösterir:

- `examples/web/notes_templates/`: kalıtım, include, döngü, koşul, filtre ve
  otomatik kaçış içeren `base.html`, `index.html`, `note.html`, `form.html`,
  `404.html`
- `examples/web/notes_static/`: `web.static` ile sunulan `style.css` ve
  `app.js`
- SQLite `notes` tablosu; ilk çalıştırmada iki karşılama notu eklenir
- listeleme, arama, oluşturma, görüntüleme, düzenleme, silme rotaları
- "Not kaydedildi", "Not güncellendi", "Not silindi" flash mesajları
- `GET /api/notes` ve `POST /api/notes` JSON API'si
- `after` kancasından güvenlik başlıkları ve özel 404 şablonu

Proje kökünde dosya bırakmamak için kendi veritabanı ve oturum yollarını da
verebilirsin:

```powershell
bibo serve examples/web/notes_site.bibo 8080 notes.db notes_sessions
```

## Proje sitesi

Proje sitesi https://axdeshwid.github.io/bibo/ adresinde yayında ve onu
Bibo'nun kendisi üretiyor: `website/site.bibo` repoyu okuyup
`website/templates/` içindeki şablonları `web.render_file` ile dolduruyor,
benchmark JSON dosyalarını `web.json_parse` ile ayrıştırıyor ve statik siteyi
`_site/` klasörüne yazıyor. `.github/workflows/pages.yml` bu programı
çalıştırıp sonucu GitHub Pages'e gönderiyor. v0.8.0'daki ilk web modülü ve
v0.9.0'daki Bibo Notes sitesi dahil her web sürümü canlı tarayıcı önizlemesi
ve kaynak koduyla sitede duruyor; sürüm zaman çizelgesi, hız ve kolaylık
karşılaştırmaları da sitede var. Sitenin neleri gösterdiği ve yeni web
sürümlerinin nasıl ekleneceği [`docs/website.md`](../website.md) dosyasında
anlatılıyor.

## Sınırlar

- Sunucu tek iş parçacıklıdır; öğrenme, yerel araçlar ve prototipler içindir.
  Üretim sunucusu değildir: HTTPS, WSGI/ASGI, ters vekil ve süreç yöneticisi
  yoktur.
- Kullanıcı hesapları, şifre hash'leme, CSRF yardımcısı, hız sınırlama ve
  yönetim paneli yoktur. Oturumlar bir yapı taşıdır; güvenlik uygulama
  yazarının işidir.
- Şablonlar bilerek küçüktür: özel filtre, makro, bloklarda `super`, async
  ve rastgele Python çağrısı yoktur.
- Yüklenen dosyalar belleğe okunur; boyut sınırı ve virüs taraması yoktur.
- Tek veritabanı modülü SQLite'tır. ORM veya migration sistemi yoktur.
- Herkese açık üretim sitesi için olgun bir çerçeve ve sunucu kullan.

## Nasıl yapıldı?

- `bibo/lib/web.bibo`: uygulamalar, rotalar, statik kayıt, ara katmanlar,
  oturum bağlantısı, flash, yanıtlar, dispatch ve hata yönetimi
- `bibo/lib/sqlite.bibo`: Bibo'ya bakan veritabanı API'si
- `bibo/webtemplate.py`: güvenli şablon ayrıştırıcı ve işleyici
- `bibo/websupport.py`: HTTP ayrıştırma, multipart yükleme, JSON, çerezler,
  imzalı oturumlar, statik dosyalar, yerel sunucu ve HTTP istemcisi
- `bibo/sqlitemodule.py`: SQLite yardımcıları
- Tüm parçalar iki motorda (hızlı Python arka ucu ve referans VM) çalışır;
  `tests/test_v08.py` ve `tests/test_v09.py` bunları dener.
- `website/site.bibo` ve `website/templates/` klasöründeki şablonlar statik
  GitHub Pages sitesini üretir; Bibo ile yazılmıştır ve `web.render_file`,
  `web.json_parse` ile `files` modülünü kullanır.

Python ile hız ve kolaylık karşılaştırması için
[`docs/tr/karsilastirma.md`](karsilastirma.md) ve
[`COMPARISONS.md`](../../COMPARISONS.md) sayfalarına bak.
