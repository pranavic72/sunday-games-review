# What do players write about in Dog Escape and Cat Escape?

A small, reproducible analysis of **public app store reviews** for two mobile games, *Dog Escape* and *Cat Escape* (Sunday GmbH). It asks whether players talk mostly about the **companion** side of the games (the pet, bonding, caring) or about **ads and difficulty**, and whether that mix and the average rating change over time.

> Independent portfolio project. Not affiliated with or endorsed by Sunday GmbH. It uses public review text only: no internal data, no logins, and no reviewer names are stored.

## Key findings

All numbers come from about 7,900 English reviews labelled with an LLM and checked by hand (see [Validation](#validation)). Findings are *associations*, not causes.

- **Most reviews are short praise.** 43% of Dog Escape and 60% of Cat Escape reviews name no specific topic ("fun game", "love it").
- **Where a topic is named,** look, feel and gameplay come first (Dog 31%, Cat 25%), then the pet (about 20% / 13%) and ads (17% / 7%). The pet share is probably **overstated** (the model over-tags it, see below).
- **Ads mentions rose over time** in both games. In Dog Escape they went from 4.6% to 16.3% of reviews between H2 2024 and H1 2025, while the average rating moved from 4.34 to 3.99 (Mann-Whitney p = 0.0006, small effect; two-proportion z-test on the ads share p < 0.001). This was the biggest visible shift among 51 comparisons, so read the p-values as indicative.
- **Dog vs Cat:** Dog reviews mention ads and rewards more often, and the average rating is slightly lower (3.98 vs 4.12).

## Pipeline

| Step | Command (run from the project root) | Output |
|---|---|---|
| 1. Collect | `python -m src.collect` | `data/raw/*.csv` |
| 2. Clean | `python -m src.clean` | `data/clean/reviews_clean.csv`, `version_groups.csv` |
| 3. Label (Gemini, fixed 7-topic list) | `python -m src.classify` (`--test` labels 25 reviews as a dry run) | `data/labels/labels.jsonl` |
| 4. Validate by hand | `python -m src.validate make-sample`, fill in the file, then `python -m src.validate score` | `outputs/validation_summary.json`, `outputs/tables/validation_by_topic.csv` |
| 5. Analyse | `python -m src.analyze` | `outputs/tables/*.csv` |
| 5b. Test the biggest shift | `python -m src.shift_test` | `outputs/tables/biggest_shift_test.csv` |
| 6. Charts | `python -m src.plots` | `outputs/charts/*.png` |

Everything is cached to disk, so reruns are cheap and safe to interrupt. Labelling resumes where it stopped.

## Repository structure

```
.
├── src/
│   ├── config.py        # paths, topic list, constants (every module imports from here)
│   ├── collect.py       # Google Play (google-play-scraper) and Apple RSS feed (US, GB, DE)
│   ├── clean.py         # dedupe, English filter, version groups, half-year periods, sampling weights
│   ├── classify.py      # LLM labelling with a fixed taxonomy, JSON output, cached
│   ├── validate.py      # blind 100-review hand check; agreement, precision, recall, kappa
│   ├── analyze.py       # weighted topic shares and ratings with bootstrap 95% intervals
│   ├── shift_test.py    # Mann-Whitney and z-test on the biggest shift
│   └── plots.py         # charts
├── notebooks/
│   └── walkthrough.ipynb  # reads the outputs and walks through the results
├── outputs/
│   ├── tables/          # aggregates only (safe to publish)
│   └── charts/
├── data/                # raw, clean, labels, validation (git-ignored, not published)
├── requirements.txt
├── .env.example         # copy to .env and add your own API key
└── README.md
```

## Setup

Tested with Python 3.13 on Windows. On other systems, adjust the activation command.

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

Step 3 needs a Gemini API key (the free tier is enough). Get one from Google AI Studio, then either copy `.env.example` to `.env` and fill it in, or set it for the current terminal:

```powershell
$env:GEMINI_API_KEY = "your-key-here"
```

Never commit your key. `.env` is git-ignored. Free-tier limits and model names change, so the model can be overridden with the `GEMINI_MODEL` environment variable.

## Method

**1. Collection.** Google Play reviews (US storefront, English) come from `google-play-scraper`. App Store reviews come from Apple's public customer-reviews RSS feed for the US, GB and DE. Requests are spaced out politely and raw results are cached. Only review text, rating, date and app version are kept.

**2. Cleaning.** Remove duplicates, empty and emoji-only reviews, and non-English reviews (about 12% of reviews, similar across stores; language is detected with `langdetect`). Version strings are normalised and merged into groups so each has enough reviews (at least 150 on Play). Reviews are also assigned to **half-year periods** by review date, which is what the charts use because the version a review was written on is only approximate.

**3. Topic labelling.** Each review can carry several of seven fixed topics: `ads`, `difficulty_or_stuck`, `bugs_or_crashes`, `rewards_or_monetization`, `companion_or_emotional`, `art_or_gameplay`, `other`. An LLM labels reviews in batches of 25 with a strict JSON schema, temperature 0 and cached results. The star rating is not shown to the model. Cat Escape on Google Play has about 18,500 English reviews, so at most 400 per version group were labelled; shares are **weighted back** to the full population.

**4. Validation.** I labelled a blind random sample of 100 reviews by hand (the model's labels hidden), then compared.

**5. Analysis.** Weighted topic shares and mean ratings per half-year with bootstrap 95% intervals (1,000 resamples). Periods with fewer than 100 labelled reviews are hidden. The two key topics (ads, the pet) were fixed in advance. For the biggest consecutive shift, a Mann-Whitney U test (ratings) and a two-proportion z-test (topic share) are run. Wording is deliberately cautious: "associated with", never "caused by".

## Validation

100 reviews, labelled by hand, compared with the model. Exact match on the full label set: 65%.

| Topic | Human count | Model count | Agreement | Precision | Recall | Cohen's kappa |
|---|---|---|---|---|---|---|
| ads | 13 | 15 | 98% | 87% | 100% | 0.92 |
| bugs_or_crashes | 3 | 4 | 99% | 75% | 100% | 0.85 |
| other | 62 | 50 | 84% | 96% | 77% | 0.68 |
| companion_or_emotional | 12 | 17 | 91% | 59% | 83% | 0.64 |
| art_or_gameplay | 24 | 23 | 85% | 70% | 67% | 0.58 |
| rewards_or_monetization | 3 | 10 | 93% | 30% | 100% | 0.44 |
| difficulty_or_stuck | 0 | 9 | 91% | 0% | n/a | n/a |

What this means: the **ads** label is reliable; the **pet** label (`companion_or_emotional`) over-tags generic praise, so its share is probably too high; rewards and difficulty are over-tagged too, and the sample had no difficulty positives. With only 100 reviews these estimates are noisy. Findings built on the ads label are the most robust.

## Limitations

- Public data only, no internal metrics (installs, retention, ad impressions, updates).
- Reviewers are a self-selected group of players, not all players.
- English only, one Google Play storefront; Apple's feed returns only recent reviews.
- The app version a review was written on is approximate (people review long after updating), so periods use review dates.
- Topic labels come from an LLM and are only as good as the hand check above; the pet topic is probably overstated.
- The Dog shift was picked after looking at 51 comparisons. Updates overlap with seasons, campaigns and store featuring, so it cannot be attributed to any one change.

## Reproducing and privacy

Raw and derived review data is **not** included in this repository (`data/` is git-ignored). Running the pipeline downloads the current public reviews, so numbers will differ slightly from those above as new reviews arrive. Only aggregates and charts are committed.

## Possible next steps

- Tighten the definitions of the pet, rewards and difficulty topics, relabel, and re-validate on a fresh blind sample.
- Add a simple supervised baseline (TF-IDF with logistic regression) checked against the hand labels.
- Reproduce the main tables in SQL (for example DuckDB) as a cross-check.

## Licence

MIT 