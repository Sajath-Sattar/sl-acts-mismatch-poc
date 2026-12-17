"""Script 03, Method A: a rule-based baseline. Compares numbers, obligation words and exception words.
Input : data/pairs/all_pairs.csv     Output: results/method_a.csv"""
import re
from collections import Counter
import pandas as pd

# ---------- word lists: CHECK and EXTEND these against your own Acts ----------
EN_NUMBER_WORDS = {
    "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8,
    "nine": 9, "ten": 10, "eleven": 11, "twelve": 12, "thirteen": 13, "fourteen": 14,
    "fifteen": 15, "sixteen": 16, "seventeen": 17, "eighteen": 18, "nineteen": 19,
    "twenty": 20, "thirty": 30, "forty": 40, "fifty": 50, "sixty": 60, "seventy": 70,
    "eighty": 80, "ninety": 90, "hundred": 100,
}
# Starter list only. Look at how numbers are written in your Sinhala Acts and add them.
SI_NUMBER_WORDS = {
    "දසදහස": 10000, "ලක්ෂ": 100000, "පනස් දහස": 50000,   # amounts (rupees)
    "එකකට": 1, "හයකට": 6, "අසූවක": 80,                    # one (year), six (months), eighty (per cent)
    "දහහතර": 14, "තිහ": 30,
}

EN_DUTY = r"\b(shall|must)\b"
EN_PERMISSION = r"\bmay\b"
SI_DUTY = r"යුතු"                 # e.g. "කළ යුතු ය" (shall / must)
SI_PERMISSION = r"හැකි|හැක(?!ි)"  # e.g. "කළ හැකි ය" (may); counts each word once

EN_EXCEPTIONS = ["unless", "except", "provided that", "subject to", "notwithstanding", "other than"]
SI_EXCEPTIONS = ["හැර", "මිස", "යටත්ව", "එසේ වුව ද", "නොතකා"]
# ------------------------------------------------------------------------------


def digits(text):
    """Numbers written with digits; '50,000' counts as one number."""
    return [float(n.replace(",", "")) for n in re.findall(r"\d[\d,]*(?:\.\d+)?", text)]


def numbers_en(text):
    """Digits plus number words, e.g. 'one hundred thousand' -> 100000, 'twenty-one' -> 21."""
    found = digits(text)
    words = re.findall(r"[a-z]+", text.lower())
    total, current, in_number = 0, 0, False
    for w in words + ["<end>"]:
        if w in EN_NUMBER_WORDS and w != "hundred":
            current += EN_NUMBER_WORDS[w]; in_number = True
        elif w == "hundred" and in_number:
            current *= 100
        elif w == "thousand" and in_number:
            total += current * 1000; current = 0
        else:
            if in_number:
                found.append(float(total + current))
            total, current, in_number = 0, 0, False
    return sorted(found)


def numbers_si(text):
    found = digits(text)
    for word in sorted(SI_NUMBER_WORDS, key=len, reverse=True):   # longest first
        count = text.count(word)
        found += [float(SI_NUMBER_WORDS[word])] * count
        text = text.replace(word, " ")                             # stop shorter words matching inside it
    return sorted(found)


def obligations_en(text):
    t = text.lower()
    return Counter(duty=len(re.findall(EN_DUTY, t)), permission=len(re.findall(EN_PERMISSION, t)))


def obligations_si(text):
    return Counter(duty=len(re.findall(SI_DUTY, text)),
                   permission=len(re.findall(SI_PERMISSION, text)))


def exceptions(text, markers):
    t = text.lower()
    return sum(t.count(m) for m in markers)


def compare(si_text, en_text):
    reasons, types = [], []
    si_nums, en_nums = sorted(set(numbers_si(si_text))), sorted(set(numbers_en(en_text)))
    if si_nums != en_nums:
        types.append("number"); reasons.append(f"numbers SI={si_nums} EN={en_nums}")
    si_ob, en_ob = obligations_si(si_text), obligations_en(en_text)
    if si_ob != en_ob:
        types.append("obligation"); reasons.append(f"obligation SI={dict(si_ob)} EN={dict(en_ob)}")
    si_ex, en_ex = exceptions(si_text, SI_EXCEPTIONS), exceptions(en_text, EN_EXCEPTIONS)
    if si_ex != en_ex:
        types.append("condition"); reasons.append(f"exception words SI={si_ex} EN={en_ex}")
    return {"flag": "mismatch" if types else "match",
            "predicted_type": types[0] if types else "",
            "reason": "; ".join(reasons)}


if __name__ == "__main__":
    pairs = pd.read_csv("data/pairs/all_pairs.csv", encoding="utf-8-sig", dtype=str).fillna("")
    out = pairs[["pair_id"]].copy()
    results = [compare(r.si_text, r.en_text) for r in pairs.itertuples()]
    out = pd.concat([out, pd.DataFrame(results)], axis=1)
    out.to_csv("results/method_a.csv", index=False, encoding="utf-8-sig")
    print(out.to_string(index=False))