"""Step 6: charts for a non-technical reader. Reads the tables written by analyze.py.

Design rules: one idea per chart, plain-language labels, one highlight colour for the pet/companion
topic, grey for the rest, direct labels instead of legends, shaded bands for uncertainty.
Charts are marked PROVISIONAL until outputs/validation_summary.json exists (i.e. until you
have validated the labels by hand with src/validate.py).
"""
import matplotlib.pyplot as plt
import pandas as pd

from src.config import CHARTS, GAMES, TABLES, TOPIC_NAMES

HILITE, SECOND, GREY, INK = "#E07A1F", "#3E6C9E", "#B9BEC6", "#2B2F36"
plt.rcParams.update({"font.size": 12, "axes.edgecolor": GREY, "axes.labelcolor": INK,
                     "text.color": INK, "xtick.color": INK, "ytick.color": INK,
                     "axes.spines.top": False, "axes.spines.right": False})


def _footer(fig, note):
    validated = (TABLES.parent / "validation_summary.json").exists()
    txt = note if validated else "PROVISIONAL: topic labels not yet checked by hand.  " + note
    fig.text(0.01, 0.005, txt, fontsize=9, color="#8A8F98" if validated else "#B00020", va="bottom")


def chart_topics():
    ov = pd.read_csv(TABLES / "overall_by_game.csv")
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.6), sharex=True)
    for ax, game in zip(axes, GAMES):
        d = ov[(ov.game == game) & (~ov.measure.isin(["other", "rating"]))].sort_values("value")
        colors = [HILITE if m == "companion_or_emotional" else GREY for m in d.measure]
        ax.barh([TOPIC_NAMES[m] for m in d.measure], d.value, color=colors, height=0.65)
        for y, v in enumerate(d.value):
            ax.text(v + 0.5, y, f"{v:.0f}%", va="center", fontsize=11)
        vague = ov[(ov.game == game) & (ov.measure == "other")].value.iloc[0]
        ax.set_title(f"{GAMES[game]}", loc="left", fontweight="bold")
        ax.text(0, -0.44, f"{vague:.0f}% of reviews were too vague to place (\"fun game\")",
                transform=ax.transAxes, fontsize=9, color="#6B7078")
        ax.set_xlabel("% of reviews that mention the topic")
        ax.set_xlim(0, 40)
    fig.suptitle("What players write about", x=0.01, ha="left", fontsize=15, fontweight="bold")
    fig.tight_layout(rect=(0, 0.06, 1, 0.95))
    _footer(fig, "Public Google Play and App Store reviews, English. A review can mention several topics.")
    fig.savefig(CHARTS / "1_what_players_write_about.png", dpi=200)
    plt.close(fig)


def _label(period):  # "2024-H2" -> "2024 H2"
    return period.replace("-", " ")


def _time_panels(measures, colors, names, ylabel, title, fname, pct=True, ylim=None):
    bp = pd.read_csv(TABLES / "by_period.csv")
    games = list(GAMES)
    widths = [bp[bp.game == g].period.nunique() for g in games]
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.6), sharey=True, gridspec_kw={"width_ratios": widths})
    for ax, game in zip(axes, games):
        for m, c in zip(measures, colors):
            d = bp[(bp.game == game) & (bp.measure == m)].sort_values("period")
            x = range(len(d))
            ax.plot(x, d.value, color=c, lw=2.5, marker="o", ms=5)
            ax.fill_between(x, d.ci_lo, d.ci_hi, color=c, alpha=0.15, lw=0)
            ax.text(len(d) - 1 + 0.15, d.value.iloc[-1], names[m], color=c, fontsize=11,
                    va="center", fontweight="bold")
        periods = sorted(bp[bp.game == game].period.unique())
        ax.set_xticks(range(len(periods)))
        ax.set_xticklabels([_label(p) for p in periods], rotation=45, ha="right", fontsize=10)
        ax.set_xlim(-0.3, len(periods) + 1.8)
        ax.set_title(GAMES[game], loc="left", fontweight="bold")
        if ylim:
            ax.set_ylim(*ylim)
    axes[0].set_ylabel(ylabel)
    fig.suptitle(title, x=0.01, ha="left", fontsize=15, fontweight="bold")
    fig.tight_layout(rect=(0, 0.04, 1, 0.95))
    _footer(fig, "Shaded band = range we are reasonably confident about. Half-years with fewer than 100 reviews are hidden.")
    fig.savefig(CHARTS / fname, dpi=200)
    plt.close(fig)


def chart_over_time():
    names = {"companion_or_emotional": "Cute and caring", "ads": "Ads"}
    _time_panels(["companion_or_emotional", "ads"], [HILITE, SECOND], names,
                 "% of reviews that mention it", "How the mix changed over time",
                 "2_topics_over_time.png", ylim=(0, 40))


def chart_rating():
    _time_panels(["rating"], [INK], {"rating": "Average rating"}, "average star rating",
                 "Average star rating over time", "3_rating_over_time.png", ylim=(3, 5))


def main():
    CHARTS.mkdir(parents=True, exist_ok=True)
    chart_topics()
    chart_over_time()
    chart_rating()
    print("charts written to", CHARTS)


if __name__ == "__main__":
    main()
