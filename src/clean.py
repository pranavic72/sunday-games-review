"""Step 2: clean raw reviews, build version groups, add analysis columns.

Output: data/clean/reviews_clean.csv and data/clean/version_groups.csv

Columns added for analysis:
  period  half-year of the review date, e.g. "2024-H2" (readable x-axis for charts)
  weight  inverse sampling weight. Cat Play was sampled (max SAMPLE_PER_GROUP reviews per
          version group went to labelling), so each labelled review stands for
          weight reviews. All other rows have weight 1. Use it for any pooled share.
"""
import re

import pandas as pd
from langdetect import DetectorFactory, LangDetectException, detect

from src.config import CLEAN, RAW

DetectorFactory.seed = 0  # reproducible language detection

TARGET_GROUPS = {"dog": 10, "cat": 14}  # Cat gets more, smaller groups so recent updates show
MIN_GROUP = 150                         # never fewer than this many Play reviews per group
SAMPLE_PER_GROUP = 400                  # Cat Play: max reviews labelled per version group


def load_raw() -> pd.DataFrame:
    frames = [pd.read_csv(p, dtype={"version": str}) for p in sorted(RAW.glob("*.csv"))]
    df = pd.concat(frames, ignore_index=True)
    df["date"] = pd.to_datetime(df["date"], format="mixed", utc=True)
    return df


def is_english(text: str) -> bool:
    """langdetect is unreliable on very short texts, so for <4 words we only check
    that the text is mostly Latin letters."""
    if len(text.split()) < 4:
        compact = re.sub(r"\s", "", text)
        return len(re.findall(r"[A-Za-z]", compact)) >= 0.8 * len(compact)
    try:
        return detect(text) == "en"
    except LangDetectException:
        return False


def clean_version(v):
    """'26.1.1 (261)' -> '26.1.1'; missing/unparseable -> None."""
    m = re.match(r"\s*(\d+(?:\.\d+)*)", str(v)) if pd.notna(v) else None
    return m.group(1) if m else None


def vkey(v: str) -> tuple:
    return tuple(int(x) for x in v.split("."))  # '13.0.12' -> (13, 0, 12)


def make_groups(play: pd.DataFrame, target: int) -> list:
    """Sort Play versions numerically, then merge neighbours until each group has enough
    reviews. Returns [(lo_key, hi_key, label), ...]."""
    counts = play.groupby("version_clean").size()
    ordered = sorted(counts.index, key=vkey)
    min_size = max(MIN_GROUP, len(play) // target)
    groups, current, n = [], [], 0
    for v in ordered:
        current.append(v)
        n += counts[v]
        if n >= min_size:
            groups.append(current)
            current, n = [], 0
    if current:  # a small leftover tail merges into the last group
        if groups:
            groups[-1] += current
        else:
            groups.append(current)
    return [(vkey(g[0]), vkey(g[-1]), f"G{i+1:02d} ({g[0]}-{g[-1]})") for i, g in enumerate(groups)]


def assign_group(v, groups):
    """Place any version (Apple ones too) into the group whose range contains it."""
    if pd.isna(v):
        return None
    k = vkey(v)
    for lo, hi, label in groups:
        if lo <= k <= hi:
            return label
    return None


def main():
    CLEAN.mkdir(parents=True, exist_ok=True)
    df = load_raw()
    funnel = [("raw", df)]

    # 1. dedupe: same review id, or identical text + rating + date
    df = df.drop_duplicates(["store", "game", "review_id"])
    df = df.drop_duplicates(["store", "game", "text", "rating", "date"])
    funnel.append(("deduped", df))

    # 2. drop empty text (also emoji/punctuation-only reviews: nothing to classify)
    df = df.copy()
    df["text"] = df["text"].fillna("").astype(str).str.replace(r"\s+", " ", regex=True).str.strip()
    df = df[df["text"].str.contains(r"[^\W_]", regex=True)]
    funnel.append(("non-empty text", df))

    # 3. keep English
    df = df[df["text"].map(is_english)]
    funnel.append(("english", df))

    # 4. versions: normalise, then group (groups are defined on Play, per game)
    df = df.copy()
    df["version_clean"] = df["version"].map(clean_version)
    df["version_group"] = None
    tables = []
    for game in ("dog", "cat"):
        in_game = df["game"] == game
        play = df[in_game & (df["store"] == "play") & df["version_clean"].notna()]
        groups = make_groups(play, TARGET_GROUPS[game])
        df.loc[in_game, "version_group"] = df.loc[in_game, "version_clean"].map(
            lambda v: assign_group(v, groups))
        g = df[in_game & df["version_group"].notna()]
        tab = (g.groupby(["version_group", "store"]).size().unstack(fill_value=0)
               .join(g[g.store == "play"].groupby("version_group")["date"]
                     .agg(first="min", median="median", last="max")))
        tab.insert(0, "game", game)
        tables.append(tab.reset_index())
    groups_df = pd.concat(tables, ignore_index=True)

    # 5. ids, which rows go to labelling (Cat Play is sampled per group), analysis columns
    df["uid"] = (df["store"] + "|" + df["game"] + "|" + df["country"] + "|"
                 + df["review_id"].astype(str))
    df["bucket"] = df["version_group"].fillna("no-version")
    df["to_label"] = True
    cat_play = (df["game"] == "cat") & (df["store"] == "play")
    keep = []
    for _, g in df[cat_play].groupby("bucket"):
        keep += g.sample(min(len(g), SAMPLE_PER_GROUP), random_state=42).index.tolist()
    df.loc[cat_play & ~df.index.isin(keep), "to_label"] = False

    grp = ["game", "store", "bucket"]
    total = df.groupby(grp)["uid"].transform("size")
    labelled = df.groupby(grp)["to_label"].transform("sum")
    df["weight"] = (total / labelled).where(df["to_label"])
    df["period"] = df["date"].dt.year.astype(str) + "-H" + (1 + (df["date"].dt.month > 6)).astype(str)

    df.to_csv(CLEAN / "reviews_clean.csv", index=False)
    groups_df.to_csv(CLEAN / "version_groups.csv", index=False)

    # ---- report ----
    print("Rows after each cleaning step:")
    print(pd.DataFrame({name: d.groupby(["game", "store"]).size() for name, d in funnel}))
    before, after = funnel[2][1], funnel[3][1]
    share = 1 - after.groupby(["game", "store"]).size() / before.groupby(["game", "store"]).size()
    print("\nShare dropped as non-English:\n", (share * 100).round(1).astype(str) + "%")
    print("\nReviews without a usable version:",
          df["version_clean"].isna().groupby([df["game"], df["store"]]).sum().to_dict())
    print("\nReviews to label:", df.groupby(["game", "store"])["to_label"].sum().to_dict())
    print("\nVersion groups:")
    print(groups_df.to_string(index=False))


if __name__ == "__main__":
    main()
