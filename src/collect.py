"""Step 1: collect public reviews and cache them to data/raw/.
Re-running skips anything already cached (delete the CSV to refetch).
Only public review text is stored; reviewer names are deliberately not kept."""
import time

import pandas as pd
import requests
from google_play_scraper import Sort, reviews

from src.config import RAW

DELAY = 2.0  # seconds between requests, to be polite
PLAY_APPS = {"dog": "gg.sunday.dog.escape.puzzle", "cat": "gg.sunday.catescape"}
APPLE_APPS = {"dog": 6479165492, "cat": 1536578421}
APPLE_COUNTRIES = ["us", "gb", "de"]
PLAY_COUNTRY = "us"  # Play reviews come from one storefront only (a documented limitation)


def collect_play(game: str) -> pd.DataFrame:
    out = RAW / f"play_{game}.csv"
    if out.exists():
        return pd.read_csv(out)
    rows, token = [], None
    while True:
        batch, token = reviews(PLAY_APPS[game], lang="en", country=PLAY_COUNTRY,
                               sort=Sort.NEWEST, count=200, continuation_token=token)
        rows += batch
        print(f"  play/{game}: {len(rows)} reviews so far")
        if token is None or not batch:
            break
        time.sleep(DELAY)
    df = pd.DataFrame(rows)[["reviewId", "score", "at", "content", "reviewCreatedVersion", "appVersion"]]
    df = df.rename(columns={"reviewId": "review_id", "score": "rating", "at": "date",
                            "content": "text", "reviewCreatedVersion": "version"})
    df["app_version_at_fetch"] = df.pop("appVersion")  # NOT the version at review time
    df["store"], df["game"], df["country"] = "play", game, PLAY_COUNTRY
    df.to_csv(out, index=False)
    return df


def collect_apple(game: str, country: str) -> pd.DataFrame:
    out = RAW / f"apple_{game}_{country}.csv"
    if out.exists():
        return pd.read_csv(out)
    rows = []
    for page in range(1, 11):  # the RSS feed serves at most 10 pages
        url = (f"https://itunes.apple.com/{country}/rss/customerreviews/"
               f"page={page}/id={APPLE_APPS[game]}/sortby=mostrecent/json")
        r = requests.get(url, timeout=30, headers={"User-Agent": "review-analysis-portfolio"})
        if r.status_code != 200:
            print(f"  apple/{game}/{country}: HTTP {r.status_code} on page {page}, stopping")
            break
        entries = r.json().get("feed", {}).get("entry", [])
        if isinstance(entries, dict):  # a single entry comes back as a dict
            entries = [entries]
        entries = [e for e in entries if "im:rating" in e]  # first entry can be app metadata
        if not entries:
            break
        for e in entries:
            rows.append({
                "review_id": e["id"]["label"],
                "rating": int(e["im:rating"]["label"]),
                "date": e["updated"]["label"],
                "text": (e.get("title", {}).get("label", "") + ". "
                         + e.get("content", {}).get("label", "")).strip(". "),
                "version": e["im:version"]["label"],
            })
        print(f"  apple/{game}/{country}: {len(rows)} reviews so far")
        time.sleep(DELAY)
    df = pd.DataFrame(rows, columns=["review_id", "rating", "date", "text", "version"])
    df["store"], df["game"], df["country"] = "apple", game, country
    df.to_csv(out, index=False)  # written even if empty, so we don't refetch
    return df


def main():
    RAW.mkdir(parents=True, exist_ok=True)
    frames = []
    for game in ("dog", "cat"):
        frames.append(collect_play(game))
        for cc in APPLE_COUNTRIES:
            frames.append(collect_apple(game, cc))
    df = pd.concat(frames, ignore_index=True)
    print("\nRows per game / store / country:")
    print(df.groupby(["game", "store", "country"]).size())


if __name__ == "__main__":
    main()
