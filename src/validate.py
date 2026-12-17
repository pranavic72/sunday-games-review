"""Step 4: check the model's labels against YOUR OWN hand labels.

    python -m src.validate make-sample          # 100 reviews, text only, model labels hidden
    (fill in the my_labels column of data/validation/blind_sample.csv)
    python -m src.validate score                # agreement table + outputs/validation_summary.json

    python -m src.validate make-companion-check # optional: 40 model-tagged "companion" reviews
    (fill in the is_companion column with y or n)
    python -m src.validate score                # also reports companion precision per game

Label codes: ads, diff, bugs, rewards, companion, art, other  (comma-separated).
Write `other` yourself when nothing fits. A blank row counts as "not done yet".
Do NOT let an AI draft the labels: agreement with a draft it wrote is circular.
"""
import argparse
import json

import numpy as np
import pandas as pd
from sklearn.metrics import cohen_kappa_score

from src.analyze import load
from src.config import GAMES, LABEL_VERSION, TABLES, TOPICS, VALID

CODES = {"ads": "ads", "diff": "difficulty_or_stuck", "bugs": "bugs_or_crashes",
         "rewards": "rewards_or_monetization", "companion": "companion_or_emotional",
         "art": "art_or_gameplay", "other": "other"}
SAMPLE, KEY = VALID / f"blind_sample_{LABEL_VERSION}.csv", VALID / f"_model_labels_{LABEL_VERSION}.csv"
COMP, COMP_KEY = VALID / f"companion_check_{LABEL_VERSION}.csv", VALID / f"_companion_key_{LABEL_VERSION}.csv"

SUMMARY = TABLES.parent / "validation_summary.json"


def make_sample(per_game: int = 50, seed: int = 202):
    if SAMPLE.exists():
        return print(f"{SAMPLE.name} already exists, not overwriting (your labels are safe)")
    VALID.mkdir(parents=True, exist_ok=True)
    df = load()
    old = VALID / "_model_labels_v1.csv"
    if old.exists():
        df = df[~df["uid"].isin(pd.read_csv(old)["uid"])]
    s = (df.groupby("game", group_keys=False).sample(per_game, random_state=seed)
           .sample(frac=1, random_state=seed).reset_index(drop=True))
    s["id"] = s.index + 1
    out = s[["id", "text"]].copy()
    out["text"] = out["text"].str[:500]  # the model saw at most 500 characters
    out["my_labels"] = ""
    out.to_csv(SAMPLE, index=False)
    s[["id", "uid", "game"] + TOPICS].to_csv(KEY, index=False)
    print(f"wrote {SAMPLE} ({len(s)} rows). Fill my_labels, using: {', '.join(CODES)}")
    print(f"Do not open {KEY.name} until you are done.")


def make_companion_check(per_game: int = 20, seed: int = 11):
    if COMP.exists():
        return print(f"{COMP.name} already exists, not overwriting")
    df = load()
    c = df[df["companion_or_emotional"]]
    s = (c.groupby("game", group_keys=False).sample(per_game, random_state=seed)
          .sample(frac=1, random_state=seed).reset_index(drop=True))
    s["id"] = s.index + 1
    out = s[["id", "text"]].copy()
    out["text"] = out["text"].str[:500]
    out["is_companion"] = ""
    out.to_csv(COMP, index=False)
    s[["id", "uid", "game"]].to_csv(COMP_KEY, index=False)
    print(f"wrote {COMP} ({len(s)} rows). y = about bonding with / caring for / feeling "
          "toward the pet; n = only an animal word, hearts or general praise")


def _human_sets(col: pd.Series) -> pd.DataFrame:
    blank = (col.str.strip() == "").sum()
    if blank:
        raise SystemExit(f"{blank} of {len(col)} rows are still blank. Write `other` explicitly where nothing fits.")
    parsed = col.map(lambda s: [x.strip().lower() for x in s.split(",") if x.strip()])
    bad = {x for xs in parsed for x in xs} - set(CODES)
    if bad:
        raise SystemExit(f"unknown label codes {bad}; use: {list(CODES)}")
    return pd.DataFrame({t: parsed.map(lambda xs, t=t: t in {CODES[x] for x in xs}) for t in TOPICS})


def score():
    if not SAMPLE.exists():
        raise SystemExit("run `python -m src.validate make-sample` first")
    mine = pd.read_csv(SAMPLE, dtype=str, keep_default_na=False)
    key = pd.read_csv(KEY)
    h = _human_sets(mine["my_labels"])
    h["id"] = mine["id"].astype(int)
    v = key.merge(h, on="id", suffixes=("_model", "_human"))
    rows = []
    for t in TOPICS:
        a, b = v[t + "_human"], v[t + "_model"]
        tp = int((a & b).sum())
        rows.append({"topic": t, "n_human": int(a.sum()), "n_model": int(b.sum()),
                     "agreement_%": round((a == b).mean() * 100, 1),
                     "precision_%": round(100 * tp / b.sum(), 1) if b.sum() else np.nan,
                     "recall_%": round(100 * tp / a.sum(), 1) if a.sum() else np.nan,
                     "kappa": round(cohen_kappa_score(a, b), 2) if a.nunique() > 1 and b.nunique() > 1 else np.nan})
    table = pd.DataFrame(rows)
    exact = float((v[[t + "_human" for t in TOPICS]].to_numpy()
                   == v[[t + "_model" for t in TOPICS]].to_numpy()).all(axis=1).mean())
    TABLES.mkdir(parents=True, exist_ok=True)
    table.to_csv(TABLES / "validation_by_topic.csv", index=False)
    print(table.to_string(index=False))
    print(f"\nexact match on the full label set: {exact:.0%}  (n={len(v)})")

    summary = {"done": True, "n": int(len(v)), "exact_match": round(exact, 3),
               "kappa_by_topic": dict(zip(table.topic, table.kappa))}
    if COMP.exists():
        c = pd.read_csv(COMP, dtype=str, keep_default_na=False)
        if (c["is_companion"].str.strip() != "").all():
            ck = pd.read_csv(COMP_KEY).merge(c[["id", "is_companion"]].assign(id=lambda d: d.id.astype(int)), on="id")
            prec = ck.assign(y=ck.is_companion.str.lower().eq("y")).groupby("game")["y"].mean()
            summary["companion_precision"] = {GAMES[g]: round(float(p), 2) for g, p in prec.items()}
            print("\ncompanion precision (share of model-tagged reviews you agree with):",
                  summary["companion_precision"])
    SUMMARY.write_text(json.dumps(summary, indent=2))
    print(f"\nwrote {SUMMARY}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("command", choices=["make-sample", "make-companion-check", "score"])
    cmd = ap.parse_args().command
    {"make-sample": make_sample, "make-companion-check": make_companion_check, "score": score}[cmd]()
