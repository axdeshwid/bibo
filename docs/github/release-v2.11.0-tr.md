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

| Dosya | SHA-256 |
| --- | --- |
| BiboSetup.exe | `718fcd746b8a0823cb8e12426f38b1d8653d8be86bc1754ffa590bbb013b809e` |
| bibo-0.8.0.vsix | `afc1c6bf4f541fdf919ac70f11ff8528387ed2426f467ced4901f566af84dcb4` |
| bibo_lang-2.11.0-py3-none-any.whl | `e704bbaaf16e6dbdec2288a8c84c187fb2050bbee213993504394bddfdd77405` |
| bibo_lang-2.11.0.tar.gz | `0bc4b818f56c68d3ab996f210655567eba2fa60071c2cfb7e5d54d7ba19a0b55` |
