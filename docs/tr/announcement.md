# Sürüm duyurusu: v0.5.1 (Türkçe)

GitHub Discussions -> Announcements kategorisine yapıştırabilirsin. İngilizcesi: [docs/github/announcement.md](../github/announcement.md)

**Başlık:** Bibo v0.5.1: VS Code eklentisi (BiboSetup.exe otomatik kuruyor)

---

Merhaba, ben Axdesh. Programlama dillerinin nasıl çalıştığını öğrenmek için
Python ile sıfırdan bir dil yazıyorum. Son sürüm v0.5.1.

Bibo'nun artık bir VS Code eklentisi var. `.bibo` dosyaları renkleniyor;
düzenleyici başlığındaki oynat düğmesi dosyayı kaydedip terminalde çalıştırıyor,
yani `input()` kullanan programlar da çalışıyor. Komut paletinde **Bibo: Open
Bibo REPL** komutu da var. Eklenti depodaki `vscode/` klasöründe; npm ya da
vsce kullanmadan, yalnızca Python ile `tools/build_vscode_extension.py`
tarafından `dist/bibo-0.1.0.vsix` olarak paketleniyor.

Windows'ta yeni `BiboSetup.exe` VS Code'u (stable ya da Insiders) bulursa
eklentiyi kendisi kuruyor. Kurulum penceresinde bunun için bir onay kutusu var,
sessiz kurulumda atlamak için `/NOVSCODE` yazılıyor, kaldırıcı da eklentiyi
kaldırıyor. VS Code bulunamazsa ya da kurulum dosyasını kullanmıyorsan sürümün
ekindeki `bibo-0.1.0.vsix` dosyası `code --install-extension bibo-0.1.0.vsix`
komutuyla kuruluyor.

Bir not: ayrı bir eklenti olan Code Runner `.bibo` dosyalarını hâlâ tanımıyor;
**Run Code** düğmesi "Code language not supported or defined." diyor. Onun
yerine Bibo'nun kendi oynat düğmesini kullan.

Dil, derleyici, sanal makine ve standart kütüphane v0.5.0 ile aynı. Python
testleri hâlâ 390 tane; eklentinin de `tools/test_vscode_extension.js`
dosyasında 7 kontrolü var (başlatıcıyı bulma ve argüman tırnaklama). Hız
değişmedi: özyinelemeli `fib(25)` Bibo'da 1,431 saniye, CPython 3.11'de 0,075
saniye (yaklaşık 19 kat yavaş); 200.000 turluk `while` döngüsü 0,758 saniye,
CPython'da 0,086 saniye (yaklaşık 9 kat yavaş).

İki konuda geri bildirim istiyorum:

1. VS Code eklentisini denediysen oynat düğmesi dosyanı çalıştırdı mı? Hangi
   VS Code sürümünü ve işletim sistemini kullandın?
2. Sırada ne olsun: sözlükler ve kümeler mi, daha fazla liste ve metin
   fonksiyonu mu, yoksa web oyun alanı mı?

Repo: https://github.com/axdeshwid/bibo
Sürüm: https://github.com/axdeshwid/bibo/releases/tag/v0.5.1
