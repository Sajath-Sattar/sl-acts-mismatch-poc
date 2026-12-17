# Sinhala–English Act Mismatch Detection: Proof of Concept

Final Year Project (BSc Computer Science, University of Westminster / IIT), 2026–27.
**Project:** Explainable detection of meaning mismatches between the Sinhala and English versions of Sri Lankan Acts. Tamil is future work.

This repository is the **proof of concept (POC)**: a small feasibility check run on 3 Acts before building the full system. It answers three questions:

| # | Question | Answer so far |
|---|----------|---------------|
| Q1 | Can clean text be extracted from official Sinhala and English PDFs? | English: yes. Sinhala: not directly for any of the 3 Acts, but fixable (font conversion, OCR). |
| Q2 | Can English and Sinhala sections be paired automatically? | Yes, by section number (15 pairs built). |
| Q3 | Can a simple method detect planted mismatches? | Partly. Rule baseline caught 6 of 10, with 3 false alarms out of 15 matching pairs. |

## Acts used

| File prefix | Act | Sinhala PDF problem | Fix |
|---|---|---|---|
| `nata_2006` | National Authority on Tobacco and Alcohol Act No. 27 of 2006 | Hidden embedded fonts, text unreadable | Tesseract OCR (`01d`) |
| `nata_2015` | NATA (Amendment) Act No. 3 of 2015 | Old FM Abhaya font | Pandukabhaya converter (`01b`) |
| `emp_2026` | Employment of Women, Young Persons and Children (Amendment) Act No. 21 of 2026 | Broken Unicode character map | Corrected by hand in `data/pairs/pairs.csv` (not yet checked by a Sinhala reader) |

All PDFs are public Acts from official government sources (see `data/sources.csv`).

## Pipeline (run in this order)

| Script | What it does | Main output |
|---|---|---|
| `01_extract.py` | Extracts text from every PDF and labels each page (ok / old font / jumbled / empty) | `data/text/`, `results/extraction_summary.csv` |
| `01b_convert_sinhala.py` | Converts FM Abhaya Sinhala to Unicode (2015 Act only) | `data/text/nata_2015_si_unicode.txt` |
| `01c_ocr_test.py` | OCR accuracy test on pages where the correct text is known | `results/ocr_test.csv` |
| `01d_ocr_all.py` | OCR on every Sinhala page, with a digit check against the English | `data/ocr/*_ocr.txt`, `results/ocr_all_summary.csv` |
| `02_plant_mismatches.py` | Copies matching pairs and plants one known change in each (10 changes) | `data/pairs/all_pairs.csv` |
| `03_method_a_rules.py` | Method A, rule baseline: compares numbers, shall/may words, exception words | `results/method_a.csv` |

`data/pairs/pairs.csv` (15 matching section pairs) and `data/pairs/real_candidates.csv` (7 possible real mismatches) were built by hand from the extracted text.

## Key results

**OCR (Tesseract, free).** All 47 Sinhala pages took about 2 minutes. On 4 test pages, order-free word accuracy was 94–99%. The main weakness is digits (e.g. 2006 read as 9006), which the digit check in `01d` catches.

**Method A (rules) on 25 pairs (15 matching + 10 planted):**

| Mismatch type | Caught |
|---|---|
| Number | 3 / 3 |
| Obligation (shall / may) | 3 / 3 |
| Condition removed | 0 / 2 |
| Term changed | 0 / 2 |
| **False alarms** | **3 / 15 matching pairs** |

Conclusion: rules handle numbers and modal verbs but miss meaning changes, which motivates the LLM-based method planned next.

**Real candidate found:** "carton" in the English NATA Act is "cardboard box" (කාඩ්බෝඩ් පෙට්ටිය) in the Sinhala version. This is relevant to a 2019 Court of Appeal case about cartons.

## Known limitations

- Sinhala hand corrections (2026 Act) have not been verified by a Sinhala reader.
- The Sinhala number-word list in `03` was written while looking at these same pairs, so Method A's score is optimistic. A separate test set is needed in the full project.
- Only 25 pairs: results are counts, not reliable percentages.
- `data/text/nata_2006_si_unicode.txt` is a failed conversion kept as evidence; use `data/ocr/nata_2006_si_ocr.txt` instead.
- The output never says which language version is legally correct; it only flags differences for a person to check.

## How to run

Requires Python 3.14 and, for OCR, [Tesseract](https://github.com/UB-Mannheim/tesseract/wiki) with the Sinhala (`sin`) language data. The scripts expect Tesseract at `C:\Program Files\Tesseract-OCR\tesseract.exe`.

```
python -m venv .venv
.venv\Scripts\activate
python -m pip install -r requirements.txt
python 01_extract.py
```

Then run the other scripts in the order above.

## Next steps

1. Split the 2006 OCR text into sections and pair it with the English.
2. Method C: LLM-based detection with explanations and a quote check, compared with Method A on the same pairs.
3. Scoring script, then expand to 20–30 Acts.

## Ethics and AI use

- Class 1 ethics: public Acts only, no human participants at this stage.
- **AI assistance:** Claude (Anthropic) was used to plan the POC, explain problems, and write most of the code. I ran all scripts, checked the outputs and made the project decisions.
