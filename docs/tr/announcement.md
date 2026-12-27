# Sürüm duyurusu: v1.1.0 (Türkçe)

GitHub Discussions -> Announcements kategorisine yapıştırabilirsin. İngilizcesi: [docs/github/announcement.md](../github/announcement.md)

**Başlık:** Bibo v1.1.0 çıktı: Bibo Blog, yeni site tasarımı ve kurulum güncellemeleri

---

Merhaba, ben Axdesh. Programlama dillerinin nasıl çalıştığını öğrenmek için
Python ile sıfırdan bir dil yazıyorum. Bugün Bibo **v1.1.0** sürümüne ulaştı.

Dil çalışma zamanı v1.0'daki kararlı sürümle aynı; bu sürüm site, Windows
kurulum dosyası, VS Code eklentisi ve proje dosyalarına odaklanıyor.

1.1'de neler yeni:

- **Bibo Blog:** sürüm yazıları artık ayrı bir blog bölümünde:
  https://axdeshwid.github.io/bibo/blog/. İlk yazı olan Bibo 1.0.0 duyurusu
  https://axdeshwid.github.io/bibo/blog/2026/12/26/Bibo-1.0.0/ adresinde;
  İngilizce ve Türkçe sürümleri ve büyük sosyal kartı var.
- **Yeni site tasarımı:** site Bibo'nun teal ve mint paletini, kendi
  sunucumuzdaki Space Grotesk ve Manrope fontlarını, yuvarlak kartları, hap
  navigasyonu, kompakt yapışkan başlığı ve koyu teal footer'ı kullanıyor.
  Açık/Koyu/Sistem tema düğmesi ana site ve blog arasında ortak.
- **Kurulum güncellemeleri:** `BiboSetup.exe` Install Now ve Customize
  installation akışına, başlıkta gerçek Bibo `[B]` logosuna ve çalıştırılabilir
  dosyalar için Bibo ikonuna sahip. Windows Yüklü uygulamalar listesine
  **Bibo Language 1.1.0** olarak kaydoluyor; `bibo` diye aratınca çıkıyor.
- **VS Code eklentisi 0.6.0:** `.bibo` dosyaları Gezgin'de Bibo `[B]` dosya
  ikonuyla görünüyor. Sözdizimi renklendirme, oynat düğmesi, REPL komutu ve
  Code Runner desteği de duruyor.
- **Proje dosyaları:** repo kökü daha temiz (`bibo/`, `docs/`, `examples/`,
  `tests/`, `tools/`), site iki dilli ve `.github/ISSUE_TEMPLATE/` ile
  `SECURITY.md` hata bildirimini, özellik önerisini ve özel güvenlik
  bildirimini kolaylaştırıyor.
- **Testler:** site, blog, sosyal kart, yönlendirmeler, tema düğmesi ve yeni
  tasarım kontrolleri dahil 648 test.

Benchmark sayıları hâlâ v1.0.0 sonuçları: launcher ile hızlı arka uç hesaplama
benchmark'larını CPython 3.11'in 0,8-1,1 katında çalıştırıyor ve launcher
başlangıcı 0,057 sn'ye karşı 0,055 sn.

### Nasıl alınır?

- Windows kurulum dosyası: `BiboSetup.exe` (Python 3.10 veya üzeri gerekir) ve
  `bibo-0.6.0.vsix` VS Code eklentisi sürüm sayfasında.
- 1.0.0'dan yükseltme: yeni kurulum dosyasını Install Now ile çalıştır ve yeni
  bir terminalde `bibo --version` yaz; `Bibo 1.1.0` görürsün.
- Kaynaktan: `python -S bibo/launcher.py run examples/hello.bibo` ya da yedek
  olarak `python -m bibo`.
- Her şeyi çalıştır: `bibo test` bütün 648 testi çalıştırır; site ve blog
  `bibo run docs/website/site.bibo build _site` ile yeniden üretilir.

Sürüm notlarının tamamı: https://github.com/axdeshwid/bibo/releases/tag/v1.1.0

Takip eden, dili deneyen, kodu okuyan ya da hatayı gösteren herkese teşekkürler.
