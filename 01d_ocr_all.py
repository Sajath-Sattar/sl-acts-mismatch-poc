"""Script 01d: run Tesseract OCR on EVERY page of EVERY Sinhala PDF in data/raw.

For each Act it also does a digit check: numbers that OCR found in the Sinhala text but that
appear nowhere in the English text are listed as "suspicious" (OCR often misreads digits,
e.g. 2006 read as 9006).

Input : data/raw/*_si.pdf (and the matching data/text/*_en.txt for the digit check)
Output: data/ocr/<name>_ocr.txt   (all pages, separated by === PAGE BREAK ===)
        results/ocr_all_pages.csv  (one row per page)
        results/ocr_all_summary.csv (one row per Act)

Run:   python 01d_ocr_all.py            (skips Acts already done)
       python 01d_ocr_all.py --redo     (does every Act again)"""
import re, sys, time
from pathlib import Path
import pandas as pd
import pymupdf as fitz
import pytesseract
from PIL import Image

# Where the Windows installer puts Tesseract. Change this if you installed it elsewhere.
pytesseract.pytesseract.tesseract_cmd = r"C:\Program Files\Tesseract-OCR\tesseract.exe"

RAW, TEXT, OCR, RESULTS = Path("data/raw"), Path("data/text"), Path("data/ocr"), Path("results")
OCR.mkdir(parents=True, exist_ok=True)
RESULTS.mkdir(exist_ok=True)
BREAK = "\n\n=== PAGE BREAK ===\n\n"
REDO = "--redo" in sys.argv


def page_image(page, dpi=300):
    """Draw one PDF page as a picture, as if it were scanned."""
    pix = page.get_pixmap(dpi=dpi)
    return Image.frombytes("RGB", (pix.width, pix.height), pix.samples)


def sinhala_share(text):
    """Share of non-space characters that are Sinhala letters."""
    chars = [c for c in text if not c.isspace()]
    return sum("\u0D80" <= c <= "\u0DFF" for c in chars) / max(len(chars), 1)


def page_label(text):
    if len(text.strip()) < 30:
        return "blank or nearly blank"
    if sinhala_share(text) < 0.3:
        return "not Sinhala (maybe Tamil or English)"
    return "Sinhala"


def numbers(text):
    """Numbers with 2 or more digits (years, Act numbers, section numbers)."""
    return set(re.findall(r"\d{2,}", text))


page_rows, act_rows = [], []
pdfs = sorted(RAW.glob("*_si.pdf"))
if not pdfs:
    raise SystemExit("No Sinhala PDFs found in data/raw (names must end in _si.pdf).")

for pdf in pdfs:
    out = OCR / f"{pdf.stem}_ocr.txt"
    if out.exists() and not REDO:
        print(f"{pdf.name}: already done, skipping (use --redo to do it again)")
        pages = out.read_text(encoding="utf-8").split(BREAK)
    else:
        start = time.time()
        pages = []
        with fitz.open(pdf) as doc:
            for i, page in enumerate(doc, start=1):
                text = pytesseract.image_to_string(page_image(page), lang="sin")
                pages.append(text)
                print(f"{pdf.name}: page {i} of {len(doc)} done ({page_label(text)})")
        out.write_text(BREAK.join(pages), encoding="utf-8")
        print(f"{pdf.name}: finished in {time.time() - start:.0f} seconds -> {out}")

    for i, text in enumerate(pages, start=1):
        page_rows.append({"file": pdf.name, "page": i, "characters": len(text.strip()),
                          "sinhala_share": round(sinhala_share(text), 2), "label": page_label(text)})

    # Digit check against the English version of the same Act
    english = TEXT / f"{pdf.stem[:-3]}_en.txt"            # nata_2006_si -> nata_2006_en
    sinhala_pages = [t for t in pages if page_label(t) == "Sinhala"]
    if english.exists():
        suspicious = sorted(numbers("".join(sinhala_pages)) - numbers(english.read_text(encoding="utf-8")))
    else:
        suspicious = ["(no English text found to compare)"]
    act_rows.append({"file": pdf.name, "pages": len(pages),
                     "sinhala_pages": len(sinhala_pages),
                     "other_or_blank_pages": len(pages) - len(sinhala_pages),
                     "suspicious_numbers": len(suspicious) if english.exists() else "",
                     "examples": " ".join(suspicious[:15])})

pd.DataFrame(page_rows).to_csv(RESULTS / "ocr_all_pages.csv", index=False, encoding="utf-8-sig")
summary = pd.DataFrame(act_rows)
summary.to_csv(RESULTS / "ocr_all_summary.csv", index=False, encoding="utf-8-sig")
print("\n" + summary.to_string(index=False))
print("\nSaved data/ocr/*_ocr.txt, results/ocr_all_pages.csv and results/ocr_all_summary.csv")
