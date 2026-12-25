# Sürüm duyurusu: v0.5.2 (Türkçe)

GitHub Discussions -> Announcements kategorisine yapıştırabilirsin. İngilizcesi: [docs/github/announcement.md](../github/announcement.md)

**Başlık:** Bibo v0.5.2: VS Code'da Code Runner desteği ve Bibo eksikse indirme uyarısı

---

Merhaba, ben Axdesh. Programlama dillerinin nasıl çalıştığını öğrenmek için
Python ile sıfırdan bir dil yazıyorum. Son sürüm v0.5.2; bu sürüm VS Code
eklentisi için küçük bir güncelleme (eklenti sürümü 0.2.0).

Code Runner'ın **Run Code** düğmesine bir `.bibo` dosyasında basınca "Code
language not supported or defined." yazısı çıkıyordu. Bu metin Code Runner'ın
içinde olduğu için başka bir eklenti onu değiştiremiyor. Bunun yerine Bibo
eklentisi Code Runner'ı `.bibo` dosyalarıyla çalışır hale getiriyor: Code
Runner kuruluysa ve bir `.bibo` dosyası açarsan eklenti, kullanıcı
ayarlarındaki `code-runner.executorMapByFileExtension` ayarına
`".bibo": "bibo"` girdisini ekliyor (kullanıcı daha önce kendi `.bibo`
girdisini yazmadıysa). Code Runner'ın diğer varsayılanları korunuyor.
Böylece **Run Code** düğmesi dosyayı çalıştırıyor. Code Runner varsayılan
olarak Output panelinde çalıştırdığı için `input()` orada çalışmıyor; girdi
okuyan programlarda `code-runner.runInTerminal` ayarını `true` yapabilir ya da
Bibo'nun oynat düğmesini kullanabilirsin.

İkinci değişiklik "Bibo kurulu değil" durumu. Yalnızca VS Code eklentisini
kurduysan ve Bibo'nun kendisi kurulu değilse, Bibo'nun oynat düğmesi ve
**Bibo: Open Bibo REPL** komutu artık şöyle bir uyarı gösteriyor:

```text
Bibo is not installed. Download BiboSetup.exe from
https://github.com/axdeshwid/bibo/releases/latest, run it, then try again.
```

Yanında da **Open download page** düğmesi var. Önceden bu komutlar `bibo`
bulunamadı diyen bir terminal açıyordu.

Python testleri hâlâ 390 tane ve hepsi geçiyor. `tools/test_vscode_extension.js`
içindeki eklenti kontrolleri 7'den 11'e çıktı (PATH araması, var olan Code
Runner girdisini fark etme ve Code Runner'ın varsayılan ayarlarını
değiştirmediğini kontrol etme). Code Runner kurulumunu VS Code içinde geçici
bir profille de test ettim: bir `.bibo` dosyası `.bibo` çalıştırıcısını aldı
ve Code Runner'ın diğer 36 dosya uzantısı eşlemesi yerinde kaldı.

Dil, derleyici, sanal makine ve standart kütüphane değişmedi. Hız için v0.5.0
sayıları geçerli: özyinelemeli `fib(25)` Bibo'da 1,431 saniye, CPython 3.11'de
0,075 saniye; 200.000 turluk `while` döngüsü Bibo'da 0,758 saniye, CPython'da
0,086 saniye.

Denersen şunları merak ediyorum:

1. `.bibo` dosyasını VS Code'da açtıktan sonra Code Runner'ın **Run Code**
   düğmesi dosyanı çalıştırdı mı? Hangi Code Runner ve VS Code sürümünü
   kullanıyorsun?
2. `BiboSetup.exe` kurmadan yalnızca eklentiyi kurduysan Bibo'nun oynat
   düğmesinde indirme uyarısı çıktı mı?

Repo: https://github.com/axdeshwid/bibo
Sürüm: https://github.com/axdeshwid/bibo/releases/tag/v0.5.2
