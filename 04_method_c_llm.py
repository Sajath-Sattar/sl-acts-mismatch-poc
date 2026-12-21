"""Script 04, Method C: ask an LLM (Gemini) whether each Sinhala-English pair differs in meaning.
The model is used as it is (prompting only, no training). It only sees the two texts,
never the answer labels.

Input : data/pairs/all_pairs.csv
Output: results/method_c_raw/<pair_id>.json  (every raw answer is saved, so nothing is asked twice)
        results/method_c.csv                 (one row per pair, with the quote check)
        results/method_c_run.json            (model, settings, prompt and date, for the report)

Run:   python 04_method_c_llm.py"""
import json, time, unicodedata
from datetime import datetime
from pathlib import Path
from typing import Literal
import pandas as pd
from pydantic import BaseModel
from google import genai
from google.genai import types

MODEL = "gemini-3.7-flash"
TEMPERATURE = 0          # same input -> (nearly) same answer
WAIT_SECONDS = 7         # pause between requests, to stay inside the free-tier limit

RAW = Path("results/method_c_raw")
RAW.mkdir(parents=True, exist_ok=True)

PROMPT = """You compare the Sinhala and English versions of the same section of a Sri Lankan Act.
Decide whether they differ in legal meaning.

Count as a difference only these types:
- number: a different amount, period, date, percentage or count
- obligation: duty vs permission changes (for example shall/must vs may; යුතු vs හැකි)
- condition: a condition, exception or limit is present in one version but missing or different in the other
- term: a word with a broader, narrower or different meaning (for example a different object or group)

Ignore differences in wording, grammar, word order or style that keep the same legal meaning.

Rules:
- Quote the exact words that differ, copied character for character from each text. If there is no difference, leave the quotes empty.
- Do not say which version is legally correct. Only describe the difference.
- Keep the explanation to one or two sentences."""


class Answer(BaseModel):
    decision: Literal["mismatch", "match"]
    category: Literal["number", "obligation", "condition", "term", "none"]
    sinhala_quote: str
    english_quote: str
    explanation: str


def norm(text):
    """Make text comparable: same Unicode form, single spaces."""
    return " ".join(unicodedata.normalize("NFC", text).split())


def quote_ok(quote, text):
    return norm(quote) in norm(text) if quote.strip() else None


def ask(client, si_text, en_text):
    """Send one pair. Retries if Google is busy or the per-minute limit is hit."""
    contents = f"SINHALA TEXT:\n{si_text}\n\nENGLISH TEXT:\n{en_text}"
    config = types.GenerateContentConfig(
        system_instruction=PROMPT, temperature=TEMPERATURE,
        response_mime_type="application/json", response_schema=Answer)
    for attempt in range(1, 6):
        try:
            reply = client.models.generate_content(model=MODEL, contents=contents, config=config)
            answer = json.loads(reply.text)
            answer["model_version"] = getattr(reply, "model_version", None) or "not reported"
            return answer
        except Exception as e:
            code = getattr(e, "code", None)
            if code == 429 and "PerDay" in str(e):
                raise SystemExit("\nDaily free limit reached. Your answers so far are saved.\n"
                                 "Run this script again after the limit resets (about 1:30 pm Sri Lanka time).")
            busy = code in (429, 500, 503)
            no_internet = code is None and "connect" in type(e).__name__.lower() or "getaddrinfo" in str(e)
            if (busy or no_internet) and attempt < 5:
                wait = 30 * attempt
                why = "internet dropped" if no_internet else f"Google busy or limit reached ({code})"
                print(f"   {why}, waiting {wait}s and trying again...")
                time.sleep(wait)
            else:
                raise


client = genai.Client(http_options=types.HttpOptions(timeout=120_000))  # 2-minute timeout per request
pairs = pd.read_csv("data/pairs/all_pairs.csv", encoding="utf-8-sig", dtype=str).fillna("")

for n, row in enumerate(pairs.itertuples(), start=1):
    cache = RAW / f"{row.pair_id}.json"
    if cache.exists():
        print(f"{n}/{len(pairs)} {row.pair_id}: already done")
        continue
    answer = ask(client, row.si_text, row.en_text)
    cache.write_text(json.dumps(answer, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"{n}/{len(pairs)} {row.pair_id}: {answer['decision']} ({answer['category']})")
    time.sleep(WAIT_SECONDS)

# Collect all answers into one table and run the quote check
rows, versions = [], set()
for row in pairs.itertuples():
    a = json.loads((RAW / f"{row.pair_id}.json").read_text(encoding="utf-8"))
    si_ok, en_ok = quote_ok(a["sinhala_quote"], row.si_text), quote_ok(a["english_quote"], row.en_text)
    if a["decision"] == "match":
        check = "not needed"
    elif si_ok is False or en_ok is False:
        check = "FAILED (quote not in text)"
    elif si_ok is None and en_ok is None:
        check = "FAILED (no quote given)"
    else:
        check = "passed"
    versions.add(a.get("model_version", "not recorded (early run)"))
    rows.append({"pair_id": row.pair_id,
                 "flag": a["decision"],
                 "predicted_type": "" if a["category"] == "none" else a["category"],
                 "quote_check": check,
                 "sinhala_quote": a["sinhala_quote"], "english_quote": a["english_quote"],
                 "explanation": a["explanation"]})

out = pd.DataFrame(rows)
out.to_csv("results/method_c.csv", index=False, encoding="utf-8-sig")

Path("results/method_c_run.json").write_text(json.dumps({
    "model_requested": MODEL, "model_versions_reported": sorted(versions), "temperature": TEMPERATURE, "date": datetime.now().isoformat(timespec="seconds"),
    "pairs": len(pairs), "prompt": PROMPT}, ensure_ascii=False, indent=2), encoding="utf-8")

print("\n" + out[["pair_id", "flag", "predicted_type", "quote_check"]].to_string(index=False))
print("\nSaved results/method_c.csv and results/method_c_run.json")
