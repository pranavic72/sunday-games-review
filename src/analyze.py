"""Step 5: topic shares, ratings and differences with bootstrap 95% confidence intervals.

Every share is WEIGHTED (see `weight` in clean.py), because Cat Play was sampled for labelling.
Writes plain CSV tables to outputs/tables/. Wording rule for anything written from these
numbers: "associated with", never "caused by".
"""
import json

import numpy as np
import pandas as pd

from src.config import CLEAN, GAMES, KEY_TOPICS, LABELS_DIR, LABEL_VERSION, MIN_N, N_BOOT, SEED, TABLES, TOPICS
COLS = TOPICS + ["rating"]  # rating is handled as one more weighted column


def load() -> pd.DataFrame:
    """Labelled reviews (one row each) with one boolean column per topic."""
    df = pd.read_csv(CLEAN / "reviews_clean.csv", dtype={"version": str})
    df["date"] = pd.to_datetime(df["date"], format="mixed", utc=True)
    lab = pd.DataFrame([json.loads(l) for l in open(LABELS_DIR / f"labels_{LABEL_VERSION}.jsonl", encoding="utf-8")])    
    df = df[df["to_label"]].merge(lab.drop_duplicates("uid"), on="uid", how="left")
    assert df["labels"].notna().all(), "some reviews are unlabelled: run python -m src.classify"
    for t in TOPICS:
        df[t] = df["labels"].map(lambda x: t in x)
    return df


def _matrix(sub: pd.DataFrame):
    return sub[COLS].to_numpy(dtype=float), sub["weight"].to_numpy(dtype=float)


def _wmean(X, w):
    return (X * w[:, None]).sum(0) / w.sum()


def _boot(X, w, rng) -> np.ndarray:
    """Bootstrap distribution of the weighted means: shape (N_BOOT, len(COLS))."""
    n = len(w)
    out = np.empty((N_BOOT, X.shape[1]))
    for b in range(N_BOOT):
        i = rng.integers(0, n, n)
        out[b] = _wmean(X[i], w[i])
    return out


def _ci(dist):
    return np.percentile(dist, [2.5, 97.5], axis=0)


def _long(point, lo, hi, n, **keys):
    rows = []
    for j, c in enumerate(COLS):
        scale = 1 if c == "rating" else 100  # shares as %, rating as stars
        rows.append({**keys, "measure": c, "value": point[j] * scale,
                     "ci_lo": lo[j] * scale, "ci_hi": hi[j] * scale, "n": n})
    return rows


def run(df: pd.DataFrame | None = None):
    df = load() if df is None else df
    TABLES.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(SEED)

    overall, by_period, dists = [], [], {}
    for game in GAMES:
        g = df[df["game"] == game]
        X, w = _matrix(g)
        d = _boot(X, w, rng)
        lo, hi = _ci(d)
        overall += _long(_wmean(X, w), lo, hi, len(g), game=game)
        dists[(game, "ALL")] = d
        for period, p in g.groupby("period"):
            if len(p) < MIN_N:
                continue
            Xp, wp = _matrix(p)
            dp = _boot(Xp, wp, rng)
            lo, hi = _ci(dp)
            by_period += _long(_wmean(Xp, wp), lo, hi, len(p), game=game, period=period)
            dists[(game, period)] = dp
    pd.DataFrame(overall).to_csv(TABLES / "overall_by_game.csv", index=False)
    bp = pd.DataFrame(by_period)
    bp.to_csv(TABLES / "by_period.csv", index=False)

    # Dog minus Cat, same topics
    diff = []
    dd, dc = dists[("dog", "ALL")], dists[("cat", "ALL")]
    delta = (dd - dc)
    lo, hi = _ci(delta)
    point = _wmean(*_matrix(df[df.game == "dog"])) - _wmean(*_matrix(df[df.game == "cat"]))
    for j, c in enumerate(COLS):
        s = 1 if c == "rating" else 100
        diff.append({"measure": c, "dog_minus_cat": point[j] * s, "ci_lo": lo[j] * s, "ci_hi": hi[j] * s,
                     "clear_difference": bool(lo[j] > 0 or hi[j] < 0)})
    pd.DataFrame(diff).to_csv(TABLES / "dog_vs_cat.csv", index=False)

    # Change between consecutive periods, for the pre-chosen key topics (and rating) only
    ch = []
    for game in GAMES:
        periods = sorted(p for (g, p) in dists if g == game and p != "ALL")
        for a, b in zip(periods[:-1], periods[1:]):
            delta = dists[(game, b)] - dists[(game, a)]
            lo, hi = _ci(delta)
            pa = bp[(bp.game == game) & (bp.period == a)].set_index("measure")["value"]
            pb = bp[(bp.game == game) & (bp.period == b)].set_index("measure")["value"]
            for m in KEY_TOPICS + ["rating"]:
                j = COLS.index(m)
                s = 1 if m == "rating" else 100
                ch.append({"game": game, "measure": m, "from": a, "to": b,
                           "change": pb[m] - pa[m], "ci_lo": lo[j] * s, "ci_hi": hi[j] * s,
                           "clear_change": bool(lo[j] > 0 or hi[j] < 0)})
    ch = pd.DataFrame(ch)
    ch["n_comparisons"] = len(ch)  # how many comparisons were looked at (multiple-testing caveat)
    ch.to_csv(TABLES / "period_changes.csv", index=False)

    # Short readable summary
    print("Weighted topic share, % of reviews (95% CI):")
    ov = pd.DataFrame(overall)
    for game in GAMES:
        print(f"\n{GAMES[game]}  (n={int(ov[ov.game == game].n.iloc[0])} labelled reviews)")
        for _, r in ov[ov.game == game].iterrows():
            print(f"  {r.measure:<26}{r.value:6.1f}   [{r.ci_lo:.1f}, {r.ci_hi:.1f}]")
    print(f"\n{len(ch)} period-to-period comparisons made for key topics + rating; "
          f"{int(ch.clear_change.sum())} have a CI that excludes zero "
          f"(expect a few by chance alone).")


if __name__ == "__main__":
    run()
