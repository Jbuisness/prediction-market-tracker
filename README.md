# prediction-market-tracker

Snapshots live [Polymarket](https://polymarket.com) prices and shows which markets moved the most since your last snapshot. Built for watching how the crowd reprices elections, Fed decisions, and crypto events in real time.

Uses the public Polymarket Gamma API. No key, no dependencies, just Python 3.8+.

## Usage

```bash
# Snapshot the top 25 markets by 24h volume
python3 pm_tracker.py

# Run it again later, it diffs against the previous snapshot
python3 pm_tracker.py --movers 15
```

Snapshots are appended as CSV files under `data/`, so you can build your own time series of implied probabilities over days and weeks.

## Example output

```
   YES   24h move       Vol 24h  Market
------------------------------------------------------------------------------------------
 36.9%     +2.3pp  $      0.5M  Will Bitcoin dip to $40,000 by December 31, 2026?
 97.5%     -0.4pp  $      1.4M  Will the Fed increase interest rates by 25 bps after the...
```

## How it works

- Fetches active, non-closed markets ordered by 24h volume from `gamma-api.polymarket.com`.
- Extracts the implied "Yes" probability from `outcomePrices`.
- Each run writes a timestamped CSV snapshot, then diffs against the previous one to rank movers in percentage points.

## Ideas for extensions

- Alert when a market moves more than X points between snapshots
- Chart probability history for a single market from the CSV archive
- Track spreads between Polymarket odds and sportsbook lines
