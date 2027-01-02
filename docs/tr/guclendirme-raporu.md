# Bibo güçlendirme ve durum analizi

Tarih: 27 Aralık 2026
İncelenen sürüm: v1.1.0 (commit `3e7dd9e`, tag `v1.1.0`)
Kapsam: dil çekirdeği, standart kütüphane, web araç seti, testler, CI/CD, kurulum dosyası, VS Code eklentisi, website/blog, dokümantasyon ve sürüm yönetimi.

Bu rapor bir kod incelemesi ve risk analizidir; bir sızma testi değildir. Bulgular kaynak koddaki satırlara ve çalıştırılan kontrol komutlarına dayanır. Rapor için kod değiştirilmedi.

## 1. Yönetici özeti

Bibo, öğrenme ve küçük ölçekli projeler için olgun, okunabilir ve test edilmiş bir dil. Sıfır çalışma zamanı bağımlılığı, iki motorlu mimari, 648 test, kendi sitesini üreten bir website, çalışan bir Windows kurulum sihirbazı ve düzenli bir sürüm süreci var. En güçlü taraflar test genişliği, dokümantasyon ve "Bibo ile Bibo üretme" yaklaşımı.

Güçlendirilmesi gereken taraflar üç başlıkta toplanıyor:

1. **Güvenlik ve veri kaybı riskleri:** Varsayılan oturum anahtarı, `web.fetch` ile yerel dosya okuma ve sınırsız yanıt, yanıt başlıklarında doğrulama eksikliği ve kurulum kaldırıcısının kullanıcı klasörünü tamamen silmesi.
2. **Sürüm ve dağıtım sertleştirmesi:** İmzasız kurulum dosyası, exe sürüm bilgisi eksikliği, yükseltmede eski dosya/klasör artıkları, CI'da kurulum dosyası ve gerçek VS Code eklenti testi olmaması, GitHub Actions etiketlerinin SHA'ya sabitlenmemesi ve website yayınının CI'a bağlı olmaması.
3. **Bakım ve otomasyon:** İki motorun (VM ve Bibo’nun varsayılan motoru) ayrı ayrı geliştirilmesi, REPL'in yalnızca VM kullanması, blog/sürüm sayfası/kart görselinin elle eklenmesi, README'deki "18 Python dosyası" ifadesinin gerçek sayı olan 19 ile uyuşmaması, kapsam (coverage) ve lint/type-check ölçümü olmaması.

Genel puan kartı:

| Alan | Puan (5 üzerinden) | Kısa not |
|---|---:|---|
| Dil çekirdeği ve iki motor | 4 | Küçük, okunabilir, güçlü eşdeğerlik testleri; çift bakım yükü var |
| Standart kütüphane | 3.5 | Yeterli ve bağımlılıksız; SQLite işlemleri ve metin/rastgelelik sınırları var |
| Web araç seti | 3 | Yerel prototip için iyi; oturum, başlık ve HTTP istemcisi sertleştirilmeli |
| Testler | 4 | 648 test ve 1.387 assert; kurulum, eklenti ana makinesi ve kapsam boşlukları var |
| CI/CD | 3 | Ubuntu 3.10-3.14 ve Windows 3.13 var; kurulum, imzalama, güvenlik taraması ve yayın kapısı yok |
| Windows kurulum dosyası | 3 | Çalışıyor ve Bibo kimliği tamam; kaldırma güvenliği, yükseltme ve imza eksik |
| VS Code eklentisi | 3.5 | İşlevsel ve testli yardımcılar; Extension Host testi ve pazar yeri yayını yok |
| Website ve blog | 4 | Özgün tasarım, iki dil, sosyal kart; içerik yönetimi ve SEO detayları elle |
| Dokümantasyon ve topluluk | 4 | Zengin ve iki dilli; README şişkin, katkı/şartname belgeleri eksik |
| Sürüm yönetimi | 3.5 | Sürüm kontrolü 52 kontrol yapıyor; varlıklar imzasız ve sonradan değiştirilebiliyor |

## 2. Ölçülen envanter

Ölçümler depodaki dosyalar üzerinden alındı:

| Bileşen | Dosya | Satır | Not |
|---|---:|---:|---|
| Python çekirdeği (`bibo/*.py`) | 19 | 10.819 | 439.790 bayt, çalışma zamanı bağımlılığı yok |
| En büyük çekirdek dosyalar | 5 | 7.640 | `pybackend.py` 2.967, `runtime.py` 1.495, `vm.py` 1.381, `parser.py` 1.020, `compiler.py` 791 |
| Bibo standart kütüphanesi (`bibo/lib/*.bibo`) | 10 | 1.948 | `web.bibo` 732, `text.bibo` 390, `lists.bibo` 225 |
| Testler (`tests/test_*.py`) | 9 | 7.605 | 648 test metodu, 1.387 assert çağrısı |
| Örnekler (`examples/**/*.bibo`) | 26 | 757 | Web örnekleri ve dil örnekleri dahil |
| Website kaynakları | 23 şablon + 4 önizleme | 1.477 `site.bibo` | `release.css` 612, `site.css` 585, `release-theme.js` 84 satır |
| README | 2 dosya | 1.423 + 1.427 | İngilizce ve Türkçe, tarihsel sürüm notları dahil |
| Kurulum kaynağı | 1 | 1.596 | `tools/installer/BiboSetup.cs` |
| VS Code eklentisi | 1 | 327 | `extension.js`; 12 Node.js kontrolü |

Test dağılımı: `test_bibo.py` 393, `test_v06.py` 123, `test_v07.py` 30, `test_v10.py` 29, `test_v11.py` 20, `test_v08.py` 17, `test_v12.py` 14, `test_v09.py` 12, `test_website.py` 10 test metodu. Yalnızca bir koşullu atlama var: Node.js yoksa `test_website.py:515` atlanıyor.

## 3. Güçlü yönler

- **Sıfır çalışma zamanı bağımlılığı:** `pyproject.toml:1-32` yalnızca setuptools derleme bağımlılığı içeriyor; dil, standart kütüphane, web sunucusu, SQLite ve şablon motoru Python standart kütüphanesiyle çalışıyor.
- **İki motor ve eşdeğerlik testleri:** VM (`bibo/vm.py`) referans motor, varsayılan Bibo motoru (`bibo/pybackend.py`) ise CPython için kod üretiyor. `tests/test_v07.py`, `tests/test_v10.py`, `tests/test_v11.py`, `tests/test_v12.py` aynı programları iki motorda karşılaştırıyor; hata satırı/sütunu/izleri için eşdeğerlik hedefleniyor.
- **Güvenli şablon motoru:** `bibo/webtemplate.py:307-473` ifadeleri Python `ast` üzerinden sınırlı bir değerlendiriciyle çalıştırıyor; fonksiyon çağrıları (`ast.Call`, satır 471) ve rastgele öznitelik erişimi reddediliyor, çıktı varsayılan olarak HTML kaçışından geçiyor. Şablon dosyası yolu `realpath` + `commonpath` ile klasör dışına çıkmaya karşı korunuyor (`webtemplate.py:569-574`).
- **Statik dosya ve oturum yollarında temel savunma:** `_static_response` (`bibo/websupport.py:377-426`) sembolik bağlantıları çözen `realpath` ve `commonpath` kontrolü kullanıyor; oturum kimliği 32 hex karakter ve HMAC imzalı (`websupport.py:314-327`).
- **Parola ve CSRF yardımcıları:** PBKDF2-HMAC-SHA256, 16 baytlık rastgele tuz ve sabit zamanlı karşılaştırma var (`websupport.py:187-216`); CSRF tokenı sabit zamanlı karşılaştırılıyor (`web.bibo:460-486`, `websupport.py:179-184`).
- **Dürüst sınır dokümantasyonu:** README `Limitations (v1.0.0)` bölümü (`README.md:1187-1215`) ve `docs/web.md:509-520` sınıflar, tuple'lar, üretim web sunucusu, HTTPS, yükleme belleği gibi sınırları açıkça yazıyor. Bu, güven kaybı yerine doğru beklenti oluşturuyor.
- **Kapsamlı ve çalıştırılabilir test paketi:** 648 test, iki dil, örneklerin çıktıları, REPL, komut satırı, web sunucuları, SQLite ve website dahil. `tools/release_check.py` sürüm, dosya, doküman sayıları, benchmark sayıları, örnek çıktıları ve kişisel veri kontrolü olmak üzere 52 hızlı kontrol yapıyor.
- **Bibo ile üretilen website ve blog:** Site Python site üreticisi olmadan `docs/website/site.bibo` ile üretiliyor; İngilizce/Türkçe, koyu/açık tema, mobil uyum, sosyal kart ve yönlendirme sayfaları var. v1.1.0'da site ve blog yeniden tasarlandı.
- **Kurulum ve editör entegrasyonu:** Windows kurulum sihirbazı per-user çalışıyor, Bibo logosunu ve ikonunu kullanıyor, `Bibo Language 1.1.0` olarak Windows Yüklü uygulamalar'a kaydoluyor. VS Code eklentisi sözdizimi, çalıştırma, REPL, Code Runner ve dosya ikonu desteği veriyor.
- **Topluluk dosyaları:** `.github/ISSUE_TEMPLATE/` içinde Bug report, Feature request ve config var; `SECURITY.md` özel güvenlik bildirimi yolunu anlatıyor. `docs/tr/` altında kapsamlı Türkçe rehberler bulunuyor.

## 4. Güçlendirilmesi gereken alanlar

Öncelik ölçeği: **P0** güvenlik veya veri kaybı riski, **P1** önemli güvenilirlik/otomasyon boşluğu, **P2** bakım, erişilebilirlik, SEO ve deneyim iyileştirmesi.

### P0: Güvenlik ve veri kaybı

#### P0-1. Oturum güvenliği: varsayılan anahtar ve sunucu tarafı yaşam döngüsü

**Kanıt:**

- `bibo/lib/web.bibo:323`: `web.sessions(application, folder = "sessions", secret = "bibo-dev-secret", cookie_name = "bibo_session")` varsayılan oturum anahtarı herkese açık ve tahmin edilebilir.
- `examples/web/notes_site.bibo:29`: örnek uygulama `secret = "bibo-notes-demo-secret"` sabitini kullanıyor; komut satırı yalnızca port, veritabanı ve oturum klasörünü alıyor (`notes_site.bibo:7-9, 31-39`).
- `bibo/websupport.py:34`: yedi günlük süre yalnızca çerezdeki `Max-Age` değeri; `builtin_session_load` (`websupport.py:330-344`) dosya yaşını kontrol etmiyor, süresi dolmuş oturum dosyalarını silmiyor.
- `bibo/websupport.py:326-327`: oturum çerezi `HttpOnly; SameSite=Lax` içeriyor ama `Secure` bayrağı hiç yok ve bunu açmak için parametre bulunmuyor.
- Oturumlar `folder` altında düz JSON dosyası olarak tutuluyor (`websupport.py:363-370`); dosya izinleri sıkılaştırılmıyor ve oturum kimliği giriş sonrası yenilenmiyor.

**Etki:** Varsayılan ayarlarla yayına alınan bir uygulamada oturum çerezi taklit edilebilir; oturum dosyaları diskte sınırsız birikebilir; çerez HTTPS altında `Secure` olmadan gönderilebilir. Yerel öğrenme aracı için etki sınırlı olsa da `web.sessions` belgeleri gerçek sitelerden söz ediyor.

**Öneri:**

1. Varsayılan sabit anahtarı kaldır: anahtar verilmezse açık bir hata ver ya da kurulum başına rastgele anahtar üretip kullanıcıya göster. En az 32 bayt uzunluk kontrolü ekle.
2. `web.sessions` çağrısına `secure = false` parametresi ekle; HTTPS arkasında `true` kullanılmasını dokümante et.
3. Oturum dosyalarına son kullanma tarihi yaz, yüklemede kontrol et ve periyodik temizlik sağla; dosya izinlerini kısıtla (Windows ACL, POSIX 0600).
4. Giriş veya yetki yükseltmesinde oturum kimliğini yenile.
5. Örnek uygulamada anahtarı ortam değişkeni ya da argümandan al ve README'de uyarıyı görünür tut.

#### P0-2. Kaldırıcı, kurulum klasöründeki her şeyi siliyor

**Kanıt:** `tools/installer/BiboSetup.cs:423-454` kaldırma sırasında `dir` altındaki tüm dosyaları (`Directory.GetFiles(dir, "*", SearchOption.AllDirectories)`) ve boş kalan tüm alt klasörleri siliyor; ardından `Directory.Delete(dir, true)` çağrılıyor. Kurulum klasörünün yalnızca Bibo dosyalarına ait olduğuna dair bir işaret dosyası ya da manifest kontrolü yok. `ExtractPayload` (`BiboSetup.cs:217-245`) mevcut klasörü temizlemeden üzerine yazıyor.

**Etki:** Kullanıcı **Customize installation** ile masaüstündeki bir klasörü ya da içinde başka dosyalar olan bir klasörü seçerse, kaldırma işlemi o klasördeki kullanıcı dosyalarını da silebilir. Bu, kullanıcı verisi kaybı açısından en yüksek riskli bulgudur.

**Öneri:**

1. Kurulumda hedef klasörün boş ya da daha önce Bibo tarafından kurulmuş bir klasör olmasını zorunlu tut; yabancı dosya varsa uyar veya kurulumu reddet.
2. Kurulum sırasında `.bibo-install` işaret dosyası ve dosya manifesti yaz; kaldırıcı yalnızca manifestteki dosyaları ve boş kalan Bibo klasörlerini silsin.
3. Yükseltmede eski sürüme ait artık dosyaları manifest üzerinden temizle.
4. Kaldırma için kullanıcı klasörünü silme senaryolarını test eden otomatik testler ekle.

#### P0-3. `web.fetch` keyfi şema ve sınırsız yanıt boyutu

**Kanıt:** `bibo/websupport.py:601-629` URL'yi doğrudan `urllib.request.urlopen(request, timeout=15)` çağrısına veriyor. Şema kontrolü yok; `file://`, `ftp://` gibi şemalar ve yerel dosya yolları çağrılabilir. Yanıt gövdesi `response.read()` ile tamamen okunuyor (satır 622), boyut sınırı yok; yönlendirmeler otomatik izleniyor.

**Etki:** Bibo uygulaması kullanıcıdan gelen bir URL'yi `web.fetch` ile çağırırsa yerel dosya okuma (örneğin `file:///C:/...`) veya iç ağlara istek (SSRF) mümkün olabilir. Büyük bir yanıt belleği tüketebilir.

**Öneri:**

1. Yalnızca `http` ve `https` şemalarına izin ver; `file`, `ftp`, `data` ve diğerlerini açık bir hatayla reddet.
2. `web.fetch` için bir yanıt boyutu sınırı ekle (`response.read(limit + 1)` ve aşımda hata) ve isteğe bağlı yönlendirme sayısı sınırı koy.
3. Özel ağ adreslerine erişimi kapatmak için isteğe bağlı bir politika parametresi ekle; en azından dokümantasyonda SSRF uyarısı yap.
4. Testlerde `file://` reddini ve büyük yanıt sınırını doğrula.

#### P0-4. Yanıt başlıkları ve yönlendirmelerde satır sonu doğrulaması yok

**Kanıt:** `bibo/lib/web.bibo:133-142` `web.redirect(url)` URL'yi doğrudan `Location` başlığına koyuyor. `bibo/websupport.py:462-502` `_response_map` uygulama tarafından verilen tüm başlık adlarını ve değerlerini doğrulamadan listeye ekliyor; `Set-Cookie` dizeleri de yalnızca tip kontrolünden geçiyor. `bibo/websupport.py:548-554` bu başlıkları doğrudan `send_header` ile gönderiyor. `\r` veya `\n` içeren başlık değerleri reddedilmiyor. `web.cookie` (`websupport.py:284-311`) ad ve SameSite dışında değer/başlık enjeksiyonu kontrolü yapmıyor; `SameSite=None` için `Secure` zorunluluğu yok.

**Etki:** Uygulama kullanıcı girdisini başlığa ya da yönlendirme adresine koyarsa yanıt bölme (response splitting) veya açık yönlendirme (open redirect) oluşabilir. Modern Python sürümlerinde bazı doğrulamalar olsa bile kütüphanenin kendi sınırını çizmesi gerekir.

**Öneri:**

1. Başlık adlarını HTTP token kurallarına göre doğrula; değerlerde `\r` ve `\n` karakterlerini reddet.
2. `web.redirect` adresinde kontrol karakterlerini reddet; yalnızca göreli yol veya `http/https` kabul etmek için isteğe bağlı bir güvenli mod ekle.
3. `Set-Cookie` başlıklarını yalnızca `web.cookie` üretiminden geçir veya en azından satır sonu içermediğini doğrula.
4. `SameSite=None` kullanıldığında `Secure` gerekliliğini dokümante et ve mümkünse zorunlu kıl.

### P1: Güvenilirlik, güvenlik sertleştirmesi ve otomasyon

#### P1-1. Kurulum: yükseltme artıkları, geri alma yokluğu, CLI deadlock riski, imza ve sürüm meta verisi

**Kanıt:**

- `tools/installer/BiboSetup.cs:161-209`: kurulum dosyaları kopyalıyor, PATH/Start Menu/kayıt defteri/VS Code adımlarını sırayla çalıştırıyor; herhangi bir adım hata verirse önceki adımlar geri alınmıyor.
- `tools/installer/BiboSetup.cs:217-245`: mevcut klasör temizlenmiyor; yeni sürümde kaldırılan dosyalar eski klasörde kalıyor.
- `tools/installer/BiboSetup.cs:534-544`: farklı bir klasöre yükseltme yapılırsa PATH'e ikinci Bibo klasörü ekleniyor, eski klasör ve eski PATH girdisi kalıyor.
- `tools/installer/BiboSetup.cs:343-374`: `RunCli` önce `StandardOutput.ReadToEnd()`, sonra `StandardError.ReadToEnd()` çağırıyor; iki boru eşzamanlı okunmadığı için alt süreç stderr'e büyük çıktı yazarsa kilitlenme riski var. Zaman aşımı ancak bu okumalardan sonra `WaitForExit(60000)` ile uygulanıyor.
- `tools/installer/BiboSetup.cs:565-589`: Başlat menüsü kısayolu `bibo.cmd` dosyasını hedefliyor; özel ikon ataması yok, bu yüzden kısayol cmd ikonuyla görünebilir.
- `tools/build_installer.py:141-158`: csc komutunda `/win32icon` var; `/win32manifest` yok ve derleme sürümü/ürün adı meta verisi üreten AssemblyInfo adımı yok. Daha önce `BiboSetup.exe` dosya özelliklerinde `FileVersion 0.0.0.0` ve boş `ProductName`/`FileDescription` görüldü.
- İmzalama adımı yok (kodda `SignTool`/`signtool` yok); indirilen exe imzasız olduğu için SmartScreen uyarısı gösterebilir.
- Kaldırma `cmd.exe /c ping ... & del ... & rmdir ...` ile kendini silmeye çalışıyor (`BiboSetup.cs:470-479`); klasörde artık dosya kalırsa `rmdir` sessizce başarısız olur.

**Öneri:** Kurulumu işlemsel hale getir (geçici klasöre aç, başarılıysa taşı), eski sürüm manifestini temizle, PATH'teki eski Bibo klasörlerini kaldır, `RunCli` okumalarını asenkron yap, kısayola ikon ekle, AssemblyInfo (`AssemblyTitle`, `AssemblyProduct`, `AssemblyVersion`, `FileVersion`, `InformationalVersion`) üret, uygulama manifesti ekle (DPI, asInvoker) ve kod imzalama ile imzala. Exe sürüm bilgisini release_check'e kontrol ettir.

#### P1-2. Web sunucusu: üretim dışı sınırlar ve hata sızıntısı

**Kanıt:**

- `bibo/websupport.py:512,582`: standart `HTTPServer` sınıfı, tek iş parçacıklı, yalnızca `127.0.0.1` adresine bağlanıyor. Bu iyi bir yerel varsayılan; ancak istek başlığı boyutu, yavaş istemci (slowloris) zaman aşımı ve eşzamanlı istek sınırı yok.
- `bibo/websupport.py:520-531`: yalnızca `Content-Length` okunuyor; geçersiz `Content-Length` sıfır kabul ediliyor; `Transfer-Encoding: chunked` desteklenmiyor.
- `bibo/websupport.py:537-544`: işleyici hata verince gövde `"500 - " + message` olarak dönüyor; iç hata metni, dosya yolu veya uygulama ayrıntısı istemciye sızabilir.
- `bibo/lib/web.bibo:359` ve `docs/web.md:305-306`: `web.max_body_size(app, 0)` veya `null` sınırı tamamen kapatıyor; bu ayarla gövde belleğe sınırsız okunur.
- Yüklemeler `BytesParser` ile belleğe ayrıştırılıyor (`websupport.py:83-112`); varsayılan 2 MB sınırı makul ama tüm gövde ve dosyalar bellekte tutuluyor.
- Artı yön: `docs/web.md:509-520` sunucunun üretim için olmadığını, HTTPS/WGI/rate limit olmadığını açıkça yazıyor.

**Öneri:** Varsayılan 500 gövdesini genel bir mesaj yap, ayrıntıyı sunucu günlüğüne yaz. `BaseHTTPRequestHandler.timeout`, maksimum başlık satırı/boyutu ve `max_body_size=0` için açık bir "limitsiz" onayı ekle. İsteğe bağlı `host` parametresi ve `threading` seçeneği ekleyip bunları "yerel geliştirme" olarak etiketle. Chunked gövdeyi ya reddet ya da sınırla.

#### P1-3. SQLite modülü: işlem, BLOB ve eşzamanlılık sınırları

**Kanıt:** `bibo/sqlitemodule.py:42` bağlantı `check_same_thread=False` ile açılıyor (tek iş parçacıklı sunucuda gereksiz, gömülü kullanımda riskli). `builtin_execute` her çağrıdan sonra `commit()` ediyor (satır 57); `begin`, `rollback` veya toplu işlem API'si yok. `builtin_query` tüm satırları `fetchall()` ile alıyor (satır 73). BLOB/bytes değerleri `decode("utf-8", errors="replace")` ile metne çevriliyor (satır 81-82); ikili veri bozulur. `busy_timeout`, salt okunur mod veya URI seçeneği yok.

**Etki:** Çok adımlı bir işlem yarıda hata verirse kısmi yazılmış veri kalır; büyük sorgular belleği tüketir; ikili dosya/veri saklayan uygulamalar veri kaybeder; birden çok Bibo çalıştırması aynı bağlantıyı paylaşırsa eşzamanlılık sorunları görülebilir.

**Öneri:** `sqlite.transaction(db, fn)` veya `begin/commit/rollback` ekle; `busy_timeout` ayarı ve `query` için isteğe bağlı satır sınırı koy; BLOB değerlerini `bytes` olarak döndür veya açık bir parametreyle metne çevir; `check_same_thread` davranışını belgele veya kilitle.

#### P1-4. Test güvenilirliği ve kapsam boşlukları

**Kanıt:**

- 648 test ve 1.387 assert güçlü bir taban; ancak port seçimi `free_port()` ile soketi kapatıp alt süreci başlatmaya dayanıyor (`tests/test_v08.py:102-119`, `tests/test_v09.py:454-471`, `tests/test_v12.py:70-87`). Bu klasik bir TOCTOU yarışı; sabit 10-12 saniyelik başlatma beklemesi var. Bu inceleme sırasında sistem yükü altında `tests.test_v09` bir kez "server did not start" hatası verdi, tekrarında geçti; `test_website.py:139-146` site derlemesi 180 saniye zaman aşımına takıldı (CI temiz çalıştırıcıda geçti).
- `test_website.py:515` Node.js yoksa bir test atlanıyor; Ubuntu CI işinde `setup-node` adımı yok (Runner imajında Node genellikle var, ama garanti edilmiyor).
- Kurulum C# kodu, sessiz kurulum, kayıt defteri, PATH, kaldırma güvenliği, yükseltme ve `tools/build_installer.py` için otomatik test yok.
- VS Code eklentisi için yalnızca saf yardımcı fonksiyonlar test ediliyor (`tools/test_vscode_extension.js`); `activate`, komut kaydı, terminal açma, Code Runner ayarı güncelleme ve gerçek Extension Host davranışı test edilmiyor.
- HTML doğrulama, kırık dış bağlantı, erişilebilirlik (axe/Lighthouse), mobil görünüm regresyonu ve sosyal kart çıkarımı CI'da otomatik değil.
- `coverage`, `ruff`, `mypy`, `eslint` gibi kapsam/lint/type-check yapılandırması ve CI adımı yok.
- Fuzz testleri yalnızca sabit sayıda deterministik ifade/akis üretiyor (`test_v07.py`, `test_v11.py`, `test_v12.py`); sürekli fuzz hedefi/corpus yok.

**Öneri:** Alt süreçleri başlatırken portu çocuk süreçten öğren veya yeniden deneme ile başlat; başlatma hatasında stderr'i rapora ekle. CI'ya kurulum derleme + sessiz kurulum/kaldırma testi, VS Code Extension Host testi, coverage raporu, lint/type-check ve HTML/erişilebilirlik kontrolü ekle. Node'u Ubuntu işine de kur.

#### P1-5. CI/CD ve tedarik zinciri sertleştirmesi

**Kanıt:**

- `.github/workflows/ci.yml:17-18`: Ubuntu matrisi 3.10-3.14; Windows işi yalnızca Python 3.13 (`ci.yml:29-36`), macOS yok.
- `ci.yml:20-23,33-39` ve `pages.yml:22-23,28-31,41`: GitHub Actions sürüm etiketleriyle (`@v7.0.1`, `@v6.0.0` gibi) çağrılıyor, commit SHA'sına sabitlenmemiş.
- `ci.yml`: kurulum dosyası derleme (`tools/build_installer.py`) ve kurulum testi yok; yalnızca VS Code eklentisi derleniyor (`ci.yml:50-51`). `tools/release_check.py` hızlı kontrolleri `tests/test_v10.py:599-606` üzerinden çalışıyor; `--tests --installer` CI'da çalışmıyor.
- `pages.yml`: `main`e her push'ta siteyi derleyip yayınlıyor; CI işiyle `needs` bağı yok. CI kırmızı olsa bile site derlemesi başarılıysa yayın devam edebilir.
- CodeQL, Dependabot, bağımlılık incelemesi, SBOM, imzalı sürüm veya checksum dosyası yapılandırması yok.
- Sürüm varlıkları elle yükleniyor; geçmişte v1.0.0 varlıkları yerinde değiştirildi ve v1.1.0 tag'i taşındı. Bu, yayınlanmış sürümlerin değişmezliği açısından zayıf bir kayıttır.

**Öneri:** Tüm action'ları SHA'ya sabitle; Pages deploy işini test/CI başarısına bağla ya da aynı workflow'da test çalıştır; Windows matrisine 3.10 ve 3.14 ekle, macOS ekle; kurulum derleme + imza + sessiz kurulum testi ve VS Code Extension Host testi ekle; CodeQL/Dependabot aç; sürümleri `gh release`/workflow ile otomatik ve değişmez üret, checksum/SBOM/imza ekle.

#### P1-6. Çift motor bakım yükü, REPL ve gömülü kullanımda iş parçacığı güvenliği

**Kanıt:**

- `bibo/pybackend.py` 2.967 satır, `bibo/vm.py` 1.381 satır; iki ayrı motor aynı dili çalıştırıyor. Eşdeğerlik testleri iyi olsa da her yeni dil özelliği iki yerde uygulanıyor.
- CLI Bibo’nun varsayılan motorunu kullanıyor (`bibo/__main__.py:159,233-235`); REPL ise `VM` kullanıyor (`bibo/repl.py:66`). REPL'de hız, hata veya davranış farkı oluşursa kullanıcı bunu CLI'da göremez.
- `bibo/pybackend.py:2862-2876` `sys.setrecursionlimit(2500)` değerini global olarak değiştirip geri alıyor; `bibo/webtemplate.py:562` modül düzeyinde sınırsız `_TEMPLATE_CACHE` sözlüğü tutuyor; `bibo/lib/random.bibo:11` global `_state` kullanıyor; SQLite bağlantısı `check_same_thread=False`. Aynı Python sürecinde birden çok Bibo programı paralel çalıştırılırsa bu durumlar paylaşılır.
- `bibo/pybackend.py:2861-2867` üretilen Python kodunu `exec` ile çalıştırıyor ve `__builtins__` sözlüğünü boşaltıyor; dil kasıtlı olarak Python `eval`'ine erişim vermiyor. Ancak Bibo programları `files.*` ile kullanıcının erişebildiği her dosyayı okuyup yazabilir/silebilir; `files.remove` klasörleri özyinelemeli siler (`files.bibo:97-101`). Güvenilmeyen Bibo kodunu çalıştırmak için OS seviyesinde sandbox gerekir.
- `bibo/webtemplate.py:641-696` `{% include %}` döngüsü için görünür bir döngü koruması yok; kendini include eden şablon Python özyineleme hatasına yol açabilir (şablonlar geliştirici tarafından yazıldığı için düşük risk).
- Dil sınırları README'de açık: sınıf/nesne, tuple, lambda, string/list metotları, slice ataması, global/nonlocal, async/thread, paket sistemi yok (`README.md:1187-1215`). Bu bir hata değil, kapsam kararı; ancak "Python yerine geçer" beklentisi oluşturmamak için iletişimde net tutulmalı.

**Öneri:** REPL'in neden VM kullandığını belgele veya REPL'i de hızlı arka uca taşı; `run()` API'sinin iş parçacığı güvenli olmadığını açıkça yaz veya motor durumunu çağrı başına izole et. `TEMPLATE_CACHE` için üst sınır koy; include döngüsünü tespit et. Güvenilmeyen kod için "sandbox yok" uyarısını README ve `SECURITY.md` kapsamına ekle.

### P2: Bakım, SEO, erişilebilirlik ve deneyim

#### P2-1. Website, blog ve sürüm içeriği elle senkronize ediliyor

**Kanıt:**

- `blog/index.html` ve `tr/blog/index.html` içindeki tek gönderi kartı v1.0.0'a sabit kodlanmış (`templates/blog-index.html:64-71`, `tr/blog-index.html:69-71`). v1.1.0 yayınlandı ve blogda v1.1.0 yazısı yok; "Latest posts" hâlâ v1.0.0'ı gösteriyor.
- `docs/website/site.bibo:1104-1169`: sürüm yazısı, kart görseli adı ve yönlendirme hedefleri `1.0.0`/`2026/12/26` olarak sabit. Yeni sürüm için yeni şablon, yeni kart PNG'si, `build_release` içinde yeni dal ve sitemap girdisi elle eklenmeli.
- `docs/website/site.bibo:1418-1423`: sitemap sayfa listesi sabit; yeni blog yazısı eklenince elle güncellenmeli.
- `docs/website/assets/release-v1.0.0-card.png` bir binary; üretildiği HTML/SVG kaynağı veya üretici script repoda yok. Tasarım/font değişince kartın yeniden üretilmesi tekrarlanabilir değil.
- `docs/website/site.bibo:929-940`: `page_values` varsayılan `page_url` değeri tüm ana sayfalar için kök adres (`links["site_url"]`). Bu yüzden `timeline.html`, `showcase.html`, `comparisons.html`, `learn.html` sayfalarının `og:url` etiketi ana sayfayı gösteriyor; bu sayfalarda `canonical` etiketi yok. Yalnızca blog yazısı ve yönlendirme sayfalarında canonical var.
- `base.html` ve `blog-index.html` şablonlarında `<link rel="canonical">` yok; ana sayfalarda `og:image` yok.
- Blogda RSS/Atom beslemesi, JSON-LD (`BlogPosting`), `theme-color` ve okuma süresi gibi tipik geliştirici blogu öğeleri yok.
- `release.css` içinde `scroll-behavior: smooth` var; `prefers-reduced-motion` karşılığı yok. Tema menüsü fare ve Escape ile çalışıyor; ok tuşları/`aria-controls` gibi gelişmiş klavye erişilebilirliği eksik (`release-theme.js`).
- Site testleri dosya varlığını ve yerel bağlantıları kontrol ediyor (`tests/test_website.py`); kırık dış bağlantı, kırık `#anchor`, HTML doğrulama, erişilebilirlik ve mobil regresyon otomatik değil.

**Öneri:** Blog yazılarını `posts` veri listesinden üret (tarih, başlık, özet, şablon, kart görseli); sitemap ve RSS'i aynı listeden çıkar. Sosyal kartı bir script/SVG şablonuyla üret. `page_values` içine sayfa başına `page_url` ve `canonical` ekle; ana sayfalara varsayılan sosyal görsel ver. `prefers-reduced-motion` ve menü klavye erişilebilirliğini ekle. CI'ya HTML/erişilebilirlik/dış bağlantı kontrolü ekle.

#### P2-2. Dokümantasyon şişkinliği ve sayısal kayma

**Kanıt:**

- `README.md:41` "The implementation is eighteen small Python files..." ve `README.tr.md:42` "on sekiz küçük Python dosyası" diyor; gerçek sayı 19 (`bibo/*.py`, `find`/ölçüm sonucu). `tools/release_check.py` Python satır sayısını kontrol ediyor ama dosya sayısını kontrol etmiyor.
- README 1.423 satır, README.tr 1.427 satır; içinde güncel dokümantasyon, v1.0.0 sürüm notları, tarihsel sürüm listesi, benchmark tabloları ve yol haritası bir arada. Bu, bakımı zorlaştırıyor ve yukarıdaki gibi kaymalara açık hale getiriyor.
- `CONTRIBUTING.md`, `CODE_OF_CONDUCT.md`, `SUPPORT.md`, `ARCHITECTURE.md`, dilbilgisi/şartname belgesi, standart kütüphane API referansı ve Python gömme API'si (`bibo.run`) için ayrı referans yok; README'deki "Contributing" bölümü kısa.
- Türkçe rehberler (`docs/tr/getting-started.md`, `testing-guide.md`, `web.md`, `examples.md`, `karsilastirma.md`) kapsamlı; İngilizce tarafta başlangıç rehberi yok, README tek başına büyük bir referans görevi görüyor.
- `README.md` ve `README.tr.md` "648 tests" ve "12 Node.js checks" sayıları güncel; ancak sürüm notlarındaki eski sayılar (646, 643) tarihsel olarak kalıyor ve okuyucu için bağlam bazen karışık.

**Öneri:** README'yi kısa bir giriş + bağlantı merkezine indir; dil referansı, standart kütüphane, web rehberi, benchmark tarihçesi ve sürüm notlarını `docs/` altında ayrı dosyalara ayır. `CONTRIBUTING.md`, `CODE_OF_CONDUCT.md`, `ARCHITECTURE.md` ve dil şartnamesi ekle; İngilizce getting-started/testing-guide yaz. `release_check`'e README dosya sayısı ("19 core Python files") kontrolü ekle.

#### P2-3. Benchmark yöntemi ve performans regresyonu

**Kanıt:** `tools/benchmarks/run_benchmarks.py:33-49` sekiz hesaplama programı + iki başlangıç satırı; `ratio = bibo["best"] / cpython["best"]` (satır 119) yani rapor oranı **en iyi** süreler üzerinden hesaplanıyor. Ölçümler tek Windows makinesi/Python 3.11.6 ortamında alınmış; bellek kullanımı, web isteği, şablon render, dosya G/Ç, SQLite ve çoklu iş parçacığı ölçümü yok. CI'da performans regresyon eşiği veya otomatik benchmark koşusu yok; `release_check` yalnızca JSON'daki sayıların dokümanlarla uyumunu kontrol ediyor.

**Öneri:** Medyan ve güven aralığını birincil ölçüt yap; en iyi oranı yardımcı bilgi olarak raporla. Bellek (peak RSS), web throughput/gecikme, şablon ve başlangıç dağılımı ölçümleri ekle. CI'ya gürültüye dayanıklı bir "performans duman testi" (örneğin bağıl eşik) ekle ve sonuçları sürüm başına sakla.

#### P2-4. VS Code eklentisi ve dağıtım deneyimi

**Kanıt:** `tools/vscode/package.json` içinde `repository`, `bugs`, `homepage`, `icon` alanları yok; eklenti yalnızca sürüm ekine `.vsix` olarak ekleniyor, Marketplace'e yayınlanmıyor ve `publisher` doğrulanmamış. `tools/test_vscode_extension.js` yalnızca saf yardımcıları test ediyor; Extension Host testi yok. `tools/vscode/extension.js:136-160` Code Runner kuruluysa kullanıcı ayarlarındaki `code-runner.executorMapByFileExtension` değerini sessizce global ayara yazıyor; `.bibo` girdisi yoksa `"bibo"` sabitini ekliyor, bu da Bibo yalnızca proje klasöründe/`%LOCALAPPDATA%` altında kuruluysa ve PATH'te yoksa Code Runner'ın çalışmamasına yol açabilir.

**Öneri:** `package.json` meta verilerini ve eklenti ikonunu ekle; Extension Host testi (VS Code'un kendi test koşucusu ile) ekle; Code Runner girdisinde çözümlenen başlatıcı yolunu kullan veya kullanıcıya bilgi ver; Marketplace yayını ve otomatik VSIX yüklemesi için release iş akışı ekle.

#### P2-5. Sürüm yönetimi ve kullanıcı deneyimi

**Kanıt:** Release notları ve varlıklar elle yönetiliyor; `docs/github/README.md:35-41` adımları manuel. GitHub release varlıkları için ayrı SHA-256 dosyası veya imza yayınlanmıyor. Kurulum sihirbazı yalnızca İngilizce; Python 3.10+ önceden kurulu olmalı; ARM64/32-bit veya kurumsal MSI/MSIX paketi yok; otomatik güncelleme/kanal (stable/beta) yok. Kullanıcı bir sürümü kaldırıp yeni sürümü kurarken ayarlar/oturumlar gibi kullanıcı verilerinin korunmasına dair bir politika belgelenmemiş.

**Öneri:** Otomatik release workflow (test + derleme + imza + checksum + GitHub release), sürüm notu şablonu ve değişmez tag politikası; kurulum sihirbazı için Türkçe dil seçeneği; isteğe bağlı MSI/MSIX ve ARM64; "upgrade preserves user files" politikası ve testi.

## 5. Önerilen yol haritası

### 0-2 hafta: hızlı ve yüksek etkili düzeltmeler

1. P0-2: Kaldırıcıyı manifest tabanlı ve güvenli hale getir; yabancı klasörde kaldırmayı reddet.
2. P0-1: Varsayılan oturum anahtarını kaldır, `Secure` seçeneği ve sunucu tarafı oturum süresi ekle; örnek uygulamayı güncelle.
3. P0-3: `web.fetch` şema ve yanıt boyutu sınırı.
4. P0-4: Başlık ve yönlendirme satır sonu doğrulaması.
5. README'deki 18 -> 19 Python dosyası düzeltmesi ve `release_check` dosya sayısı kontrolü.
6. Testlerde port/zaman aşımı sağlamlaştırması; Ubuntu CI'ya Node kurulumu.

### 2-8 hafta: güvenilirlik ve otomasyon

1. P1-1: Kurulum AssemblyInfo/manifest, imzalama, yükseltme temizliği, `RunCli` asenkron okuma, kısayol ikonu.
2. P1-2: 500 yanıtını genelleştir, sunucu zaman aşımı/başlık sınırları ve isteğe bağlı host/threading.
3. P1-3: SQLite işlem API'si, BLOB davranışı, busy_timeout.
4. P1-4: Coverage, lint/type-check, HTML/erişilebilirlik, kurulum sessiz kurulum testi, Extension Host testi.
5. P1-5: Action SHA sabitleme, Pages CI kapısı, Windows 3.10/3.14 ve macOS matrisi, CodeQL/Dependabot, otomatik release.
6. P2-1: Blog/sürüm sayfası/sitemap/RSS/kart görselini veri odaklı üret; canonical ve og:url düzeltmeleri.

### 2-6 ay: olgunlaşma

1. Dil/standart kütüphane yol haritası: kullanıcı geri bildirimine göre sınıf/tuple gibi dil özellikleri yerine önce dokümantasyon, örnek ve araç ekosistemini güçlendirme kararı.
2. Gömme API'si (`bibo.run`) için iş parçacığı güvenliği ve izolasyon; REPL'in hızlı arka uca taşınması.
3. Bellek/web/şablon/SQLite benchmark'ları ve CI performans takibi.
4. README'yi modüler dokümantasyona bölme; `CONTRIBUTING.md`, `CODE_OF_CONDUCT.md`, `ARCHITECTURE.md`, dil şartnamesi, API referansı.
5. Kurulumda Türkçe dil, MSI/MSIX/ARM64 değerlendirmesi, otomatik güncelleme politikası.

## 6. Doğrulama kanıtları

Bu rapor hazırlanırken kullanılan ve tekrar üretilebilir kontroller:

- **Envanter:** 19 çekirdek Python dosyası, 10.819 satır; 10 standart kütüphane modülü, 1.948 satır; 9 test dosyası, 648 test metodu, 1.387 assert; 26 örnek dosya, 757 satır; `site.bibo` 1.477 satır, 23 şablon.
- **Sürüm ve site durumu:** `bibo --version` -> `Bibo 1.1.0`; tag `v1.1.0` commit `3e7dd9e`; GitHub release `v1.1.0` latest, varlıklar `BiboSetup.exe` 1.049.600 bayt ve `bibo-0.6.0.vsix` 10.698 bayt.
- **CI:** CI #37/#38 ve Website #25/#26 başarılı (Ubuntu 3.10-3.14, Windows 3.13 tam test paketi, self check, VS Code eklentisi derlemesi).
- **Release ve eklenti kontrolleri:** `python tools/release_check.py` 52 kontrol geçti; `node tools/test_vscode_extension.js` 12/12 geçti; sürüm testleri geçti.
- **Kurulum:** Sessiz kurulum kayıt defterine `Bibo Language 1.1.0 | Bibo Language | 1.1.0` yazdı; `bibo --version` `Bibo 1.1.0` döndürdü; kaldırma klasörü ve kaydı temizledi. Bu test, yukarıdaki P0-2 senaryosunu (yabancı dosya içeren klasör) kapsamıyor.
- **Website/Bluesky:** 390 px mobil kontrolde ana sayfa, blog ve sürüm yazısı sığdı; `cardyb.bsky.app` çıkarıcısı blog yazısı için başlık, açıklama ve `release-v1.0.0-card.png` görselini döndürdü. Bu, Bluesky'da gerçek gönderi paylaşılmadan yapılan kart doğrulamasıdır; gönderi sonrası arayüz kontrolü kullanıcı tarafından yapılmalıdır.
- **Issue şablonları:** Üç YAML dosyası `yaml.safe_load` ile doğrulandı; GitHub API'de `.github/ISSUE_TEMPLATE/` ve `SECURITY.md` görünüyor.

## 7. Sonuç

Bibo, "öğrenme dili" hedefi için sağlam bir mühendislik tabanına sahip: küçük çekirdek, sıfır bağımlılık, iki motorlu testler, iyi dokümantasyon ve kendi sitesini üreten bir araç zinciri. Bir sonraki olgunluk adımı yeni dil özellikleri eklemekten çok **güvenlik varsayılanlarını sıkılaştırmak, kurulumu güvenli ve imzalı hale getirmek, CI'ı kurulum/eklenti/kapsam kontrolleriyle genişletmek ve website/blog içeriğini otomatikleştirmek** olmalı. P0 maddeleri tamamlanmadan `web` modülünün gerçek bir sitede veya `BiboSetup.exe` dosyasının paylaşılan bir makinede güvenle kullanılması önerilmez.

## 8. Uygulama durumu (v2.0.0, 27 Aralık 2026)

Bu raporun ardından maddelerin büyük kısmı v2.0.0 sürümünde uygulandı. Ayrıntılı değişiklik listesi `CHANGELOG.md` ve `docs/github/release-v2.0.0.md` dosyalarında. Sürüm başlangıçta 1.2.0 olarak etiketlendi; oturum sırrı, `web.fetch`, varsayılan 500 sayfası, SQLite BLOB dönüş tipi ve kurulum klasörü kurallarındaki kırıcı değişiklikler nedeniyle SemVer gereği 2.0.0'a taşındı. Sürüm kararları artık `docs/versioning.md` ve `docs/tr/surumlendirme.md` politikasına göre veriliyor.

### Tamamlananlar

- **P0-1 Oturum güvenliği:** `web.sessions` sır zorunlu (en az 32 karakter), `secure` ve `max_age` seçenekleri, sunucu taraflı son kullanma, süresi dolmuş dosyaların reddi ve temizliği, `web.random_secret()`, `web.regenerate_session(req)`, çıkışta dosya silme ve Notes örneğinde sabit sır kaldırıldı. Yeni testler iki motorda oturum sırrı, süre, yenileme ve temizliği kapsıyor.
- **P0-2 Kaldırıcı veri kaybı:** Kurulum `.bibo-install` ve `bibo-manifest.txt` yazıyor; kaldırıcı yalnızca manifestteki dosyaları siliyor, yabancı klasörde dosyalara dokunmuyor. Kurulum yabancı boş olmayan klasörü reddediyor, yükseltme eski manifest dosyalarını temizliyor ve hata durumunda geri alıyor. Manifest öncesi 1.1.x kurulumları güvenli biçimde yerinde güncelleniyor. `tools/test_installer.py` bu senaryoları geçici klasörlerde sınıyor.
- **P0-3 `web.fetch`:** Yalnızca `http://` ve `https://`, başka şemalara yönlendirme reddi, `max_bytes` (varsayılan 1 MB) sınırı; SSRF uyarısı belgelendi.
- **P0-4 Başlık doğrulaması:** Başlık adları HTTP token kuralına göre, değerler ve çerezler CR/LF/NUL'e karşı doğrulanıyor; `web.cookie` / `delete_cookie` `secure` seçeneği ve `SameSite=None` için `secure` zorunluluğu eklendi.
- **P1-1 Kurulum:** İşlemsel kurulum ve geri alma, eski PATH girdisi temizliği, asenkron CLI okuma, kısayol ikonu, AssemblyInfo/FileVersion/ProductVersion, DPI farkındalıklı `asInvoker` manifesti ve `tools/sign_installer.py` + CI imzalama kancası eklendi.
- **P1-2 Web sunucusu:** Genel `500 - Internal server error` yanıtı ve ayrıntının günlüğe yazılması, 15 saniye soket zaman aşımı, geçersiz `Content-Length` ve `Transfer-Encoding` reddi, isteğe bağlı `host` / `threaded` (handler çağrıları sıralı), güvenlik başlıkları eklendi.
- **P1-3 SQLite:** `begin` / `commit` / `rollback` / `transaction`, `busy_timeout`, `open(..., timeout)`, `query(..., limit)`, BLOB değerlerinin ham bayt olarak dönmesi ve tutamac başına kilit eklendi.
- **P1-4 Testler:** `tests/test_hardening.py` (14 test), `tests/test_check_site.py` (4 test) ve `tests/test_runtime_benchmarks.py` (4 test) eklendi; toplam 670 test. CI'da kapsam raporu (`coverage`), `quality_check.py`, kurulum testi, VS Code aktivasyon testi (`tools/test_vscode_activation.js`), gerçek VS Code Extension Host testi (`tools/vscode-test/`) ve çalışma zamanı benchmark/performans kapısı var. HTML/erişilebilirlik ve dış bağlantı denetimi `tools/check_site.py` ile otomatik. Port seçimi mevcut testlerde hâlâ `free_port()` ile yapılıyor; bu küçük TOCTOU riski gelecekteki bir test altyapısı iyileştirmesinde ele alınmalı.
- **P1-5 CI/CD:** Tüm action'lar tam commit SHA'sına sabitlendi (doğrulama `tools/quality_check.py` içinde). CI Ubuntu 3.10-3.14, Windows 3.10/3.13/3.14, macOS ve Linux VS Code Extension Host işi çalıştırıyor; Windows'ta kurulum derleniyor, imzalanıyor (sır varsa) ve test ediliyor. Website işi yayından önce testleri, derlenmiş sitede `check_site.py _site --external` kontrolünü çalıştırıyor. CodeQL ve Dependabot eklendi.
- **P1-6 Gömme ve şablon:** Fast backend süreç genelindeki özyineleme sınırını artık her çalıştırmada değiştirmiyor; sınır içe aktarmada bir kez yükseltiliyor ve eşzamanlı `run()` testi eklendi. Şablon include döngüsü algılanıyor, önbellek 256 girişle sınırlı ve kilitli. REPL'in VM kullanması ve güvenilmeyen kod için sandbox olmaması belgelendi.
- **P2-1 Blog ve site:** `blog_posts()` veri listesi, otomatik blog dizini / yazı sayfaları / RSS (`feed.xml`, `tr/feed.xml`) / sitemap / JSON-LD, doğru canonical ve `og:url`, varsayılan sosyal kart, 404 `noindex`, klavye erişilebilir tema menüsü, `prefers-reduced-motion`, v2.0.0 İngilizce/Türkçe blog yazısı ve `tools/make_social_card.py` ile yeniden üretilebilir kartlar eklendi.
- **P2-2 Dokümantasyon:** README ve README.tr yaklaşık 1.400 satırdan 500 satırın altına indirildi; dil rehberi `docs/language.md` ve `docs/tr/dil-rehberi.md` dosyalarına taşındı. `ARCHITECTURE.md`, `CONTRIBUTING.md`, `CODE_OF_CONDUCT.md`, `docs/grammar.md`, `docs/getting-started.md`, `docs/testing-guide.md` ve `docs/github/release-v2.0.0.md` eklendi. README'deki 18 -> 19 Python dosyası hatası düzeltildi; `release_check.py` dosya sayısını, test sayısını ve Node kontrol sayısını artık denetliyor.
- **P2-4 VS Code eklentisi:** `package.json` meta verileri ve 128x128 ikon eklendi; Code Runner girdisi çözümlenmiş başlatıcı yolunu kullanıyor; 14 yardımcı testi, 4 sahte-host aktivasyon testi ve gerçek VS Code 1.96.0 Extension Host testi var. Gerçek host testi `.bibo` dosyasını açar, `bibo` dilini, `bibo.runFile` ve `bibo.openRepl` komutlarını ve açılan `Bibo: hello.bibo` / `Bibo REPL` terminallerini doğrular; CI'da Linux üzerinde `xvfb-run` ile çalışır.
- **P2-5 Sürüm yönetimi:** Sürüm meta verisi, isteğe bağlı imzalama, `release_check.py` genişletmesi, CI tabanlı doğrulama ve yayın öncesi test kapısı eklendi.
- **Ek (2.0.0 sürümüne dahil edilenler):** `tools/check_site.py` derlenmiş sitede HTML yapısı, erişilebilirlik temelleri (landmark, başlık hiyerarşisi, skip link, alt metni, erişilebilir adlar, ARIA referansları, form etiketleri, pozitif tabindex, `target=_blank` rel), canonical/og:url, yerel bağlantı/çapa/varlık, kendi sitesi adresleri, GitHub repo bağlantıları ve `--external` ile dış URL'leri denetler. Blog ve sürüm şablonlarına skip link, içerik sayfalarına `<h1>` eklendi. `tests/test_website.py` bu denetleyiciyi gerçek site çıktısında çalıştırır; CI ve Website iş akışı `--external` ile çağırır.
- **Çalışma zamanı benchmark'ları ve performans kapısı (2.0.0'a dahil):** `tools/benchmarks/run_runtime_benchmarks.py` bellek (RSS, 100.000 list ve 30.000 map), web throughput/gecikme (JSON ve HTML rotaları, 200 istek, p95), şablon (inline ve kalıtımlı dosya, 300 render) ve SQLite (tek işlemde 2.000 insert + 200 sayfalık okuma) ölçer; sonuçları JSON'a yazar. `check_regression.py` + `performance_gate.json` statik eşikler ve aynı platform taban çizgisiyle (2x faktör, 8 MAD, mutlak taban) gürültüye dayanıklı kapı uygular. CI'da ayrı `Runtime benchmarks and performance gate` işi `runtime-ci.json` ve `runtime-gate.json` dosyalarını artifact olarak saklar; Windows ve Ubuntu CI taban çizgileri `results/v2.0.0-runtime-windows.json` ve `results/v2.0.0-runtime-linux.json` olarak eklendi. `tests/test_runtime_benchmarks.py` kapı mantığını 4 testle doğrular.

### Kullanıcı girdisi veya gelecekteki çalışma gerektirenler

- **Gerçek kod imzası:** `tools/sign_installer.py` ve CI kancası hazır, ancak güvenilir bir Authenticode sertifikası olmadan `BiboSetup.exe` imzasız kalır. `BIBO_SIGN_CERT_B64` ve `BIBO_SIGN_PASSWORD` GitHub sırları olarak eklenirse Windows işi otomatik imzalar.
- **Gerçek tarayıcı erişilebilirlik denetimi:** `tools/check_site.py` statik HTML/ARIA/erişilebilirlik kurallarını ve dış bağlantıları otomatik denetliyor; ancak axe/Lighthouse, gerçek tarayıcı ekran okuyucu testi ve responsive görsel regresyon testi hâlâ yoktur. Dış bağlantı denetimi ağa bağlıdır; GitHub repo bağlantıları yerel kopyaya karşı doğrulandığı için CI'daki ağ bağımlılığı yalnızca az sayıda bağımsız adrestir.
- **Kurulum ek özellikleri:** MSI/MSIX, ARM64, Türkçe kurulum arayüzü, otomatik güncelleme kanalı ve 1.1.x'ten yükseltmede kullanıcı dosyalarının korunmasına dair resmi politika henüz yok; 1.1.x klasörleri artık yerinde güncellenir ve kullanıcı dosyalarını korur.
- **Performans ve sürekli fuzz:** Bellek (RSS), web throughput/gecikme, şablon ve SQLite benchmark'ları artık `tools/benchmarks/run_runtime_benchmarks.py` ile ölçülüyor; `check_regression.py` + `performance_gate.json` statik eşikleri ve aynı platform taban çizgisini (2x faktör, 8 MAD, mutlak gürültü tabanı) uyguluyor, CI sonuçları JSON artifact olarak saklıyor. Sürekli fuzz corpus'u ise henüz yok; mevcut rastgele ifade/akis testleri deterministik ve sabit sayıda.
- **Strict tip denetimi:** `quality_check.py` sözdizimi, JSON, action sabitleme, çakışma işaretleri ve JS sözdizimini denetliyor; mypy/pyright gibi tam bir statik tip denetçisi ve ruff/eslint gibi tam lint kurulumu yoktur.
- **Bluesky arayüz kontrolü:** Kart çıkarımı API ile doğrulandı; gerçek gönderi paylaşıldıktan sonra arayüzdeki kart görünümü kullanıcı tarafından kontrol edilmelidir.
- **v2.1.0 ve v2.2.0 araçları:** v2.1.0 yapılandırılmış hata değerleri ve `raise`, ikili `files` yardımcıları, `bibo fmt`, `bibo lsp`, VS Code eklentisi 0.8.0, REPL devamları, diferansiyel fuzzing ve ruff/mypy CI işlerini ekledi. v2.2.0 `bibo lint`, hazır assertion'lı Bibo proje test dosyaları, paket klasörleri ve noktalı import'lar, tarayıcı oyun alanı, saf Python wheel/sdist paketleme ve `package` CI işini ekledi; toplam 713 test. Ayrıntılar `CHANGELOG.md`, `docs/github/release-v2.1.0.md`, `docs/github/release-v2.2.0.md` ve `docs/packaging.md` dosyalarında.
