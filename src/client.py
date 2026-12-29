# client.py
"""
client.py
one polite http client for every scraper: a generic client name, and robots.txt is asked first.
some sites want a contact. whoever runs the scrapers may set SCRAPER_CONTACT, nothing is sent by default.
"""

import os
from functools import lru_cache
from urllib.parse import urlsplit
from urllib.robotparser import RobotFileParser

import requests

# 1- identity
NAME = "news-signals-research"


def user_agent():
    return f"{NAME} {os.getenv('SCRAPER_CONTACT', '')}".strip()


# 2- robots.txt, read once per site
@lru_cache
def rules(root):
    parser = RobotFileParser()
    r = requests.get(root + "/robots.txt", headers={"User-Agent": user_agent()}, timeout=30)
    if r.status_code in (401, 403):
        parser.disallow_all = True
    elif r.status_code >= 400:
        parser.allow_all = True  # no rules published
    else:
        parser.parse(r.text.splitlines())
    return parser


# 3- get
def get(url, params=None, timeout=30):
    parts = urlsplit(url)
    if not rules(f"{parts.scheme}://{parts.netloc}").can_fetch(NAME, url):
        raise PermissionError(f"robots.txt of {parts.netloc} does not allow {parts.path}")
    return requests.get(url, params=params, headers={"User-Agent": user_agent()}, timeout=timeout)
