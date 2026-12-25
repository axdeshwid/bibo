# GitHub paylaşım kiti

Bu klasördeki dosyalar GitHub'da paylaşacağın hazır metinleri içerir. Hepsi birer taslak: göndermeden önce oku ve sana ait olmayan cümleleri kendi cümlelerinle değiştir.

| Dosya | Ne için |
|---|---|
| `repo-about.md` | Deponun "About" açıklaması ve konu etiketleri (topics) |
| `release-v0.3.0.md` | GitHub Releases için v0.3.0 sürüm notları |
| `release-v0.2.0.md` | v0.2.0 sürüm notları |
| `release-v0.1.0.md` | İlk sürümün notları |
| `announcement.md` | İlk duyuru gönderisi (GitHub Discussions, İngilizce ve Türkçe) |
| `yazim-rehberi.md` | Paylaşmadan önce okunacak yazım rehberi ve kontrol listesi |

## Sıra

1. GitHub'da boş bir `bibo` deposu aç (README, .gitignore ve lisans ekleme).
2. Bu klasördeki commit'leri ve etiketleri gönder:
   `git push -u origin main --follow-tags`
3. Depo sayfasında "About" dişlisine tıkla; `repo-about.md` içindeki açıklamayı ve konu etiketlerini yapıştır.
4. Releases -> "Draft a new release": `v0.2.0` etiketini seç, `release-v0.2.0.md` içeriğini yapıştır ve yayınla. İstersen aynı şekilde `v0.1.0` sürümünü de oluştur.
5. Discussions sekmesini aç (Settings -> Features -> Discussions) ve `announcement.md` içindeki gönderiyi Announcements kategorisine ekle.
6. Bundan sonraki her sürümde `yazim-rehberi.md` içindeki kontrol listesini uygula.
