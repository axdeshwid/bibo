# Bibo ile web uygulamaları

Bibo v0.8.0 standart kütüphaneye bir `web` modülü ekler. Yalnızca Bibo ve
Python standart kütüphanesiyle küçük, öğrenmesi kolay yerel siteler ve JSON
API'leri yapmak için kullanılır. Ek paket kurmak gerekmez.

Bibo'nun web tarzında sınıf ve dekoratör yoktur. Rota tablosu sıradan bir
Bibo map'idir, handler'lar sıradan Bibo fonksiyonlarıdır ve şablonlar
değerleri varsayılan olarak HTML kaçışından geçirir:

```bibo
import web

fn home(req) {
    name = web.input(req, "name", "world")
    page = web.render("<h1>Merhaba, {{ name }}!</h1>", {"name": name})
    return web.html(web.page("Ana Sayfa", page))
}

fn hello(req) {
    return web.json({"mesaj": "Merhaba, " + web.input(req, "name", "world") + "!"})
}

app = web.app({
    "GET /": home,
    "GET /api/hello": hello
})

web.serve(app, 8000)
```

Tarayıcıda `http://127.0.0.1:8000/` adresini aç. Sunucuyu durdurmak için
terminalde Ctrl+C bas.

`examples/web/` klasöründe iki tam örnek var:

- [`hello_site.bibo`](../../examples/web/hello_site.bibo): HTML sayfası, JSON
  selamlama ve JSON yankı.
- [`guestbook.bibo`](../../examples/web/guestbook.bibo): mesajları metin
  dosyasına kaydeden ve HTML'de kaçıran küçük bir defter.

## Uygulama oluşturma

`web.app(routes)` bir uygulama oluşturur. `routes`, anahtarları
`"METHOD /yol"` gibi görünen ve değerleri handler fonksiyonları olan bir
map'tir:

```bibo
app = web.app({
    "GET /": home,
    "GET /users/{name}": user_page,
    "POST /api/echo": echo
})
```

- Rota kalıplarında `{name}` parçaları olabilir. Değerleri URL'den çözülür
  ve `req["params"]["name"]` içine konur.
- İlk eşleşen rota kazanır.
- Yol eşleşip metot eşleşmezse `405`, yol yoksa `404` döner.
- `web.route(app, "GET", "/sonra", handler)` uygulamaya sonradan rota ekler.

## Handler'a gelen istek map'i

Her handler bir istek map'i alır:

| Anahtar | Tür | Anlamı |
|---|---|---|
| `"method"` | metin | `"GET"`, `"POST"`, ... |
| `"path"` | metin | Çözülmüş URL yolu, örneğin `"/users/Ada"` |
| `"query"` | map | Query değerleri, `?name=Ada` -> `{"name": "Ada"}` |
| `"params"` | map | `{name}` rota kalıbından gelen değerler |
| `"headers"` | map | İstek başlıkları, adlar küçük harfle |
| `"body"` | metin | Ham istek gövdesi |
| `"form"` | map | `application/x-www-form-urlencoded` ise ayrıştırılmış form |
| `"json"` | değer veya null | Ayrıştırılmış JSON gövdesi; yoksa veya bozuksa null |

`web.input(req, anahtar, varsayilan)` şu sırayla arar: rota parametreleri,
query, form, JSON nesnesi. Bulamazsa `varsayilan` döner:

```bibo
name = web.input(req, "name", "guest")
```

## Yanıtlar

Handler düz metin, bir yanıt map'i döndürebilir ya da şu yardımcıları
kullanabilir:

| Yardımcı | Sonuç |
|---|---|
| `web.html(body, status = 200)` | `text/html; charset=utf-8` HTML yanıtı |
| `web.text(body, status = 200)` | Düz metin yanıtı |
| `web.json(value, status = 200)` | `application/json; charset=utf-8` JSON yanıtı |
| `web.redirect(url, status = 302)` | `Location` başlıklı yönlendirme |

Düz metin döndüren handler `200` HTML yanıtı sayılır. Yanıt map'inde
`"status"`, `"headers"` ve `"body"` anahtarları vardır; kendi başlıklarını
ekleyebilirsin:

```bibo
fn api(req) {
    response = web.json({"ok": true}, 201)
    response["headers"]["X-Bibo"] = "yes"
    return response
}
```

## Şablonlar ve kaçış

`web.render(template, values)` şablondaki `{{ anahtar }}` yerlerine
`values[anahtar]` değerini HTML kaçışından geçirerek koyar:

```bibo
body = web.render("<p>Merhaba, {{ name }}!</p>", {"name": name})
```

`name` değeri `<b>Ada</b>` ise sayfada ham HTML değil
`&lt;b&gt;Ada&lt;/b&gt;` görünür. Eksik anahtar sessizce boş kalmaz, açık bir
hata verir (`web.render has no value for 'name'.`).

`web.page(title, body)` başlık ve gövdeyi küçük, tam bir HTML belgesine sarar.
Başlık kaçırılır; gövde HTML olarak eklenir. Bu yüzden gövdedeki kullanıcı
değerleri için `web.render` kullan:

```bibo
return web.html(web.page("Ana Sayfa", body))
```

`web.render` basit bir yer tutucu motorudur, tam bir şablon dili değildir.
Döngüler için Bibo'nun `for` döngüsüyle HTML parçaları oluşturup `+` ile
birleştir.

## Sunucu açmadan test etme

`web.handle(app, method, path, body = "", headers = {})` tek bir isteği aynı
program içinde işler ve yanıt map'ini döndürür. Testler ve rotaları hızlıca
denemek için kullanışlıdır:

```bibo
import web

app = web.app({"GET /hello": home})
response = web.handle(app, "GET", "/hello?name=Ada")
print(response["status"])
print(response["body"])
```

Test paketi de bu yardımcıyı kullanır; gerçek sunucu da aynı rota kodunu
kullanır.

## Sunucuyu çalıştırma

```bibo
web.serve(app, 8000)
```

`web.serve(app)` varsayılan olarak 8000 portunu kullanır. Yalnızca yerel
makinede (`127.0.0.1`) dinler ve şunu yazar:

```text
Bibo web server: http://127.0.0.1:8000
```

Handler içindeki hatalar `dispatch` tarafından yakalanır ve hata mesajıyla
`500` yanıtı döner; böylece tek bozuk sayfa sunucuyu durdurmaz. Ctrl+C
sunucuyu kapatır.

Sunucu tek iş parçacıklıdır; öğrenme, küçük yerel araçlar ve prototipler
içindir. Üretim sunucusu değildir: HTTPS, kullanıcı sistemi, oturumlar ve
statik dosya katmanı yoktur. Herkese açık bir site için üretim çerçevesi ve
sunucusu kullan.

## İstemci istekleri

Bibo HTTP isteği de yapabilir:

```bibo
import web

response = web.get("https://example.com/")
print(response["status"])
print(len(response["body"]))

response = web.post(
    "http://127.0.0.1:8000/api/echo",
    '{"text": "hi"}',
    {"Content-Type": "application/json"}
)
print(response["json"]["you_sent"])
```

`web.fetch(url, method = "GET", body = "", headers = {})`; `"status"`,
`"headers"`, `"body"` ve `"json"` anahtarlı bir map döndürür. `web.get` ve
`web.post` kısa yollardır. Bağlantı hataları okunaklı bir Bibo hatasına döner.

## Nasıl yapıldı?

- `bibo/lib/web.bibo` Bibo tarafını içerir: uygulama, rotalar, eşleştirme,
  `input`, şablonlar, yanıtlar ve dispatch.
- `bibo/websupport.py` Python standart kütüphanesi tarafını içerir: HTTP
  ayrıştırma, JSON, HTML kaçışı, yerel sunucu ve HTTP istemcisi.
- İki motor da (hızlı Python arka ucu ve referans VM) aynı `web.bibo`
  dosyasını çalıştırır; `tests/test_v08.py` ikisini de dener.

## Python ile karşılaştırma

Hız ve kolaylık tabloları için [`docs/tr/karsilastirma.md`](karsilastirma.md)
ve İngilizce [`COMPARISONS.md`](../../COMPARISONS.md) sayfasına bak.
