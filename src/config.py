"""Shared paths, constants and display names. Every other module imports from here."""
from pathlib import Path

try:  # optional: read GEMINI_API_KEY from a git-ignored .env file
    from dotenv import load_dotenv
    load_dotenv(Path(__file__).resolve().parents[1] / ".env")
except ImportError:
    pass

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
CLEAN = ROOT / "data" / "clean"
LABELS_DIR = ROOT / "data" / "labels"
VALID = ROOT / "data" / "validation"
TABLES = ROOT / "outputs" / "tables"
CHARTS = ROOT / "outputs" / "charts"

GAMES = {"dog": "Dog Escape", "cat": "Cat Escape"}

# The fixed taxonomy used for labelling (order = display order)
TOPICS = ["ads", "difficulty_or_stuck", "bugs_or_crashes", "rewards_or_monetization",
          "companion_or_emotional", "art_or_gameplay", "other"]

# Plain-language names for charts and the one-pager
TOPIC_NAMES = {
    "ads": "Ads",
    "difficulty_or_stuck": "Difficulty / being stuck",
    "bugs_or_crashes": "Bugs and crashes",
    "rewards_or_monetization": "Rewards and purchases",
    "companion_or_emotional": "Cute and caring (the pet)",
    "art_or_gameplay": "Look, feel and gameplay",
    "other": "Other / too vague",
}

# Chosen in advance, so the analysis does not go fishing for a "significant" topic
KEY_TOPICS = ["companion_or_emotional", "ads"]

MIN_N = 100     # a period needs at least this many labelled reviews to be shown
N_BOOT = 1000   # bootstrap resamples for confidence intervals
SEED = 42
LABEL_VERSION = "v1"  # which prompt version's labels the analysis uses