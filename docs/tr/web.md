# Bibo ile web uygulamaları

Bibo v1.0.0 standart kütüphanede eksiksiz ve öğrenmesi kolay bir web araç
seti sunar. Yalnızca Bibo ve Python standart kütüphanesiyle çalışır; ek paket
kurmak gerekmez:

- rota map'leri, URL parametreleri, joker rotalar, rota grupları ve statik
  dosyalar
- boş döngüler için `for-else` dalı dahil döngü, koşul, filtre, include ve
  şablon kalıtımı olan güvenli HTML şablonları
- HTML, metin, JSON ve yönlendirme yanıtları
- çerezler, imzalı sunucu taraflı oturumlar ve flash mesajları
- `413` yanıtlı istek gövdesi sınırları ve oturumlu formlar için CSRF yardımcıları
- şifre hash'leme ve denetleme yardımcıları (PBKDF2-HMAC-SHA256, rastgele tuz)
- `before` / `after` ara katmanları ve özel hata sayfaları
- dosya yükleme (`multipart/form-data`)
- gerçek veritabanlı uygulamalar için küçük bir SQLite modülü
- yerel HTTP sunucusu ve HTTP istemcisi
- `web.json_parse`, `web.escape` ve `web.today` yardımcıları
- port açmadan istek denemek için `web.handle`

Amiral gemisi örnek
[`examples/web/notes_site.bibo`](../../examples/web/notes_site.bibo):
şablonlar, statik CSS/JS, SQLite, oturumlar, CSRF korumalı formlar, 1 MB
gövde sınırı, flash mesajları, arama, JSON API ve özel 404 ile 403 sayfaları
olan eksiksiz bir not defteri. Proje kökünden çalıştır:

```powershell
bibo serve examples/web/notes_site.bibo 8080
```

Sonra `http://127.0.0.1:8080/` adresini aç.

## 2.12.0 ile rota denetimi

`bibo run examples/libraries/routes.bibo` komutunu çalıştır. `web.resolve(app, "GET", "/items/42")` ara katman ve işleyiciyi çalıştırmadan eşleşen parametreleri verir. `web.handle` isteği işler. Yol bulunamazsa 404, yöntem uyuşmazsa `Allow` başlığıyla 405 döner. HEAD için gerekirse GET kullanılır. Boş 204 yanıtı için `web.no_content()` döndür. `web.query_string({"q": "tea & coffee"})` sonucu `q=tea+%26+coffee` olur. Liste verirsen aynı anahtar tekrarlanır.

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
Yüklemeler istek gövdesinin parçasıdır; bu yüzden `web.max_body_size`
(aşağıda) onları da sınırlar ve daha büyük istek ayrıştırılmadan `413` alır.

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

`web.cookie(response, name, value, max_age, path, http_only, same_site, secure)`
bir `Set-Cookie` başlığı ekler. `web.delete_cookie(response, name, path, secure)`
çerezi sona erdirir. Site HTTPS ile sunuluyorsa `secure = true` kullan;
`SameSite="None"` yalnızca `secure = true` ile kabul edilir. Yanıt başlığı ad
ve değerlerinde satır sonu olamaz; uygulama kendisi eklemediyse sunucu
`X-Content-Type-Options: nosniff` ve `Referrer-Policy: same-origin` başlıklarını
ekler. Çerez değerleri otomatik URL kodlanır, `req["cookies"]` içinde geri
çözülür.

### JSON, kaçış ve tarih

- `web.json_parse(source)` JSON metnini Bibo map'leri, listeleri, metinleri,
  sayıları, boolean'ları ve null değerlerine çevirir. Bozuk JSON satır ve
  sütun bilgisiyle hata verir. Genel JSON okuma ve yazma için `json` modülü
  (`json.parse`, `json.stringify`) var; `web.json_parse` çalışmaya devam
  ediyor ve proje sitesi artık `tools/benchmarks/results/*.json` dosyalarını
  `json.parse` ile okuyor.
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
- `{% for item in items %}...{% else %}...{% endfor %}`: `else` dalı yalnızca
  döngünün gösterecek bir şeyi yoksa (boş liste, metin, küme ya da map)
  işlenir. `{% empty %}` diye bir etiket yoktur; `else`, `endfor` öncesinde
  gelmelidir.
- `{% include "partial.html" %}` ve `{% block name %}...{% endblock %}` ile
  `{% extends "base.html" %}` kalıtımı. Çocuk blok ebeveyn bloğunu ezer.
  Include ve ebeveynler şablon klasörünün dışına çıkamaz.
- `{# yorum #}` yorumları.

İfadeler küçük güvenli bir değerlendiriciyle çalışır: değer okuma, literal
(küme literalı `{1, 2}` dahil), karşılaştırma, mantık, temel matematik, bit
düzeyi işlemler ve küme işlemleri (`|`, `&`, `-`, `^`) var; fonksiyon çağrısı
veya rastgele Python yok. Küme değerleri sırayla gezilebilir ve
`{{ items }}` ile yazdırılabilir.

Boş listeyi döngüyü `{% if %}` içine almadan da karşılayabilirsin:

```html
{% for item in items %}
    <li>{{ item }}</li>
{% else %}
    <li>Kayıt yok.</li>
{% endfor %}
```

`web.page(title, body)` şablon dosyası olmadan küçük sayfalar için basit bir
tam sayfa sarıcıdır.

## Oturumlar ve flash mesajları

```bibo
web.sessions(app, folder = "sessions", secret = null, cookie_name = "bibo_session", secure = false, max_age = 604800)
```

Varsayılan sır yoktur. `secret` zorunludur ve en az 32 karakter olmalıdır;
`web.random_secret()` rastgele ve URL için güvenli bir sır üretir. `max_age`
oturum ömrüdür (60 ile 31536000 saniye arası, varsayılan yedi gün) ve hem
çerezde hem oturum dosyasında saklanır. Site HTTPS ile sunuluyorsa
`secure = true` kullan. Oturumlar `folder` içinde JSON dosyaları olarak
saklanır. Tarayıcıya imzalı bir oturum kimliği çerezi (`HttpOnly`,
`SameSite=Lax`, açıksa ayrıca `Secure`) verilir; veriyi okuyamaz veya
değiştiremez. Süresi dolmuş oturum dosyaları reddedilir ve silinir; eski
dosyalar her oturum kaydında temizlenir.

`req["session"]` normal bir Bibo map'idir; `before` kancalarından önce
yüklenir, `after` kancalarından sonra kaydedilir. Boş oturum çerezi siler ve
dosyasını kaldırır. Girişten ya da yetki değişikliğinden sonra yeni oturum
kimliği almak ve eski dosyayı silmek için `web.regenerate_session(req)` çağır.

```bibo
fn login(req) {
    req["session"]["user"] = web.input(req, "name", "guest")
    web.regenerate_session(req)
    web.flash(req, "Hoş geldin!")
    return web.redirect("/profile")
}

fn profile(req) {
    messages = web.flashes(req)      # flash mesajlarını döndürür ve temizler
    return web.json({"user": req["session"]["user"], "messages": messages})
}
```

Oturum klasörünü gizli tut ve sırrı kaynak kontrolüne koyma. Notes örneği
sırrı dördüncü komut satırı argümanından okur, verilmezse rastgele üretir.
Herkese açık bir dağıtımda üretim moduyla (`tls_cert` ve `tls_key`) veya ters
vekil arkasında (`behind_proxy`) HTTPS sun ve oturum sırrını kaynak
kontrolünden uzak tut.

## Gövde sınırları

```bibo
web.max_body_size(app, 100000)   # bayt; varsayılan 2 MB (2097152)
web.max_body_size(app, 0)        # sınır yok (null da sınırı kapatır)
```

`web.max_body_size(app, bayt)` her istek gövdesinin ve yüklemenin boyutunu
sınırlar. `web.serve` içinde `Content-Length` değeri sınırı aşan bir istek,
gövde okunmadan `413 Payload too large` yanıtı alır. `web.handle` içinde de
sınırı aşan gövde aynı 413 yanıtını alır; böylece testler aynı davranışı görür.
Sınır UTF-8 baytlarını sayar ve multipart yükleme gövdelerini de kapsar; yani
yüklemeler aynı ayarla korunur. Özel sayfa diğer hatalardaki gibi çalışır:

```bibo
fn too_large(req) {
    return web.html("<h1>Bu yükleme çok büyük.</h1>", 413)
}
web.on_error(app, 413, too_large)
```

## CSRF koruması

Veri değiştiren formlar kendi sayfandan geldiklerini kanıtlamalıdır.
Oturumlar açıkken `web.csrf_token(req)` rastgele bir tokenı
`req["session"]["_csrf"]` içinde tutar ve döndürür:

- `web.csrf_field(req)`, `{{ csrf_field | raw }}` ile forma konmaya hazır
  `<input type="hidden" name="_csrf" value="...">` alanını döndürür.
- `web.check_csrf(req)`, form alanındaki `_csrf`, JSON gövdesindeki `_csrf` ya
  da `X-CSRF-Token` başlığındaki tokenı oturum tokenıyla sabit zamanda
  karşılaştırır. `true` ya da `false` döndürür.

```bibo
fn create_note(req) {
    if not web.check_csrf(req) {
        return web.html(web.render_file("403.html", {}), 403)
    }
    ...
}
```

Üç yardımcı da `web.sessions(app)` ister; yoksa anlaşılır bir hata verir.
Oturumda token yoksa ya da gönderilen token yanlışsa `check_csrf` `false`
döndürür; örnek bunu 403 sayfasına çevirir. Aynı token, JSON istemcileri
`{"_csrf": "...", ...}` gönderdiğinde ya da `X-CSRF-Token` başlığı
kullandığında da çalışır.

## Şifreler

```bibo
stored = web.password_hash(password)              # varsayılan 200000 tur
if web.verify_password(password, stored) {
    print("tekrar hoş geldin")
}
```

`web.password_hash(password, iterations = 200000)` bir şifreyi PBKDF2-HMAC-SHA256
ve rastgele 16 baytlık tuzla hash'ler. Sonuç `pbkdf2_sha256$` ile başlayan,
tur sayısını ve tuzu içeren bir metindir; `web.verify_password(password, stored)`
bunu daha sonra sabit zamanlı karşılaştırmayla denetler. Bozuk saklanmış
değerler hata vermek yerine `false` döndürür. En az 1000 tur kullan (testler
hızlı kalsın diye `1000` verebilir). Bu yardımcılar tek bir şifreyi saklar ve
denetler; kullanıcı hesapları, giriş sayfaları ve hız sınırlama uygulamanda
kalır.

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
hatalar yakalanır ve sunucuyu durdurmadan 500 yanıtına dönüşür. Özel 500
handler'ı yoksa istemci yalnızca `500 - Internal server error` görür; yerel
sunucu gerçek mesajı kendi çıktı günlüğüne yazar. `web.serve(app, port, host,
threaded)` varsayılan olarak `127.0.0.1` adresine bağlanır; yerel test için
`host = "0.0.0.0"` ve `threaded = true` kullanılabilir, ancak handler çağrıları
yine sırayla çalışır ve sunucu düz HTTP'dir. Beşinci argüman olarak bir
seçenek map'i verilince aşağıdaki üretim sunucusu devreye girer.

## Üretim modu

`web.serve(app, port = 8000, host = "127.0.0.1", threaded = false, options = {})`
`options` boşken küçük öğrenme sunucusunu korur. Herhangi bir seçenek
`bibo/webserver.py` içindeki üretim sunucusunu seçer:

| Seçenek | Varsayılan | Anlamı |
|---|---|---|
| `parallel` | `false` | `true` handler çağrılarını thread'lerde eşzamanlı çalıştırır (thread'li sunucuyu açar). |
| `workers` | `1` | 1 ile 64 arası worker süreci sayısı. 1'den büyük değerler denetleyici master kipini başlatır. |
| `keep_alive` | `true` | `Content-Length` ile HTTP/1.1 kalıcı bağlantıları sunar. |
| `tls_cert`, `tls_key` | yok | PEM sertifika ve anahtar yolları; ikisi birlikte HTTPS açar. |
| `request_timeout` | `15` | Yavaş istemcinin bağlantısı kesilmeden önce saniye. |
| `behind_proxy` | `false` | Ters vekilden gelen ilk `X-Forwarded-For` değerine ve `X-Forwarded-Proto` (`http` veya `https`) başlığına güvenir. |
| `access_log` | `true` | Sunucu çıktısına `ACCESS METHOD path status bytes ms client` satırları yazar. |
| `graceful_timeout` | `15` | SIGINT, SIGTERM veya SIGBREAK sonrası etkin isteklerin bitmesi için beklenecek saniye. |

```bibo
import web

app = web.app({"GET /": home, "GET /health": health})
web.serve(app, 8443, "0.0.0.0", false, {
    "parallel": true,
    "tls_cert": "cert.pem",
    "tls_key": "key.pem",
    "behind_proxy": false,
    "request_timeout": 20,
    "graceful_timeout": 15
})
```

- `parallel: true` ile handler'lar tek süreçteki thread'lerde aynı anda
  çalışabilir. Paylaşılan durumu SQLite veya imzalı oturum dosyalarında tutun
  ya da kendiniz koruyun; henüz paylaşımsız worker havuzu yok.
- `behind_proxy` yalnızca Bibo'nun önünde güvenilen bir ters vekil varken
  açılmalıdır; yoksa istemciler `X-Forwarded-For` ve `X-Forwarded-Proto`
  başlıklarını taklit edebilir.
- Düzgün kapanma yeni bağlantı kabul etmeyi durdurur, etkin isteklerin
  `graceful_timeout` içinde bitmesini bekler ve boşaltma sırasında biten
  yanıtlara `Connection: close` ekler.
- **Worker'lar:** `workers: 2` veya üstü bir denetleyici master süreci başlatır.
  Master tek dinleme soketi bağlar, geçerli Bibo betiğini her worker sürecinde
  yeniden çalıştırır (soketi Windows'ta `socket.share`, POSIX'te miras alınan
  tanımlayıcıyla paylaşır), beklenmedik şekilde çıkan worker'ı yeniden başlatır
  ve SIGINT, SIGTERM veya SIGBREAK'i düzgün boşaltma için tüm worker'lara
  iletir. Worker'lar SQLite dosyalarını ve imzalı oturum klasörlerini
  paylaşabilir; bellek içi global'ler her worker'a özeldir. Thread'li
  eşzamanlılık da isteniyorsa her worker içinde `parallel: true` kullanın.
- **Ölçüm:** `python tools/bench_web.py --workers 4 --requests 1000
  --concurrency 20` geçici bir uygulama başlatır, keep-alive istekleri gönderir
  ve verim, gecikme yüzdelikleri ile hataları raporlar; `--quick --json` kısa
  ve makine okunur bir çalıştırmadır.

### WSGI adaptörü

`web.wsgi(app)` uygulama için bir Python WSGI callable tanıtıcısı döndürür. Onu
`py` modülüyle bir WSGI sunucusuna geçirin:

```bibo
import web
import py

app = web.app({"GET /hello": hello})
application = web.wsgi(app)
wsgiref = py.load("wsgiref.simple_server")
server = py.call(wsgiref, "make_server", ["127.0.0.1", 8080, application])
py.call(server, "serve_forever", [])
```

Callable, WSGI environ'ından Bibo isteği kurar, dispatch eder ve yanıtı
`Content-Length` ve dahili sunucuyla aynı güvenlik başlıklarıyla döndürür.
Çağrılar tek süreç içinde kilitle sıraya sokulur; paralellik için birkaç
worker süreci veya harici WSGI sunucusu kullanın. Waitress kuruluysa
`py.call(py.load("waitress"), "serve", [application], {...})` ile
kullanılabilir. Gunicorn ve uWSGI uygulamaları import dizesiyle yüklediği için
Bibo uygulamasını oluşturan küçük bir Python başlatıcı modülü gerekir; ayrı
Python başlatıcı istenmiyorsa dahili `workers` seçeneğini kullanın.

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

`web.fetch(url, method = "GET", body = "", headers = {}, max_bytes = 1048576)`;
`"status"`, `"headers"`, `"body"` ve `"json"` anahtarlı map döndürür. Yalnızca
`http://` ve `https://` adresleri kabul edilir; başka şemalara yönlendirmeler
reddedilir ve `max_bytes` (varsayılan 1 MB) sınırından büyük yanıtlar Bibo
hatası verir. `web.get` ve `web.post` da aynı `max_bytes` seçeneğini alır.
Bağlantı hataları okunaklı Bibo hatasına döner. Çerez yönetimi ve akış desteği
yoktur. İstemci, makinenin ulaşabildiği her adrese erişebilir; bu yüzden
başkalarına açık bir sunucuda kullanıcıdan gelen adresleri doğrudan ona
vermeyin (SSRF); kullanıcı URL'leri için izin listesi kullanın.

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
| `sqlite.open(path, timeout = 5.0)` | Veritabanı dosyasını açar/oluşturur; `":memory:"` geçicidir; `timeout` kilit bekleme süresidir (0-120 saniye) |
| `sqlite.execute(db, sql, params = [])` | INSERT, UPDATE, DELETE, CREATE TABLE, ...; açık işlem dışında kendisi commit eder |
| `sqlite.query(db, sql, params = [], limit = 0)` | SELECT çalıştırır, satır map'leri listesi döndürür; `limit > 0` en fazla o kadar satır verir |
| `sqlite.begin(db)` | `BEGIN IMMEDIATE` ile açık işlem başlatır |
| `sqlite.commit(db)` | `begin` sonrası değişiklikleri kaydeder |
| `sqlite.rollback(db)` | `begin` sonrası değişiklikleri geri alır |
| `sqlite.transaction(db, callback)` | `callback()` çalıştırır, dönünce commit eder, hata olursa geri alıp aynı hatayı yeniden verir |
| `sqlite.busy_timeout(db, milliseconds)` | Başka bağlantının kilidi bırakmasını 0-600000 ms bekler |
| `sqlite.last_id(db)` | Son INSERT'in satır kimliği |
| `sqlite.close(db)` | Bağlantıyı kapatır |

SQL hataları SQLite mesajıyla Bibo hatasına döner; `try` / `catch` çalışır.
`BLOB` değerleri UTF-8'e çevrilmek yerine ham bayt değeri olarak döner (Bibo
türü `"unknown"`), böylece ikili veri bozulmaz. Her veritabanı tutamacının bir
kilidi vardır; aynı tutamacı süreç içinde iş parçacıkları arasında paylaşmak
güvenlidir. Aynı dosyaya birden çok süreç yazıyorsa `timeout` ya da
`busy_timeout` kullan.

```bibo
fn rename_note() {
    sqlite.execute(db, "UPDATE notes SET title = ? WHERE id = ?", ["New", 1])
    return "ok"
}
sqlite.transaction(db, rename_note)
```

## Notes örneği

`examples/web/notes_site.bibo` parçaların nasıl birleştiğini gösterir:

- `examples/web/notes_templates/`: kalıtım, include, döngü, `for-else`,
  koşul, filtre ve otomatik kaçış içeren `base.html`, `index.html`,
  `note.html`, `form.html`, `404.html`, `403.html`
- `examples/web/notes_static/`: `web.static` ile sunulan `style.css` ve
  `app.js`
- SQLite `notes` tablosu; ilk çalıştırmada iki karşılama notu eklenir
- listeleme, arama, oluşturma, görüntüleme, düzenleme, silme rotaları
- "Not kaydedildi", "Not güncellendi", "Not silindi" flash mesajları
- `GET /api/notes` ve `POST /api/notes` JSON API'si
- gizli `_csrf` alanıyla CSRF korumalı form POST'ları ve eksik ya da yanlış
  token için 403 sayfası
- `web.max_body_size(app, 1048576)` ile 1 MB istek gövdesi sınırı
- `after` kancasından güvenlik başlıkları ve özel 404 ile 403 şablonları

Proje kökünde dosya bırakmamak için kendi veritabanı ve oturum yollarını da
verebilirsin:

```powershell
bibo serve examples/web/notes_site.bibo 8080 notes.db notes_sessions
```

Oturumları yeniden başlatmalar arasında korumak için dördüncü argümana en az
32 karakterlik bir sır ekle. Verilmezse örnek başlangıçta rastgele bir sır
üretir ve oturumlar sunucu yeniden başlayınca sıfırlanır.

## Proje sitesi

Proje sitesi https://axdeshwid.github.io/bibo/ adresinde yayında ve onu
Bibo'nun kendisi üretiyor: `docs/website/site.bibo` repoyu okuyup
`docs/website/templates/` içindeki şablonları `web.render_file` ile dolduruyor,
benchmark JSON dosyalarını `json.parse` ile ayrıştırıyor ve statik siteyi
`_site/` klasörüne yazıyor. `.github/workflows/pages.yml` bu programı
çalıştırıp sonucu GitHub Pages'e gönderiyor. v0.8.0'daki ilk web modülü,
v0.9.0'daki Bibo Notes sitesi, v0.10.0 `bibo-website` girişi ve v0.12.0
`web-hardening` girişi dahil her web sürümü canlı tarayıcı önizlemesi
ve kaynak koduyla sitede duruyor; sürüm zaman çizelgesi, hız ve kolaylık
karşılaştırmaları da sitede var. Sitenin neleri gösterdiği ve yeni web
sürümlerinin nasıl ekleneceği [`docs/website.md`](../website.md) dosyasında
anlatılıyor.

## Sınırlar

- Varsayılan sunucu öğrenme, yerel araçlar ve prototipler içindir. Tek iş
  parçacıklıdır; isteğe bağlı `threaded = true` kipi bile handler çağrılarını
  sıraya sokar. Üretim modu tek süreçte HTTPS, paralel istek thread'leri,
  HTTP/1.1 keep-alive, istek zaman aşımları, proxy başlıkları, erişim günlükleri,
  düzgün kapanma ve WSGI callable tanıtıcısı ekler. Worker süreçleri master
  tarafından denetlenir (çökünce yeniden başlatma ve sinyali düzgün iletme);
  `workers` dışında yapılandırılabilir bir süreç yöneticisi yoktur.
- Kullanıcı hesabı sistemi, giriş sayfaları, hız sınırlama ve yönetim paneli
  yoktur. `web.password_hash` / `web.verify_password` ve CSRF yardımcıları
  kendi uygulaman için yapı taşlarıdır; eksiksiz bir kimlik doğrulama
  çerçevesi değildir.
- Şablonlar bilerek küçüktür: özel filtre, makro, bloklarda `super`, async
  ve rastgele Python çağrısı yoktur.
- Yüklenen dosyalar belleğe okunur. `web.max_body_size` istek gövdelerini
  ve yüklemeleri sınırlar (varsayılan 2 MB; sınırı kapatmak için `0` ya da
  `null` ver), ancak virüs taraması yoktur.
- Tek veritabanı modülü SQLite'tır. ORM veya migration sistemi yoktur.
- Bibo kodu onu çalıştıran kullanıcının izinleriyle çalışır. `files.*`
  kullanıcının erişebildiği her dosyayı okuyabilir, yazabilir ve silebilir;
  güvenilmeyen Bibo programlarını işletim sistemi düzeyinde sandbox olmadan
  çalıştırma.
- Çok yüksek trafikli herkese açık siteler için üretim modunun önüne TLS
  sonlandıran bir ters vekil koyun (`behind_proxy: true` ile) ya da
  `web.wsgi` tanıtıcısıyla harici WSGI sunucusu kullanın.

## Nasıl yapıldı?

- `bibo/lib/web.bibo`: uygulamalar, rotalar, statik kayıt, ara katmanlar,
  oturum bağlantısı, çerezler, flash, yanıtlar, dispatch ve hata yönetimi
- `bibo/lib/sqlite.bibo`: Bibo'ya bakan veritabanı API'si
- `bibo/webtemplate.py`: güvenli şablon ayrıştırıcı ve işleyici
- `bibo/websupport.py`: HTTP ayrıştırma, multipart yükleme, JSON, çerezler,
  imzalı oturumlar, CSRF ve şifre yardımcıları, statik dosyalar, yerel
  sunucu ve HTTP istemcisi
- `bibo/sqlitemodule.py`: SQLite yardımcıları
- Tüm parçalar iki motorda (varsayılan Bibo motoru ve referans VM) çalışır;
  `tests/test_v08.py`, `tests/test_v09.py`, `tests/test_v12.py` ve
  `tests/test_hardening.py` bunları dener.
- `docs/website/site.bibo` ve `docs/website/templates/` klasöründeki şablonlar statik
  GitHub Pages sitesini üretir; Bibo ile yazılmıştır ve `web.render_file`,
  `web.json_parse` ile `files` modülünü kullanır.

Python ile hız ve kolaylık karşılaştırması için
[`docs/tr/karsilastirma.md`](karsilastirma.md) ve
[`docs/comparisons.md`](../../docs/comparisons.md) sayfalarına bak.

## Bibo sitesi ve oyun alanı

Ana sayfa ve blog her iki dilde de ortak menü ve alt bilgi şablonlarını
kullanır. Dar ekranda menüyü düğmeyle açabilir, Escape ile kapatabilirsin.
JavaScript kapalıysa bağlantılar açık kalır. Tema tercihini tarayıcı saklar.
Ana sayfadaki sayılar yayımlanan v2.11.0 sürümüne aittir. Site üretimi
örneğindeki satır sayısı ise derleme sırasında yerel kaynaklardan hesaplanır.

İlk programı `tr/playground.html#hello` adresinde açıp düzenleyebilirsin.
Kodu Ctrl+Enter veya Command+Enter ile çalıştır. Dar ekranda çıktı kodun
altına geçer. **Örneği sıfırla** başlangıç kodunu geri getirir. Python
yüklenemezse kodunu kaybetmeden yeniden deneyebilirsin.
