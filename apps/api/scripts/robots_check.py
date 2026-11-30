#!/usr/bin/env python3
"""Read-only: what does a site's robots.txt actually say, and what would our crawler conclude?

Fetches /robots.txt once with each of two User-Agents (a browser-like one and the NakTahuBot
one) and prints status, content type and body, then the urllib.robotparser verdict for a path.
It never fetches any other page. Used to tell a real "Disallow" apart from a failed fetch,
which ingestion/sources/ihsan_madani/scraper.py treats the same way (fail closed).

    python -m scripts.robots_check https://ihsanmadani.gov.my /inisiatif/
"""
from __future__ import annotations

import argparse
import re
import sys
import urllib.robotparser

NAKTAHU_UA = "NakTahuBot/1.0 (+https://naktahu.ai; civic AI answer engine; respectful crawl)"
BROWSER_UA = "Mozilla/5.0 (compatible; robots-check)"


def verdict(body: str, user_agent: str, base: str, path: str) -> bool:
    parser = urllib.robotparser.RobotFileParser()
    parser.parse(body.splitlines())
    return parser.can_fetch(user_agent, base + path)


def main() -> int:
    import httpx

    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("base")
    parser.add_argument("path", nargs="?", default="/")
    args = parser.parse_args()
    if not re.match(r"^https://[a-z0-9.-]+\.gov\.my$", args.base):
        print("only https://<host>.gov.my bases are allowed", file=sys.stderr)
        return 2
    for label, ua in (("browser-like UA", BROWSER_UA), ("NakTahuBot UA", NAKTAHU_UA)):
        try:
            resp = httpx.get(args.base + "/robots.txt", headers={"User-Agent": ua}, follow_redirects=True, timeout=30)
        except httpx.HTTPError as exc:
            print(f"\n=== {label}: FETCH FAILED {type(exc).__name__}: {str(exc)[:160]}")
            continue
        print(f"\n=== {label}: HTTP {resp.status_code}, content-type {resp.headers.get('content-type')}, {len(resp.text)} chars")
        print(resp.text[:3000])
        if resp.status_code == 200:
            print(f"--> can_fetch({args.path}) for this UA: {verdict(resp.text, NAKTAHU_UA, args.base, args.path)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
