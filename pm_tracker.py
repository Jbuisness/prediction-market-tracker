#!/usr/bin/env python3
"""pm-tracker: snapshot Polymarket prices and track the biggest movers.

Pulls live markets from the public Polymarket Gamma API (no key needed),
saves each run as a snapshot, and shows which markets moved most since the
previous snapshot. Standard library only.
"""
import argparse
import csv
import json
import os
import sys
import urllib.request
from datetime import datetime, timezone

API = "https://gamma-api.polymarket.com/markets"
DATA_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")


def fetch_markets(limit):
    params = f"?active=true&closed=false&limit={limit}&order=volume24hr&ascending=false"
    req = urllib.request.Request(API + params, headers={"User-Agent": "pm-tracker/1.0"})
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.load(r)


def yes_price(market):
    try:
        outcomes = json.loads(market.get("outcomes", "[]"))
        prices = json.loads(market.get("outcomePrices", "[]"))
        if "Yes" in outcomes:
            return float(prices[outcomes.index("Yes")])
    except (ValueError, TypeError, IndexError):
        pass
    return None


def snapshot_path(ts=None):
    os.makedirs(DATA_DIR, exist_ok=True)
    ts = ts or datetime.now(timezone.utc)
    return os.path.join(DATA_DIR, ts.strftime("snapshot-%Y%m%dT%H%M%SZ.csv"))


def previous_snapshot():
    files = sorted(f for f in os.listdir(DATA_DIR) if f.startswith("snapshot-")) if os.path.isdir(DATA_DIR) else []
    return os.path.join(DATA_DIR, files[-1]) if files else None


def main():
    p = argparse.ArgumentParser(description="Track Polymarket implied probabilities.")
    p.add_argument("--limit", type=int, default=25, help="number of markets by 24h volume")
    p.add_argument("--movers", type=int, default=10, help="how many movers to show vs last snapshot")
    args = p.parse_args()

    markets = fetch_markets(args.limit)
    now = datetime.now(timezone.utc)
    rows = []
    for m in markets:
        price = yes_price(m)
        if price is None:
            continue
        rows.append({
            "question": m.get("question", "?"),
            "yes_price": price,
            "volume_24h": float(m.get("volume24hr") or 0),
            "ends": (m.get("endDate") or "")[:10],
        })

    out = snapshot_path(now)
    with open(out, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["ts", "question", "yes_price", "volume_24h", "ends"])
        w.writeheader()
        for r in rows:
            w.writerow({"ts": now.isoformat(), **r})

    prev_path = previous_snapshot()
    prev = {}
    # the file we just wrote is the newest; compare against the one before it
    files = sorted(os.listdir(DATA_DIR))
    if len(files) >= 2:
        with open(os.path.join(DATA_DIR, files[-2])) as f:
            for r in csv.DictReader(f):
                prev[r["question"]] = float(r["yes_price"])

    print(f"Snapshot saved: {out} ({len(rows)} markets)\n")
    print(f"{'YES':>6}  {'24h move':>9}  {'Vol 24h':>12}  Market")
    print("-" * 90)
    movers = []
    for r in rows:
        move = (r["yes_price"] - prev[r["question"]]) if r["question"] in prev else None
        movers.append((r, move))
        move_s = f"{move * 100:+6.1f}pp" if move is not None else "     -"
        print(f"{r['yes_price'] * 100:>5.1f}%  {move_s:>9}  ${r['volume_24h'] / 1e6:>9.1f}M  {r['question'][:52]}")

    real_movers = [(r, m) for r, m in movers if m is not None]
    if real_movers:
        print("\nBiggest movers since last snapshot:")
        for r, m in sorted(real_movers, key=lambda x: -abs(x[1]))[: args.movers]:
            print(f"  {m * 100:+6.1f}pp  {r['yes_price'] * 100:5.1f}%  {r['question'][:60]}")
    else:
        print("\nNo earlier snapshot to compare against. Run again later to see movers.")


if __name__ == "__main__":
    sys.exit(main())
