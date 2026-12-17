"""Script 01c: test free OCR (Tesseract) on Sinhala Act pages.

Part 1 (known-answer test): OCR pages 2-5 of the 2015 Act, where we already have correct
Sinhala from the font converter, and measure the Character Error Rate (CER).
Part 2 (rescue test): OCR the 2006 Act's first body pages, which no converter could fix.
Part 3 (optional): score Google Docs OCR on the same 2015 pages, if you saved its output.

Input : data/raw/nata_2015_si.pdf, data/raw/nata_2006_si.pdf, data/text/nata_2015_si_unicode.txt
Output: data/ocr/*.txt, data/ocr/nata_2015_si_p2-5.pdf (for Google Docs), results/ocr_test.csv"""
import re, unicodedata
from pathlib import Path
import pandas as pd
import pymupdf as fitz
import pytesseract
from PIL import Image

# Where the Windows installer puts Tesseract. Change this if you installed it elsewhere.
pytesseract.pytesseract.tesseract_cmd = r"C:\Program Files\Tesseract-OCR\tesseract.exe"

OCR = Path("data/ocr"); OCR.mkdir(parents=True, exist_ok=True)
Path("results").mkdir(exist_ok=True)
BREAK = "\n\n=== PAGE BREAK ===\n\n"
PAGES_2015 = [1, 2, 3, 4]     # PDF pages 2-5 (counting from 0): the body of the 2015 Act
PAGES_2006 = [1, 2, 3]        # PDF pages 2-4 of the 2006 Act


def page_image(pdf_path, index, dpi=300):
    """Render one PDF page as a picture, as if it were scanned."""
    with fitz.open(pdf_path) as doc:
        pix = doc[index].get_pixmap(dpi=dpi)
        return Image.frombytes("RGB", (pix.width, pix.height), pix.samples)


def ocr(img):
    return pytesseract.image_to_string(img, lang="sin")


def squash(text):
    """Compare letters only: same Unicode form, no spaces or line breaks."""
    return "".join(unicodedata.normalize("NFC", text).split())


def edit_distance(a, b):
    """Fewest single-letter insertions, deletions or swaps to turn a into b (Levenshtein)."""
    if len(a) < len(b):
        a, b = b, a
    previous = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        current = [i]
        for j, cb in enumerate(b, 1):
            current.append(min(previous[j] + 1, current[j - 1] + 1, previous[j - 1] + (ca != cb)))
        previous = current
    return previous[-1]


def cer(ocr_text, reference):
    """Character Error Rate: share of letters OCR got wrong. 0.02 = 2 wrong letters in 100."""
    ref, hyp = squash(reference), squash(ocr_text)
    return edit_distance(hyp, ref) / max(len(ref), 1)


def sinhala_share(text):
    letters = [c for c in text if not c.isspace()]
    return sum("\u0D80" <= c <= "\u0DFF" for c in letters) / max(len(letters), 1)


rows = []

# ---- Part 1: known-answer test on the 2015 Act ----
reference_pages = Path("data/text/nata_2015_si_unicode.txt").read_text(encoding="utf-8").split(BREAK)
for i in PAGES_2015:
    text = ocr(page_image("data/raw/nata_2015_si.pdf", i))
    (OCR / f"tesseract_2015_p{i + 1}.txt").write_text(text, encoding="utf-8")
    score = cer(text, reference_pages[i])
    rows.append({"test": "known answer", "act": "2015", "page": i + 1, "engine": "tesseract",
                 "cer": round(score, 3), "sinhala_share": round(sinhala_share(text), 2)})
    print(f"2015 page {i + 1}: CER {score:.1%}")

# ---- Part 2: rescue test on the 2006 Act (no reference, so check by eye) ----
for i in PAGES_2006:
    text = ocr(page_image("data/raw/nata_2006_si.pdf", i))
    (OCR / f"tesseract_2006_p{i + 1}.txt").write_text(text, encoding="utf-8")
    rows.append({"test": "rescue", "act": "2006", "page": i + 1, "engine": "tesseract",
                 "cer": None, "sinhala_share": round(sinhala_share(text), 2)})
    print(f"2006 page {i + 1}: {sinhala_share(text):.0%} Sinhala letters (open the file to check by eye)")

# ---- Part 3 (optional): Google Docs OCR on the same 2015 pages ----
small_pdf = OCR / "nata_2015_si_p2-5.pdf"
with fitz.open("data/raw/nata_2015_si.pdf") as src, fitz.open() as out:
    out.insert_pdf(src, from_page=PAGES_2015[0], to_page=PAGES_2015[-1])
    out.save(small_pdf)
google = OCR / "google_2015_p2-5.txt"
if google.exists():
    score = cer(google.read_text(encoding="utf-8"), "".join(reference_pages[i] for i in PAGES_2015))
    rows.append({"test": "known answer", "act": "2015", "page": "2-5", "engine": "google docs",
                 "cer": round(score, 3), "sinhala_share": None})
    print(f"Google Docs, 2015 pages 2-5: CER {score:.1%}")
else:
    print(f"\n(Optional) For Google Docs OCR: upload {small_pdf} to Google Drive, open it with "
          f"Google Docs, download as .txt and save it as {google}, then run this script again.")

pd.DataFrame(rows).to_csv("results/ocr_test.csv", index=False, encoding="utf-8-sig")
print("\nSaved results/ocr_test.csv")
