# Sürüm duyurusu: v0.12.0 (Türkçe)

GitHub Discussions -> Announcements kategorisine yapıştırabilirsin. İngilizcesi: [docs/github/announcement.md](../github/announcement.md)

**Başlık:** Bibo v0.12.0: gövde sınırları, CSRF koruması, for-else, şifre yardımcıları ve files.is_file

---

Merhaba, ben Axdesh. Programlama dillerinin nasıl çalıştığını öğrenmek için
Python ile sıfırdan bir dil yazıyorum. Son sürüm v0.12.0, web sıkılaştırma
sürümü.

v0.12.0 küçük Bibo web araç setini, küçük uygulamaların genelde açık bıraktığı
konularda sıkılaştırıyor; hepsi hızlı arka uçta ve referans VM'de aynı
davranışı veriyor:

- **İstek gövdesi sınırları:** `web.max_body_size(app, bayt)` istek
  gövdelerini ve yüklemeleri sınırlar (varsayılan 2 MB; `0` ya da `null`
  sınırı kapatır). Sunucu önce `Content-Length` başlığına bakar ve gövdeyi
  okumadan `413 Payload too large` yanıtı verir; `web.handle` testlerde aynı
  kuralı uygular.
- **CSRF yardımcıları:** `web.csrf_token(req)`, `web.csrf_field(req)` ve
  `web.check_csrf(req)` oturumlu formları korur. Token form alanından, JSON
  gövdesindeki `_csrf` alanından ya da `X-CSRF-Token` başlığından gelebilir
  ve karşılaştırma sabit zamanlıdır. Bibo Notes bunları kullanıyor ve artık
  bir 403 hata sayfası var.
- **Şifre yardımcıları:** `web.password_hash(password, iterations = 200000)`
  ve `web.verify_password(password, stored)` rastgele tuzla
  PBKDF2-HMAC-SHA256 kullanır. Kendi giriş tablon için yapı taşlarıdır;
  eksiksiz bir hesap sistemi değildir.
- **Şablon `for-else`:** `{% for item in items %}...{% else %}...{% endfor %}`
  `else` dalını yalnızca döngü boşsa işler.
- **Dosya yardımcıları:** `files.is_file(path)` ve `files.is_dir(path)`.
- **VS Code eklentisi 0.5.0:** yeni yardımcı adlarını v0.11.0 sözdizimiyle
  birlikte renklendirir.

Küçük bir tat:

```bibo
import web

fn kaydet(req) {
    if not web.check_csrf(req) {
        return web.text("Formun süresi dolmuş.", 403)
    }
    return web.text("kaydedildi: " + web.input(req, "baslik", ""))
}

app = web.app({"POST /kaydet": kaydet})
web.sessions(app, "sessions", "bu-sirri-degistir")
web.max_body_size(app, 100000)
```

Şablonda:

```html
{% for not in notlar %}
  <h2>{{ not.baslik }}</h2>
{% else %}
  <p>Henüz not yok.</p>
{% endfor %}
```

v0.11.0 dil paketi (kümeler, bit düzeyi işlemler, dilim adımları, `finally`,
`json` ve `time`) ve Bibo'nun kendisiyle üretilen site aynen burada. Site
vitrinine kendi önizlemesi ve gerçek notes, web ve files kaynaklarıyla yeni
v0.12.0 girişi `web-hardening` eklendi.

### Nasıl alınır?

- Windows kurulum dosyası: `BiboSetup.exe` (Python 3.10 veya üzeri gerekir) ve
  `bibo-0.5.0.vsix` VS Code eklentisi sürüm sayfasında.
- Kaynaktan: `bibo test` bütün 643 testi çalıştırır; `bibo test v12 -v` yeni
  sıkılaştırma grubunu iki motorda çalıştırır.
- Not defterini dene: `bibo serve examples/web/notes_site.bibo 8080`.

Takip ettiğin için teşekkürler. Geri bildirim, hata bildirimi ve küçük
örnekler memnuniyetle karşılanır.
