"""Script 01: turn every PDF in data/raw into text, and check how readable each page is.
Input : data/raw/*_si.pdf and *_en.pdf
Output: data/text/*.txt, results/extraction_pages.csv, results/extraction_summary.csv"""
from pathlib import Path
import pandas as pd

try:
    import pymupdf as fitz  # PyMuPDF (preferred)
    ENGINE = "pymupdf"
    def read_pages(path):
        with fitz.open(path) as doc:
            return [page.get_text() for page in doc]
except ImportError:
    import pdfplumber  # fallback if PyMuPDF is not installed
    ENGINE = "pdfplumber"
    def read_pages(path):
        with pdfplumber.open(path) as pdf:
            return [(page.extract_text() or "") for page in pdf.pages]

RAW, TEXT, RESULTS = Path("data/raw"), Path("data/text"), Path("results")
TEXT.mkdir(parents=True, exist_ok=True)
RESULTS.mkdir(exist_ok=True)

SINHALA = ("\u0D80", "\u0DFF")                       # Unicode block for Sinhala
VOWEL_SIGNS = set("\u0D82\u0D83\u0DF2\u0DF3") | {chr(c) for c in range(0x0DCA, 0x0DE0)}


def share_of_script(text, lo, hi):
    """Share of letters in the text that fall inside the Unicode range lo..hi."""
    letters = [c for c in text if c.isalpha() or c in VOWEL_SIGNS]
    if not letters:
        return 0.0
    return sum(lo <= c <= hi for c in letters) / len(letters)


def jumbled_share(text):
    """Correct Sinhala words never START with a vowel sign or hal kirima.
    If many do, the PDF stored the letters in the wrong order."""
    words = [w for w in text.split() if any(SINHALA[0] <= c <= SINHALA[1] for c in w)]
    if not words:
        return 0.0
    return sum(w[0] in VOWEL_SIGNS for w in words) / len(words)


def page_status(text, language):
    if len(text.strip()) < 50:
        return "empty (scanned image?)"
    if language == "si":
        if share_of_script(text, *SINHALA) < 0.5:
            return "not Sinhala Unicode (old font or scan)"
        if jumbled_share(text) > 0.02:
            return "jumbled vowel signs"
        return "ok"
    return "ok" if share_of_script(text, "A", "z") >= 0.8 else "garbled"


rows = []
for pdf in sorted(RAW.glob("*.pdf")):
    language = pdf.stem.split("_")[-1]               # file names end in _si or _en
    pages = read_pages(pdf)
    out = TEXT / f"{pdf.stem}.txt"
    out.write_text("\n\n=== PAGE BREAK ===\n\n".join(pages), encoding="utf-8")
    for number, page_text in enumerate(pages, start=1):
        rows.append({"file": pdf.name, "language": language, "page": number,
                     "characters": len(page_text), "status": page_status(page_text, language)})
    print(f"{pdf.name}: {len(pages)} pages -> {out}")

if not rows:
    print("No PDFs found in data/raw. Name them like nata_2015_si.pdf and nata_2015_en.pdf")
else:
    df = pd.DataFrame(rows)
    df.to_csv(RESULTS / "extraction_pages.csv", index=False, encoding="utf-8-sig")
    summary = pd.crosstab(df["file"], df["status"], margins=True, margins_name="total")
    summary.to_csv(RESULTS / "extraction_summary.csv", encoding="utf-8-sig")
    print(f"\nExtraction engine: {ENGINE}\n")
    print(summary.to_string())