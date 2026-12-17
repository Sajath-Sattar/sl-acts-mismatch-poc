"""Script 01b: convert old-font (FM Abhaya) Sinhala text into real Unicode Sinhala.
Input : data/text/*_si.txt          Output: data/text/*_si_unicode.txt"""
from pathlib import Path
from pandukabhaya import Converter

conv = Converter("fm_abhaya")
BREAK = "\n\n=== PAGE BREAK ===\n\n"

# Only Acts printed in the old FM Abhaya font. The 2006 Act (hidden fonts) and the 2026 Act
# (broken character map) are NOT FM Abhaya, so converting them only produces junk.
FM_ABHAYA_FILES = ["nata_2015_si.txt"]

for src in [Path("data/text") / name for name in FM_ABHAYA_FILES]:
    pages = src.read_text(encoding="utf-8").split(BREAK)       # convert page by page
    converted = [conv.convert(page) for page in pages]
    out = src.with_name(src.stem + "_unicode.txt")
    out.write_text(BREAK.join(converted), encoding="utf-8")

    letters = [c for c in "".join(converted) if c.isalpha()]
    share = sum("\u0D80" <= c <= "\u0DFF" for c in letters) / max(len(letters), 1)
    print(f"{src.name} -> {out.name}: {len(pages)} pages, {share:.0%} of letters are Sinhala")
    