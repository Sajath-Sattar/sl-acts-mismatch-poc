"""Script 05: score Method A and Method C against the known answers, on the same pairs.
Input : data/pairs/all_pairs.csv (the answers), results/method_a.csv, results/method_c.csv
Output: results/scores_summary.csv (one row per method)
        results/scores_by_type.csv (caught per mismatch type)
        results/scores_per_pair.csv (every pair, both methods side by side)"""
from pathlib import Path
import pandas as pd

truth = pd.read_csv("data/pairs/all_pairs.csv", encoding="utf-8-sig", dtype=str).fillna("")
truth = truth[["pair_id", "label", "mismatch_type"]]

METHODS = {"Method A (rules)": "results/method_a.csv", "Method C (Gemini)": "results/method_c.csv"}
summary, by_type, per_pair = [], [], truth.copy()

for name, path in METHODS.items():
    if not Path(path).exists():
        print(f"{name}: {path} not found, skipping")
        continue
    pred = pd.read_csv(path, encoding="utf-8-sig", dtype=str).fillna("")[["pair_id", "flag", "predicted_type"]]
    df = truth.merge(pred, on="pair_id", how="left")
    if df["flag"].isna().any():
        print(f"{name}: some pairs have no answer -> {list(df.loc[df.flag.isna(), 'pair_id'])}")
        df["flag"] = df["flag"].fillna("match")

    real = df["label"] == "mismatch"
    flagged = df["flag"] == "mismatch"
    tp = int((real & flagged).sum())        # real change, flagged      (caught)
    fn = int((real & ~flagged).sum())       # real change, not flagged  (missed)
    fp = int((~real & flagged).sum())       # no change, flagged        (false alarm)
    tn = int((~real & ~flagged).sum())      # no change, not flagged    (correct)
    right_type = int((real & flagged & (df["predicted_type"] == df["mismatch_type"])).sum())

    summary.append({
        "method": name,
        "caught": f"{tp} of {tp + fn}",
        "missed": fn,
        "false_alarms": f"{fp} of {fp + tn}",
        "right_type": f"{right_type} of {tp}",
        "precision": round(tp / (tp + fp), 2) if tp + fp else "",   # of the flags, how many were real
        "recall": round(tp / (tp + fn), 2) if tp + fn else "",      # of the real changes, how many caught
    })
    for mtype, group in df[real].groupby("mismatch_type"):
        by_type.append({"method": name, "type": mtype,
                        "caught": f"{int((group.flag == 'mismatch').sum())} of {len(group)}"})
    short = name.split(" ")[1]                                      # "A" or "C"
    per_pair[f"{short}_flag"] = df["flag"].values
    per_pair[f"{short}_type"] = df["predicted_type"].values

summary = pd.DataFrame(summary)
by_type = pd.DataFrame(by_type).pivot(index="type", columns="method", values="caught")
summary.to_csv("results/scores_summary.csv", index=False, encoding="utf-8-sig")
by_type.to_csv("results/scores_by_type.csv", encoding="utf-8-sig")
per_pair.to_csv("results/scores_per_pair.csv", index=False, encoding="utf-8-sig")

print("\nOVERALL")
print(summary.to_string(index=False))
print("\nCAUGHT BY TYPE")
print(by_type.to_string())
print(f"\nPairs: {len(truth)} ({(truth.label == 'match').sum()} matching, {(truth.label == 'mismatch').sum()} planted)")
print("Small sample: read these as counts, not reliable percentages.")
print("\nSaved results/scores_summary.csv, scores_by_type.csv, scores_per_pair.csv")
