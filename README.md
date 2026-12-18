# 🐶🐱 What do players write about in Dog Escape and Cat Escape?

> A small side project that reads thousands of public app store reviews and asks one simple question:
> **do players talk about the cute pet, or about ads and difficulty?**

*Independent portfolio project. Not affiliated with or endorsed by Sunday GmbH. It uses public review text only: no internal data, no logins, no reviewer names.*

---

## ⚡ The short version

| | |
|---|---|
| 📝 **Reviews read** | about 7,900 English reviews (2,367 Dog, 5,491 Cat) |
| 🏷️ **Topics tracked** | 7 (ads, difficulty, bugs, rewards, the pet, look and gameplay, other) |
| ✅ **Checked by hand** | 100 reviews, labelled without seeing the computer's answers |
| 🔎 **Main finding** | Most reviews are just short praise. Where players name a topic, ads mentions grew over time, most clearly in Dog Escape. |

⚠️ These are **patterns, not proof of cause**. Read every finding as "goes together with", never "is caused by".

---

## 📊 What I found

### 1. Most reviews are short praise 👍
43% of Dog Escape and 60% of Cat Escape reviews name no topic at all. Think "fun game" or "love it".

![What players write about](outputs/charts/1_what_players_write_about.png)

When a topic *is* named:
- 🎨 **Look, feel and gameplay** comes first (Dog 31%, Cat 25%)
- 🐾 **The pet** is next (about 20% Dog, 13% Cat), though this number is probably too high (see "How much to trust it")
- 📺 **Ads** follow (17% Dog, 7% Cat)

### 2. Ads mentions grew over time 📈
In Dog Escape, ads went from **4.6% to 16.3%** of reviews between the second half of 2024 and the first half of 2025. They stayed high afterwards. In Cat Escape the rise was slower, from about 7% in 2020 to around a quarter in 2026.

![Topics over time](outputs/charts/2_topics_over_time.png)

🧪 This was the **biggest jump out of 51 changes I compared**. When you look at that many, some big jumps happen by luck, so treat it as a strong hint, not a verdict.

### 3. Ratings dipped too, mostly in Dog ⭐
Dog Escape's average rating fell from **4.34 to 3.99** over the same jump, and sat near 3.6 in 2026. Cat Escape stayed steady near 4.1 until 2025, then dipped.

![Average rating over time](outputs/charts/3_rating_over_time.png)

### 4. Dog vs Cat 🆚
Dog reviews mention ads about **9 percentage points more** often, and the average rating is a little lower (3.98 vs 4.12).

---

## 🛠️ How it works (6 steps)

| Step | What happens | Command (run from the project folder) |
|---|---|---|
| 1️⃣ **Collect** | Download public reviews from Google Play and the App Store | `python -m src.collect` |
| 2️⃣ **Clean** | Remove duplicates, empty and non-English reviews; group by half-year | `python -m src.clean` |
| 3️⃣ **Label** | An AI model (Gemini) tags each review with topics | `python -m src.classify` (add `--test` to try 25 first) |
| 4️⃣ **Check by hand** | Make a random 100-review sample, label it myself, compare | `python -m src.validate make-sample`, then `python -m src.validate score` |
| 5️⃣ **Analyse** | Work out topic shares and average ratings over time | `python -m src.analyze` and `python -m src.shift_test` |
| 6️⃣ **Chart** | Draw the charts | `python -m src.plots` |

💾 Everything is saved to disk as it goes, so you can stop and restart without losing work. Labelling picks up where it stopped.

### 🏷️ The 7 topics
Each review can have more than one topic.

| Topic | A review is tagged when it talks about | Sounds like |
|---|---|---|
| 📺 Ads | Ads, how often they appear, wanting no ads | "too many ads" |
| 🐾 The pet | The pet itself: cute, bonding, caring, feeding, comfort | "I love my little dog" |
| 🧩 Difficulty | Levels too hard or too easy, being stuck, unclear goals | "stuck on level 40" |
| 💰 Rewards | Coins, lives, prices, purchases, paywalls, subscriptions | "costs too much" |
| 🐛 Bugs | Crashes, freezes and glitches | "keeps crashing" |
| 🎨 Look and gameplay | Graphics, animation, music, controls, general fun | "great graphics" |
| 💬 Other | Anything else, or too vague to place | "nice game" |

*The "sounds like" phrases are my own examples, not real reviews.*

Topics, not feelings: praise and complaints about ads both count as ads.

The **pet** and **ads** were chosen as the two key topics *before* looking at results, so I wasn't searching for whatever looked interesting.

---

## 🧐 How much to trust it

I labelled 100 random reviews myself, without seeing the AI's answers, then compared. About two-thirds of reviews got exactly the same set of labels.

| Topic | I found | AI found | When the AI tagged it, how often was it right? | How many of mine did it catch? | Agreement score* |
|---|---|---|---|---|---|
| 📺 Ads | 13 | 15 | 87% | 100% | **0.92** ✅ |
| 🐛 Bugs | 3 | 4 | 75% | 100% | **0.85** ✅ |
| 💬 Other | 62 | 50 | 96% | 77% | 0.68 |
| 🐾 The pet | 12 | 17 | 59% | 83% | 0.64 ⚠️ |
| 🎨 Look and gameplay | 24 | 23 | 70% | 67% | 0.58 |
| 💰 Rewards | 3 | 10 | 30% | 100% | 0.44 ⚠️ |
| 🧩 Difficulty | 0 | 9 | 0% | none to catch | not scored ⚠️ |

*\*1.0 means perfect agreement. 0 means no better than guessing.*

**What this means**
- ✅ The **ads** label is solid, so findings about ads are the most reliable.
- ⚠️ The **pet** label tags too much generic praise, so the pet share is probably too high.
- ⚠️ **Rewards** and **difficulty** are also over-tagged. My sample had no real difficulty examples at all.
- With only 100 reviews, all of these numbers are rough.

---

## 🚧 Limits to keep in mind

- 🔒 **Public data only.** No installs, retention, ad numbers or update history.
- 🙋 **Reviewers are self-selected.** They are not all players.
- 🌍 **English only**, one Google Play storefront. Apple's feed only returns recent reviews.
- 📅 **Review dates, not app versions.** People often review long after updating, so I group by half-year.
- 🤖 **AI labels are only as good as the hand check above.**
- 🐛 **The bugs topic had no written definition in the AI's instructions**, only its name. I'd add one next time.
- 🎲 **The Dog jump was picked after looking at 51 comparisons.** Updates, seasons and store features overlap, so it can't be tied to any one change.

---

## 🗂️ What's in the folder

```
📁 src/          the code, one file per step
📁 notebooks/    a walkthrough of the results
📁 outputs/      tables and charts (summaries only, safe to share)
📁 data/         the review data (kept private, not published)
📄 requirements.txt   what to install
📄 .env.example       template for your API key
```

---

## 🚀 Run it yourself

Tested with Python 3.13 on Windows (other systems: change the activation line).

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

Step 3 needs a free Gemini API key from Google AI Studio. Copy `.env.example` to `.env` and paste your key in, or set it for the current window:

```powershell
$env:GEMINI_API_KEY = "your-key-here"
```

🔑 Never share or commit your key. `.env` is already ignored by git.

🔄 The raw review data is **not** in this repository. Running the steps downloads the latest public reviews, so your numbers will differ slightly from mine as new reviews arrive.

---

## 🔭 What I'd do next

- ✏️ Write clearer definitions for the pet, rewards and difficulty topics, relabel, and re-check on a fresh hand-labelled sample
- 🧮 Add a simple word-counting baseline and compare it with my hand labels
- 🗃️ Rebuild the main tables in SQL as a cross-check

---

📜 **Licence:** MIT
