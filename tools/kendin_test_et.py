"""Kendin test et: Bibo'nun çalıştığını tek komutla kontrol et.

Kullanım (proje klasöründe):

    python tools/kendin_test_et.py

Sırayla şunları kontrol eder:
  1. Python sürümü (3.10+)
  2. Otomatik testler (python -m unittest)
  3. v0.3.0 özellikleri (listeler, for, indeksleme, ...)
  4. Örnek dosyalar
  5. REPL (etkileşimli kabuk)

Hepsi geçerse çıkış kodu 0 olur. Adım adım rehber: docs/tr/test-rehberi.md
"""

from __future__ import annotations

import io
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from bibo import __version__, run  # noqa: E402
from bibo.repl import run_repl  # noqa: E402


def calistir(kaynak: str, girdi: str = "") -> str:
    out = io.StringIO()
    run(kaynak, stdout=out, stdin=io.StringIO(girdi))
    return out.getvalue()


def repl_calistir(satirlar: list[str]) -> str:
    out = io.StringIO()
    run_repl(stdin=io.StringIO("".join(satirlar)), stdout=out)
    return out.getvalue()


def kontrol(ad: str, kosul: bool, ayrinti: str = "") -> bool:
    if kosul:
        print(f"  [OK]   {ad}")
    else:
        print(f"  [HATA] {ad} {ayrinti}".rstrip())
    return kosul


def main() -> int:
    # Windows'ta çıktı yönlendirildiğinde Türkçe karakterler sorun çıkarmasın.
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            try:
                stream.reconfigure(errors="replace")
            except (ValueError, OSError):
                pass

    sonuc = True
    print(f"Bibo {__version__} - kendin test et")
    print("=" * 44)

    print("\n1) Python sürümü")
    surum = f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}"
    sonuc &= kontrol(f"Python {surum} (3.10 veya üzeri gerekli)", sys.version_info >= (3, 10))

    print("\n2) Otomatik testler (python -m unittest)")
    proc = subprocess.run(
        [sys.executable, "-m", "unittest"],
        cwd=str(ROOT),
        capture_output=True,
        text=True,
        errors="replace",
    )
    cikti = (proc.stdout or "") + "\n" + (proc.stderr or "")
    satirlar = [s.strip() for s in cikti.splitlines() if s.strip().startswith("Ran ")]
    ozet = satirlar[-1] if satirlar else "özet bulunamadı"
    sonuc &= kontrol(f"Testler: {ozet}", proc.returncode == 0, "(ayrıntı için: python -m unittest)")

    print("\n3) Sürüm özellikleri")
    kontroller = [
        ("Liste oluşturma ve yazdırma", lambda: calistir("print([1, 2, 3])") == "[1, 2, 3]\n"),
        (
            "İndeksleme (ilk ve son eleman)",
            lambda: calistir('items = ["a", "b", "c"]\nprint(items[0], items[-1])') == "a c\n",
        ),
        (
            "İndekse değer atama",
            lambda: calistir("items = [1, 2]\nitems[0] = 9\nprint(items)") == "[9, 2]\n",
        ),
        (
            "append ve pop",
            lambda: calistir("items = [1]\nappend(items, 2)\nprint(pop(items), items)") == "2 [1]\n",
        ),
        (
            "range ile for döngüsü",
            lambda: calistir("total = 0\nfor n in range(1, 5) {\n    total = total + n\n}\nprint(total)")
            == "10\n",
        ),
        (
            "Metin üzerinde for ve indeksleme",
            lambda: calistir('word = "bibo"\nprint(word[0], word[-1], len(word))\nfor ch in "ab" { print(ch) }')
            == "b o 4\na\nb\n",
        ),
        (
            "Fonksiyon, closure ve özyineleme",
            lambda: calistir(
                "fn make(n) {\n"
                "    fn add(x) { return x + n }\n"
                "    return add\n"
                "}\n"
                "add5 = make(5)\n"
                "fn fact(n) {\n"
                "    if n <= 1 { return 1 }\n"
                "    return n * fact(n - 1)\n"
                "}\n"
                "print(add5(3), fact(5))"
            )
            == "8 120\n",
        ),
    ]
    for ad, test in kontroller:
        try:
            sonuc &= kontrol(ad, bool(test()))
        except Exception as hata:  # noqa: BLE001
            sonuc &= kontrol(ad, False, f"-> {type(hata).__name__}: {hata}")

    print("\n4) Örnek dosyalar")
    ornekler = [
        ("examples/hello.bibo", "", "Hello, Bibo!\nI'm Axdesh and I'm building this language in the open.\n"),
        ("examples/recursion.bibo", "", "5! = 120\n10! = 3628800\nfib(10) = 55\n"),
        (
            "examples/lists.bibo",
            "",
            '["apple", "banana", "cherry"]\napple cherry\n["apple", "blueberry", "cherry"] 3 date\n',
        ),
        ("examples/for_loop.bibo", "", "sum: 8\n"),
        (
            "examples/times_table.bibo",
            "",
            "".join(f"7 x {n} = {7 * n}\n" for n in range(1, 11)),
        ),
        (
            "examples/string_loop.bibo",
            "",
            "programming has 3 vowels\nfirst letter: p | last letter: g\n",
        ),
        ("examples/todo_list.bibo", "buy milk\nlist\ndone\n", "> Added: buy milk\n> - buy milk\n> TODO: buy milk\n"),
        ("examples/even_or_odd.bibo", "14\n", "Enter a number: 14 is even.\n"),
    ]
    for dosya, girdi, beklenen in ornekler:
        try:
            kaynak = (ROOT / dosya).read_text(encoding="utf-8")
            sonuc &= kontrol(dosya, calistir(kaynak, girdi) == beklenen)
        except Exception as hata:  # noqa: BLE001
            sonuc &= kontrol(dosya, False, f"-> {type(hata).__name__}: {hata}")

    print("\n5) REPL (etkileşimli kabuk)")
    repl_cikti = repl_calistir(
        ["numbers = [1, 2, 3]\n", "append(numbers, 4)\n", "numbers[-1]\n", "for n in [1, 2] {\n", "    print(n)\n", "}\n"]
    )
    sonuc &= kontrol("Liste ve for döngüsü REPL'de çalışıyor", "4\n" in repl_cikti and "1\n2\n" in repl_cikti)

    print("\n" + "=" * 44)
    if sonuc:
        print("Hepsi tamam! Bibo çalışıyor.")
    else:
        print("Bazı kontroller başarısız. Ayrıntılar için: python -m unittest")
    print("\nŞimdi sıra sende:")
    print("  python -m bibo                         # REPL'i aç, kendin dene")
    print("  python -m bibo examples/todo_list.bibo # küçük bir programı kullan")
    print("  docs/tr/test-rehberi.md                # adım adım test rehberi + alıştırmalar")
    return 0 if sonuc else 1


if __name__ == "__main__":
    raise SystemExit(main())
