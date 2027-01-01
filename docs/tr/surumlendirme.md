# Sürüm politikası

Bibo, `1.0.0` sürümünden itibaren [Semantic Versioning 2.0.0](https://semver.org/)
kurallarını uygular. Sürümler `MAJOR.MINOR.PATCH` biçimindedir (örneğin
`2.9.0`). Güncel sürüm hattı `2.11.x`'tir.

Kural basit: **sürüm numarası kaç commit olduğunu ya da değişikliğin ne kadar
heyecan verici olduğunu değil, geriye dönük uyumluluğu anlatır.**

| Parça | Ne zaman artar | Kullanıcı için anlamı |
|---|---|---|
| **MAJOR** (`X.0.0`) | Mevcut Bibo programını, verisini veya kurulum düzenini bozan değişiklik | Eski kodun, oturumların veya kurulum betiklerinin güncellenmesi gerekebilir. Sürüm notlarında kırıcı değişiklikler ve geçiş adımları yazılmalıdır. |
| **MINOR** (`x.Y.0`) | Geriye dönük uyumlu yeni özellik veya API | Eski programlar değişmeden çalışmaya devam eder. Yeni davranış eklemelidir veya isteğe bağlıdır. |
| **PATCH** (`x.y.Z`) | Geriye dönük uyumlu hata veya güvenlik düzeltmesi | Eski programlar çalışmaya devam eder. Yeni bir genel özellik eklenmez. |

## Neler MAJOR sayılır?

- Dil sözdizimi veya anlamı eski programları çalıştıramayacak şekilde değişirse.
- Bir standart kütüphane fonksiyonu dönüş tipini, zorunlu argümanlarını, hata davranışını veya varsayılanlarını eski kodu bozacak şekilde değiştirirse. Örnek: `sqlite.query` BLOB değerlerini çözülmüş metin yerine ham bayt döndürmeye başlarsa.
- Güvenlik veya varsayılan davranış değişikliği mevcut uygulamaların düzenlenmesini gerektirirse. Örnek: `web.sessions` en az 32 karakterlik açık bir sır istemeye başlar ve eski oturum dosyaları geçersiz olursa.
- `web.fetch` eskiden kabul ettiği adres veya yanıtları reddetmeye başlarsa.
- Bir CLI komutu veya bayrağı kaldırılır, yeniden adlandırılır ya da uyumsuz değiştirilirse.
- Windows kurulumu veya kaldırıcısı klasör kurallarını, kayıt defteri sözleşmesini, kısayol davranışını veya dosya düzenini uyumsuz değiştirirse.
- Desteklenen en düşük Python sürümü yükseltilirse.
- Kullanımdan kaldırılmış bir özellik kaldırılırsa.

Kırıcı değişiklikler major sürümde yapılabilir; ancak `CHANGELOG.md` içindeki
`Breaking changes` bölümünde ve sürüm notlarında açıkça listelenmeli, geçiş
adımları verilmelidir.

## Neler MINOR sayılır?

- Eski programların anlamını değiştirmeyen yeni dil özelliği.
- Yeni standart kütüphane modülü veya fonksiyonu ya da eski davranışı koruyan varsayılanlı yeni isteğe bağlı parametre.
- Yeni CLI komutu veya seçeneği.
- Mevcut projelerin değişmesini gerektirmeyen yeni web/kurulum özelliği.
- Test matrisine yeni Python sürümü veya desteklenen platform eklenmesi.
- Bir şeyi hâlâ çalışırken kullanımdan kaldırıp uyarı vermek. Kaldırma işlemi sonraki major sürümde olur.

## Neler PATCH sayılır?

- Uygulamayı dokümantasyonla uyumlu hale getiren hata düzeltmesi.
- Geçerli mevcut programları bozmadan bir güvenlik açığını kapatan düzeltme. Güvenli düzeltme eski davranışı bozmak zorundaysa bu MAJOR sürümdür; ya da yeni güvenli davranış major sürüme kadar isteğe bağlı olmalıdır.
- Kodla birlikte gelen dokümantasyon, örnek veya hata mesajı düzeltmeleri.
- Davranışı koruyan performans iyileştirmesi veya iç yeniden düzenleme.

## Hangi değişiklikler Bibo sürümü artırmaz?

Kurulu dil ürününün parçası olmayan değişiklikler gerçek bir sürümle
yayınlanana kadar `[Unreleased]` altında kalır:

- Website metinleri ve blog yazıları; site bağımsız yayınlanır.
- CI yapılandırması, testler, benchmark'lar, sürüm araçları ve repo düzeni.
- Yalnızca dokümantasyon değişiklikleri.

Bunlar yine commit edilir ve test edilir; ancak tek başına yeni sürüm numarası
gerektirmez. Her commit'te veya her küçük düzeltmede sürüm artırılmaz; tutarlı
ve kullanıcıya görünür bir neden birikince sürüm çıkarılır.

VS Code eklentisinin kendi SemVer numarası vardır (şu anda `0.8.0`). Kurallar
aynı: komut/ayar/aktivasyon davranışını bozan değişiklik MAJOR, yeni özellik
MINOR, düzeltme PATCH. Bibo major sürümü otomatik olarak eklentinin major
sürümünü gerektirmez.

## Son kararlar

| Değişiklik | Sürüm | Neden |
|---|---|---|
| `1.0.0` -> `1.1.0` | MINOR | Blog, site tasarımı, kurulum sihirbazı, dosya ikonu ve repo düzeni; mevcut dil kodu uyumlu kaldı. |
| `1.1.0` -> `2.0.0` | MAJOR | Oturum sırrı ve dosya biçimi değişti; `web.fetch` sınırları; varsayılan 500 sayfası; SQLite BLOB dönüş tipi; kurulumun yabancı dolu klasörü reddetmesi. |
| `2.2.0` -> `2.9.0` | MINOR | Python köprüsü ve sistem modülleri (`py`, `process`, `net`, `native`), üretim `web.serve`, `gui`/`media`/`game`/`numeric`, proje araçları (`bibo new`, `bibo doctor`, `bibo build`), VM hata ayıklayıcı/profiler ve genişletilmiş fuzzing; mevcut programlar ve varsayılanlar uyumlu kaldı. |
| `2.9.0` -> `2.10.0` | MINOR | IDE, çevrimdışı kılavuz, Python API belgeleri, REPL komutları ve geriye uyumlu çalışma zamanı iyileştirmeleri. |
| `2.10.0` -> `2.11.0` | MINOR | İki motorda profil çıkarma, sabit bellekli aralıklar, toplu SQLite işlemleri ve IDE güncellemeleri. |
| `2.1.0` -> `2.2.0` | MINOR | `bibo lint`, hazır assertion'lı proje test dosyaları, paket klasörleri ve noktalı import'lar, tarayıcı oyun alanı ve wheel/sdist paketleme; mevcut import'lar ve programlar uyumlu kaldı. |
| `2.0.0` -> `2.1.0` | MINOR | Yapılandırılmış hata değerleri ve `raise`, ikili `files` yardımcıları, `bibo fmt`, `bibo lsp`, REPL devamları, fuzzing ve lint CI; mevcut programlar ve catch metin davranışı uyumlu kaldı. |
| Varsayılanlı isteğe bağlı parametre alan yeni `web` yardımcısı | MINOR | Eklemeli, eski çağrılar çalışmaya devam ediyor. |
| Hata mesajındaki yazım hatasını düzeltmek | PATCH | Davranış veya API değişmiyor. |
| Benchmark testi veya CI işi eklemek | Bibo sürümü artmaz | Dilin yayınlanan API'sinin parçası değil. |

`1.0.0` öncesi `0.x` sürümleri deneyseldi: `0.x` minor artışı kırıcı
değişiklik içerebilirdi. `1.0.0`'dan sonra bu kural geçerli değildir.

`2.0.0` kısa süreliğine `1.2.0` olarak yayınlandı. Yukarıdaki değişiklikler
kırıcı olduğu için `2.0.0`'a taşındı; `1.2.0` kalmak `1.x` minor sürümlerinin
geriye dönük uyumlu olduğu sözünü bozardı.

## Sürüm yayınlama kontrol listesi

1. Değişiklikleri `CHANGELOG.md` içindeki `## [Unreleased]` altında tut ve yukarıdaki tabloya göre sınıflandır.
2. Bir sonraki sürümü belirle: kırıcı değişiklik varsa MAJOR, yoksa yeni özellik varsa MINOR, yoksa PATCH.
3. Sürüm dizelerini birlikte güncelle: `bibo/__init__.py`, `pyproject.toml`, sürüm bekleyen testler, `CHANGELOG.md` (tarihli bölüm, major ise `Breaking changes`), `docs/github/release-vX.Y.Z.md`, README/README.tr ve `SECURITY.md` desteklenen sürüm satırı.
4. Kullanıcıya görünür major veya minor sürümde `docs/website/site.bibo` içindeki blog gönderisi bilgisini ve sosyal kartı güncelle; siteyi derleyip `python tools/check_site.py _site --external` çalıştır.
5. Sürüm kontrollerini çalıştır: `python tools/quality_check.py`, `python -m unittest`, `python tools/self_check.py`, `python tools/release_check.py --tests --installer` ve Windows'ta `python tools/test_installer.py`. Performansa duyarlı kod değiştiyse `python tools/benchmarks/run_runtime_benchmarks.py` ve `python tools/benchmarks/check_regression.py` çalıştır.
6. Commit et, push et, CI'ın (Ubuntu, Windows, macOS, VS Code Extension Host ve performans kapısı) geçmesini bekle, `dist/BiboSetup.exe` ve VSIX dosyalarını üret ve SHA-256 özetlerini kaydet.
7. Değişmez `vX.Y.Z` etiketini ve GitHub release'ini oluştur, varlıkları yükle, yayınlanan özetleri doğrula, repo About açıklamasını güncelle ve canlı siteyi kontrol et.
8. Yayınlanan etiketi kullanıcılar aldıktan sonra taşıma veya silme. Yayından sonra bir sürüm hatalıysa etiketi koru, onu deprecated/yanked olarak işaretle ve düzeltilmiş sürümü yeni bir sürüm numarasıyla yayınla. Geniş duyurudan önce yanlış numaralandırılmış bir sürüm, changelog ve sürüm notlarında açık notla bir kez yeniden numaralandırılabilir (2.0.0'da yapıldığı gibi).

Geçmiş için [`CHANGELOG.md`](../CHANGELOG.md), değişiklik önerme süreci için
[`CONTRIBUTING.md`](../CONTRIBUTING.md) dosyalarına bak. İngilizce sürüm:
[`versioning.md`](../versioning.md).
