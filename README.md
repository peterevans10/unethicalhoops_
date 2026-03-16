# 🏛️ Ethical Hoops

**An automated NBA ethics analytics engine** — nightly Python pipelines that calculate, visualize, and publish data-driven player reports to Twitter, with a built-in growth engine to grow the account organically.

> *"Not all buckets are created equal."*

[![Twitter Follow](https://img.shields.io/twitter/follow/unethicalhoops_?style=social)](https://twitter.com/unethicalhoops_)
![Python](https://img.shields.io/badge/Python-3.11+-blue?logo=python&logoColor=white)
![NBA API](https://img.shields.io/badge/nba__api-latest-orange)
![Twitter API v2](https://img.shields.io/badge/Twitter_API-v2-1DA1F2?logo=twitter&logoColor=white)

---

## 📊 What Is This?

Ethical Hoops answers a simple but polarizing question: **who is gaming the NBA's foul-drawing system?**

The engine computes an **Unethical Score** for every player on every given night — a statistically-grounded metric that compares a player's free throw rate to the league average, weighted by shot volume. It then auto-generates an entire media kit and posts it directly to Twitter without manual intervention.

---

## 🖼️ Sample Output

### Nightly Reports
<table>
  <tr>
    <td align="center"><b>WAR CRIMES</b></td>
    <td align="center"><b>Pure Buckets</b></td>
  </tr>
  <tr>
    <td><img src="docs/unethical_report_2026_03_15.png" width="400"/></td>
    <td><img src="docs/ethical_report_2026_03_15.png" width="400"/></td>
  </tr>
</table>

### Player Focus Cards
<table>
  <tr>
    <td align="center"><b>Unethical PON</b></td>
    <td align="center"><b>Ethical PON</b></td>
  </tr>
  <tr>
    <td><img src="docs/player_card_unethical_2026_03_15.png" width="400"/></td>
    <td><img src="docs/player_card_ethical_2026_03_15.png" width="400"/></td>
  </tr>
</table>

### Ethics Landscape Graph
<img src="docs/recap_graph_2026_03_15.png" width="800"/>

*Historical scatterplot of all players' FT rates vs. the league average. Colored dots = tonight's picks.*

---

## ⚙️ System Architecture

```
NBA API (nba_api)
       │
       ▼
collect_nightly_data.py   ── Calculates Unethical Score, persists to historical DB
       │
       ├── generate_daily_list.py      →  Top-10 ranked list graphics
       ├── generate_player_card.py     →  Player focus card graphics
       └── generate_graph.py           →  Historical scatterplot
              │
              ▼
    run_reports_and_post.py           ── Orchestrates pipeline + posts 3 tweets
              │
              ▼
       Twitter API v2
```

A second, independent module runs on its own cadence:

```
engagement_engine.py  ──  Searches targeted keywords → Likes / Replies / RTs
                           within strict hourly+daily rate limits
```

---

## 📁 Project Structure

```
ethical_hoops/
├── collect_nightly_data.py       # Data ingestion & historical DB
├── generate_daily_list.py        # Ranked list graphic generator
├── generate_player_card.py       # Player card graphic generator
├── generate_graph.py             # Historical scatterplot generator
├── run_reports_and_post.py       # Master orchestration script
├── engagement_engine.py          # Growth automation engine
├── backfill_history.py           # Historical season backfill
├── twitter_poster.py             # Twitter API v1+v2 abstraction layer
├── data/
│   ├── historical_unethical_games.csv   # Persistent historical DB 📊
│   └── engagement_counters.json         # Anti-spam rate counters
└── output/
    ├── list_reports/             # Top-10 list PNGs
    ├── player_cards/             # Focus card PNGs
    └── recap_graphs/             # Scatterplot PNGs
```

---

## 🧮 The Metric

The **Unethical Score** is defined as:

```
FT_Rate_game = FTA / FGA
FT_Rate_league_avg = season average across all players

Unethical_Score = (FT_Rate_game - FT_Rate_league_avg) × FGA
```

A **positive score** means a player is drawing far more fouls than league average — *basketball terrorism*.  
A **negative score** means a player is letting the game flow honestly — *pure hoops*.

---

## 🚀 Running It

### Prerequisites
```bash
git clone https://github.com/PeterEvans10/unethicalhoops_
cd ethical_hoops
python -m venv venv && source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env  # Fill in Twitter API keys
```

### Daily Report
```bash
python run_reports_and_post.py --post
# or a specific date:
python run_reports_and_post.py --date 2026-03-10 --post
```

### Growth Engine (Dry Run)
```bash
python engagement_engine.py        # preview only
python engagement_engine.py --live # go live
```

### Backfill the Season
```bash
python backfill_history.py --dry-run  # preview days
python backfill_history.py            # run it
```

---

## 🛠️ Tech Stack

| Tool | Purpose |
|---|---|
| `nba_api` | Live NBA game data |
| `pandas` / `numpy` | Data manipulation & metric calculation |
| `Pillow (PIL)` | Custom graphic generation |
| `matplotlib` / `scipy` | Statistical scatterplot visualization |
| `tweepy` | Twitter API v1.1 + v2 abstraction |
| `python-dotenv` | Secure credential management |

---

## 🔒 Security & Privacy

- API credentials are managed exclusively via `.env` (never committed to Git)
- `.gitignore` is preconfigured to exclude all secrets, virtual environments, and generated outputs
- Daily counters enforce strict Twitter API limits to prevent spam detection

---

## 📈 Growth Engine

The `engagement_engine.py` implements an automated, rate-limited engagement strategy:

| Action | Per Hour | Per Day |
|---|---|---|
| Replies | 3–5 | 40 max |
| Likes | 10 | 100 max |
| Retweets | 1–2 | 15 max |

- Targets accounts with **5k–500k followers** tweeting about NBA, free throws, flops, and star players
- Dynamically attaches player cards to relevant replies for virality
- Rotates through a curated pool of short, on-brand phrases

---

*Built by Pete Evans · [@unethicalhoops_](https://twitter.com/unethicalhoops_)*
