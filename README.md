# News signals on the S&P 500: a backtest, and what is left of it

[![ci](https://github.com/estherkadosh/news-signals-Esther/actions/workflows/ci.yml/badge.svg)](https://github.com/estherkadosh/news-signals-Esther/actions/workflows/ci.yml)

Does the tone of today's financial news say anything about tomorrow's stock
returns? This project collects news for the whole S&P 500, scores 131,148
articles with a small open LLM, builds one signal per ticker per day, and tests a
long-short portfolio on it.

The original test looks good. Moving the trade by a few hours removes the gain.
Both numbers are below, from one command.

Final project for Data Science Practicum (course 55724, Prof. Ronen Feldman,
Hebrew University), August 2026. Live dashboard:
[esther-news-signals.streamlit.app](https://esther-news-signals.streamlit.app/)

**A backtest is not a forecast and not investment advice.**

## Results

![The whole gain comes overnight](docs/results.svg)

154 trading days, 2026-01-02 to 2026-08-13. Each day: long the 20% of tickers
with the most positive news, short the 20% with the most negative.

| When the position is held | Mean per day | t-stat | Days with a gain |
|---|---:|---:|---:|
| Close of the news day to the next close (original test) | +15.5 bp | 2.16 | 56.5% |
| Close of the news day to the next open | +19.0 bp | 3.47 | 61.7% |
| **Next open to next close** | **−3.8 bp** | **−0.68** | **48.7%** |
| One day later, close to close | −13.8 bp | −2.28 | 39.0% |

**All of the gain is overnight.** The articles carry a date and no clock time.
News published after the close is already in the signal, and the overnight move
already contains the reaction to it. The next open is the first price that surely
comes after the news, and from there nothing is left. The data cannot separate a
real overnight effect from this leak.

Three more checks on the original test:

| Check | t-stat |
|---|---:|
| Trading cost of 2 bp per trade, four trades a day | 1.05 |
| Trading cost of 5 bp per trade | −0.62 |
| First 77 days / last 77 days | 2.11 / 1.00 |
| Plain mean of the articles, no weights | 1.34 |

**Intervals and the break-even cost.** `python src/intervals.py` resamples the 154 daily results in blocks of five
trading days (10,000 resamples, seed 0) and asks what cost per trade would bring each mean to zero, with four trades a day.

| When the position is held | Mean, bp per day | 95% interval | Break-even cost, bp per trade |
|---|---:|---:|---:|
| Close to next close (original test) | +15.5 | [-0.1, +31.0] | 3.9 [-0.0, 7.8] |
| Close to next open | +19.0 | [+6.5, +32.1] | 4.8 [1.6, 8.0] |
| **Next open to next close** | -3.8 | [-13.4, +5.3] | -0.9 [-3.4, 1.3] |
| One day later, close to close | -13.8 | [-26.4, -3.6] | -3.5 [-6.6, -0.9] |

The original test's interval reaches zero once neighbouring days may move together, and a cost of about 4 bp per trade
erases it. Only the overnight window, which may contain news published after the close, stays above zero.

**Multiple testing.** The source weights, the LLM prompt, the model and the
holding period were all chosen by looking at this t-stat on these days. The 2.16
survived several tries, so no p-value is claimed.

**Momentum.** Adding the signal to a momentum strategy raises the t-stat at 5, 21
and 63 days, but none of the nine values reaches 1 (`raw_data/momentum.json`).

**What changed since the first version.** It reported t = 2.25 and called the
signal significant. Two things moved: a join on an empty filing title had added 378
extra rows, now fixed, and nine of 505 tickers no longer have prices on
Yahoo. The reading changed because of the timing table, not because of those.

## Pipeline

```mermaid
flowchart LR
  S[5 news sources] --> M[Merge, dedupe, clean] --> Q[Qwen3-4B: one score per article, −1 to +1]
  M --> E[Event tags, 8 rules]
  Q --> A[articles.csv.gz]
  E --> A
  A --> B[One signal per ticker per day] --> T[Backtest: four timings, costs, halves]
  T --> D[Streamlit dashboard]
```

Articles: Finviz 72,348, NASDAQ 23,008, Yahoo 17,727, SEC EDGAR 11,833,
StockAnalysis 6,232. A ticker-day needs at least two articles.

## Run

Reproduce every number above from the data in this repo, with no key and no GPU:

```bash
pip install -r requirements.txt
python src/build_signals.py     # articles.csv.gz -> signals.csv
python src/backtest.py          # stats.json, daily_spreads.csv (downloads prices)
python src/momentum.py          # momentum.json
streamlit run app.py
```

Prices come from Yahoo on the day you run it, so the last decimal can move. Tests
need no network: `pip install -r requirements-dev.txt`, `pytest`.

<details>
<summary>Collect and score the news again</summary>

1. `src/scrapers/*.py`, then `src/merge.py`, `src/clean.py`, `src/make_qwen_full.py`.
2. Score `qwen_input_full.jsonl` with `Qwen/Qwen3-4B-Instruct-2507` on a GPU
   (a free Kaggle T4 is enough), and put the output in `raw_data/`.
3. `src/qwen_to_sentiment.py`, `src/events.py`, `src/slim_merged.py`,
   `src/pack_articles.py`.

All requests go through `src/client.py`, which reads `robots.txt` first and uses a
generic client name. Set `SCRAPER_CONTACT` yourself if a site asks for a contact,
as sec.gov does. `api.nasdaq.com` disallows automated access in `robots.txt`, so
that scraper now stops. The NASDAQ articles in the data were collected before
this check existed. Read each site's terms before you collect anything.
</details>

## Limitations

- 154 days in one market period. That is a small sample for daily returns.
- No clock time on the articles. This is the main limit, see above.
- The ticker list is one snapshot of the index, so companies that left it are
  missing (survivorship bias). Nine tickers have no prices today.
- Short positions are assumed to be free and always available.
- The FinBERT comparison shown in the dashboard needs files that are not in this
  repo, so it cannot be reproduced from here.

## Files

| Path | Role |
|---|---|
| `src/core.py` | One implementation of the test, the timings and the statistics. |
| `src/backtest.py` | Every number above. |
| `src/momentum.py`, `src/source_test.py`, `src/compare_models.py` | Side studies. |
| `src/build_signals.py` | Articles to one row per ticker per day. |
| `src/pack_articles.py` | Scores, events and links into one compressed file. |
| `src/client.py`, `src/scrapers/` | Collection. |
| `app.py` | Dashboard. Reads `raw_data/` only. |

MIT licence for the code. Headlines and links belong to their publishers.
