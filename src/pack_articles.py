# pack_articles.py
"""
pack_articles.py
joins sentiment, events and links into raw_data/articles.csv.gz.
the three files come from the same merged.jsonl in the same order, so they are joined by
position. joining by (ticker, date, source, title) duplicated EDGAR filings, whose title is empty.
"""

import json

import pandas as pd

from core import ARTICLES

# 1- config
KEYS = ["ticker", "date", "source", "title"]


# 2- load
def read(name):
    with open(f"raw_data/{name}.jsonl", encoding="utf-8") as handle:
        return pd.DataFrame(json.loads(line) for line in handle)


# 3- join by position, after checking that the rows really line up
def pack(sentiment, events, links):
    if not (sentiment[KEYS].equals(events[KEYS]) and sentiment[KEYS].equals(links[KEYS])):
        raise ValueError("the three files are not in the same order")
    out = sentiment[[*KEYS, "polarity", "n_sents"]].copy()
    out["events"] = events["events"].map(",".join)
    out["link"] = links["link"]
    return out


# final- run
if __name__ == "__main__":
    table = pack(read("sentiment"), read("events"), read("merged_slim"))
    table.to_csv(ARTICLES, index=False, compression={"method": "gzip", "mtime": 0})
    print(f"{len(table)} articles -> {ARTICLES}")
