"""Script 02: copy some matching pairs and plant ONE change in each copy.
Input : data/pairs/pairs.csv      (your hand-aligned, matching pairs)
Output: data/pairs/all_pairs.csv  (originals + planted copies, with labels)"""
import pandas as pd

pairs = pd.read_csv("data/pairs/pairs.csv", encoding="utf-8-sig", dtype=str)

# One line per planted change:
# (pair to copy, side to change "si" or "en", exact text to find, replacement, mismatch type)
# Types: number, obligation, condition, term
PLAN = [
    # --- number (3) ---
    ("e02", "en", "ten thousand rupees", "five thousand rupees", "number"),
    ("n05", "en", "rupees fifty thousand", "rupees five thousand", "number"),
    ("n14", "si", "ජුනි මස 1 වන", "ජුනි මස 30 වන", "number"),                  # Sinhala side: June 1 -> June 30
    # --- obligation (3) ---
    ("n12", "en", "shall use the compact disc", "may use the compact disc", "obligation"),
    ("e06", "en", "the Sinhala text shall prevail", "the Sinhala text may prevail", "obligation"),
    ("n06", "si", "බලාත්මක විය යුතු ය", "බලාත්මක විය හැකි ය", "obligation"),     # Sinhala side: shall -> may
    # --- condition removed (2) ---
    ("e05", "en", " where such offences were committed prior to the coming into operation of this Act", "", "condition"),
    ("n15", "en", ", in so far as they are not inconsistent with the provisions of this Act", "", "condition"),
    # --- broader / narrower term (2) ---
    ("n13", "en", "pictures or pictograms and messages", "pictures and messages", "term"),
    ("n16", "en", "Sinhala and Tamil texts", "Sinhala and English texts", "term"),
]

originals = pairs.assign(label="match", mismatch_type="", changed_side="", change_note="")
planted, copies = [], {}
for pair_id, side, old, new, mtype in PLAN:
    row = pairs.loc[pairs["pair_id"] == pair_id]
    if row.empty:
        raise SystemExit(f"{pair_id} is not in pairs.csv")
    row = row.iloc[0].copy()
    column = f"{side}_text"
    if old not in row[column]:
        raise SystemExit(f"'{old}' was not found in {pair_id} {column}. Copy the exact words from the CSV.")
    row[column] = row[column].replace(old, new, 1)
    copies[pair_id] = copies.get(pair_id, 0) + 1
    row["pair_id"] = f"{pair_id}_m{copies[pair_id]}"     # p01_m1, p01_m2, ...
    row["label"], row["mismatch_type"] = "mismatch", mtype
    row["changed_side"], row["change_note"] = side, f"'{old}' -> '{new}'"
    planted.append(row)

all_pairs = pd.concat([originals, pd.DataFrame(planted)], ignore_index=True)
all_pairs.to_csv("data/pairs/all_pairs.csv", index=False, encoding="utf-8-sig")
print(all_pairs["label"].value_counts().to_string())
print("\nPlanted by type:\n" + all_pairs.loc[all_pairs.label == "mismatch", "mismatch_type"].value_counts().to_string())