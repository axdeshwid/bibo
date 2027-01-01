# Bibo 2.11.0

[Windows kurulumu](https://github.com/axdeshwid/bibo/releases/download/v2.11.0/BiboSetup.exe) · [Ölçümler ve yöntem](https://github.com/axdeshwid/bibo/blob/v2.11.0/docs/tr/performans-plani.md)

## İki motorda profil çıkarma

`bibo profile --python --memory app.bibo` hızlı motoru, `bibo profile --vm app.bibo` referans motorunu ölçer. Bellek raporu Python’un izlediği ayırmaları gösterir. İşlemin toplam belleği farklı olabilir.

- `lazy_range(1000000)` tek tek sayıları saklamaz. Mevcut `range` değiştirilebilir bir liste döndürmeye devam eder.
- `files.each_line` UTF-8 dosyalarını satır satır işler. `numeric.release` bir diziye ait tüm takma adları geçersiz kılar.
- `sqlite.execute_many` parametrelerle toplu yazma yapar. VM küçük fonksiyonları, şablon motoru tekrarlanan alan okumalarını hızlandırır.
- IDE içinde bölünmüş görünümü, komut paletini (Ctrl+Shift+P), canlı tanılamayı ve tanıma gitmeyi (F12) deneyebilirsin.

Python 3.10 veya üzeri, IDE için Tkinter gerekir. VS Code eklentisi 0.8.0 olarak kaldı. Test paketinde 1227 test var.

## Dosya doğrulama

<!-- SHA256 -->
