"""Step 3: label reviews with Gemini using a fixed taxonomy. Results are cached to disk,
so a crash or a rerun resumes where it stopped.

    python -m src.classify          # label everything not yet labelled
    python -m src.classify --test   # label 25 random reviews and print them (no cache write)
"""
import argparse
import json
import os
import time

import pandas as pd

from src.config import CLEAN, LABELS_DIR, LABEL_VERSION, TOPICS

MODEL = os.environ.get("GEMINI_MODEL", "gemini-3.5-flash-lite")
BATCH, DELAY = 25, 5  # reviews per call, seconds between calls
CACHE = LABELS_DIR / f"labels_{LABEL_VERSION}.jsonl"

SYSTEM = """You classify short app store reviews of mobile pet games (virtual pet and puzzle
games). For each review, assign every topic that the review clearly mentions,
from this FIXED list:

- ads: advertisements, too many or intrusive ads, ad frequency, ad-free requests,
  watching an ad to get a reward
- difficulty_or_stuck: levels too hard or too easy, being stuck, unclear goals,
  needing hints, puzzle logic complaints
- rewards_or_monetization: rewards, coins, lives/energy, in-app purchases,
  prices, paywalls, subscriptions, progression pacing tied to payments
- companion_or_emotional: the pet itself; cute, love my dog/cat, bonding, caring
  for or feeding the pet, emotional attachment, comfort or relaxation from the pet
- art_or_gameplay: graphics, animation, music, general fun or gameplay feel,
  variety, controls
- other: anything else, or too vague to place ("good", "ok", "nice game")

Rules:
1. A review can have several labels. Use only labels the text supports.
2. Judge topics, not sentiment: a complaint and a compliment about ads are both "ads".
3. If nothing specific is said, use ["other"]. Never combine "other" with other labels.
4. Use only the label names above, spelled exactly.
5. Return JSON only, one object per input review, keeping the same ids."""

SCHEMA = {"type": "ARRAY", "items": {"type": "OBJECT", "properties": {
    "id": {"type": "INTEGER"},
    "labels": {"type": "ARRAY", "items": {"type": "STRING", "enum": TOPICS}}},
    "required": ["id", "labels"]}}

_client = None


def client():
    """Created on first use, so importing this module never needs an API key."""
    global _client
    if _client is None:
        from google import genai
        _client = genai.Client()  # reads GEMINI_API_KEY from the environment
    return _client


def done_uids() -> set:
    if not CACHE.exists():
        return set()
    return {json.loads(line)["uid"] for line in CACHE.open(encoding="utf-8")}


def label_batch(texts: list) -> dict:
    from google.genai import types
    payload = [{"id": i + 1, "text": t[:500]} for i, t in enumerate(texts)]
    for _ in range(5):
        try:
            resp = client().models.generate_content(
                model=MODEL, contents=json.dumps(payload, ensure_ascii=False),
                config=types.GenerateContentConfig(
                    system_instruction=SYSTEM, temperature=0,
                    response_mime_type="application/json", response_schema=SCHEMA))
            out = {r["id"]: r["labels"] for r in json.loads(resp.text)}
            if set(out) == set(range(1, len(texts) + 1)):
                return out
            print("  id mismatch, retrying")
        except Exception as e:
            msg = str(e)
            if any(s in msg for s in ("404", "401", "403", "API key")):
                raise  # model gone or key problem: retrying will not help
            print(f"  error ({e.__class__.__name__}: {msg[:150]}), waiting 60s")
            time.sleep(60)
    raise RuntimeError("batch failed after 5 attempts; rerun to resume")


def main(test: bool = False):
    df = pd.read_csv(CLEAN / "reviews_clean.csv", dtype={"version": str})
    if test:
        sample = df[df["to_label"]].sample(25, random_state=1)
        labels = label_batch(sample["text"].tolist())
        for i, (_, row) in enumerate(sample.iterrows(), start=1):
            print(f"[{i}] {row['game']}/{row['store']} rating {row['rating']}")
            print(f"    {row['text'][:200]}\n    -> {labels[i]}\n")
        return
    CACHE.parent.mkdir(parents=True, exist_ok=True)
    todo = df[df["to_label"] & ~df["uid"].isin(done_uids())]
    print(f"{len(todo)} reviews to label ({int(df['to_label'].sum())} total)")
    for start in range(0, len(todo), BATCH):
        chunk = todo.iloc[start:start + BATCH]
        out = label_batch(chunk["text"].tolist())
        with CACHE.open("a", encoding="utf-8") as f:  # append per batch: a crash loses nothing
            for i, uid in enumerate(chunk["uid"], start=1):
                f.write(json.dumps({"uid": uid, "labels": out[i]}) + "\n")
        print(f"  {start + len(chunk)}/{len(todo)}")
        time.sleep(DELAY)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--test", action="store_true", help="label 25 reviews, print, do not cache")
    main(test=ap.parse_args().test)
