"""Test the biggest visible shift: the largest change in a key-topic share between two consecutive periods.
Ratings: Mann-Whitney U. Topic share: two-proportion z-test. Run: python -m src.shift_test
Note: the shift is picked after looking at every comparison in period_changes.csv, so read p-values as indicative."""
import numpy as np
import pandas as pd
from scipy.stats import mannwhitneyu, norm

from src.analyze import load
from src.config import KEY_TOPICS, TABLES


def ztest(x1, n1, x2, n2):
    """Two-proportion z-test (pooled). Returns the two shares, z and the two-sided p-value."""
    p1, p2, p = x1 / n1, x2 / n2, (x1 + x2) / (n1 + n2)
    z = (p2 - p1) / np.sqrt(p * (1 - p) * (1 / n1 + 1 / n2))
    return p1, p2, z, 2 * (1 - norm.cdf(abs(z)))


def main():
    ch = pd.read_csv(TABLES / "period_changes.csv")
    n_all = len(ch)  # every period-to-period comparison that was looked at
    ch = ch[ch["measure"].isin(KEY_TOPICS)]
    top = ch.loc[ch["change"].abs().idxmax()]
    df = load()
    g = df[df["game"] == top["game"]]
    a, b = g[g["period"] == top["from"]], g[g["period"] == top["to"]]
    topic = top["measure"]

    u = mannwhitneyu(a["rating"], b["rating"], alternative="two-sided")
    p1, p2, z, pz = ztest(int(a[topic].sum()), len(a), int(b[topic].sum()), len(b))
    row = {"game": top["game"], "topic": topic, "from": top["from"], "to": top["to"],
           "n_from": len(a), "n_to": len(b),
           "rating_from": round(a["rating"].mean(), 2), "rating_to": round(b["rating"].mean(), 2),
           "mannwhitney_p": u.pvalue, "topic_share_from": round(p1 * 100, 1),
           "topic_share_to": round(p2 * 100, 1), "z": round(z, 2), "ztest_p": pz,
           "comparisons_looked_at": n_all}
    pd.DataFrame([row]).to_csv(TABLES / "biggest_shift_test.csv", index=False)
    print(pd.Series(row).to_string())
    if g["weight"].nunique() > 1:
        print("\nNote: this game's reviews carry sampling weights; the z-test here is unweighted and approximate.")


if __name__ == "__main__":
    main()