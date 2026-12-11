"""Screener saham IDX: cari saham yang naik >= 200% dalam 6 bulan, prioritaskan market cap kecil.

Sumber data: TradingView scanner (publik, tanpa login).
Output: data/screener_YYYY-MM-DD_HHMM.json + ringkasan di stdout.
"""
import json
import sys
import datetime as dt
from pathlib import Path

import requests

BASE = Path(__file__).resolve().parent.parent
OUT = BASE / "data"
OUT.mkdir(exist_ok=True)

COLUMNS = [
    "name", "description", "close", "change", "volume", "Value.Traded",
    "market_cap_basic", "Perf.W", "Perf.1M", "Perf.3M", "Perf.6M",
    "Perf.YTD", "Perf.Y", "price_52_week_low", "price_52_week_high",
    "sector", "industry", "relative_volume_10d_calc",
]
PERIODS = ["Perf.1M", "Perf.3M", "Perf.6M", "Perf.YTD", "Perf.Y"]
THRESHOLD = 200.0  # persen
CAP_SMALL = 1_000_000_000_000  # Rp 1 T
CAP_MICRO = 500_000_000_000    # Rp 500 M


def fetch():
    r = requests.post(
        "https://scanner.tradingview.com/indonesia/scan",
        json={
            "columns": COLUMNS,
            "range": [0, 3000],
            "filter": [{"left": "type", "operation": "equal", "right": "stock"}],
            "sort": {"sortBy": "Perf.Y", "sortOrder": "desc"},
        },
        headers={"User-Agent": "Mozilla/5.0"},
        timeout=60,
    )
    r.raise_for_status()
    rows = []
    for item in r.json()["data"]:
        d = dict(zip(COLUMNS, item["d"]))
        d["ticker"] = d.pop("name")
        rows.append(d)
    return rows


def cap_tier(cap):
    if cap is None:
        return "N/A"
    if cap < CAP_MICRO:
        return "Mikro (<500M)"
    if cap < CAP_SMALL:
        return "Kecil (500M-1T)"
    return "Besar (>=1T)"


def main():
    rows = fetch()
    now = dt.datetime.now()
    hits = []
    for d in rows:
        perfs = {p: d.get(p) for p in PERIODS if d.get(p) is not None}
        if not perfs:
            continue
        best_p, best_v = max(perfs.items(), key=lambda kv: kv[1])
        # dari titik terendah 52 minggu
        low, close = d.get("price_52_week_low"), d.get("close")
        from_low = (close / low - 1) * 100 if low and close else None
        d["from_52w_low"] = from_low
        d["best_period"], d["best_perf"] = best_p, best_v
        d["cap_tier"] = cap_tier(d.get("market_cap_basic"))
        # Kriteria utama: naik >= 200% dalam 6 bulan terakhir
        if (d.get("Perf.6M") or 0) >= THRESHOLD:
            hits.append(d)

    tier_rank = {"Mikro (<500M)": 0, "Kecil (500M-1T)": 1, "Besar (>=1T)": 2, "N/A": 3}
    hits.sort(key=lambda d: (tier_rank[d["cap_tier"]], -(d.get("Perf.6M") or 0)))

    # gerakan harian besar di small cap (calon kandidat baru)
    movers = [
        d for d in rows
        if (d.get("market_cap_basic") or 9e18) < CAP_SMALL and (d.get("change") or 0) >= 10
    ]
    movers.sort(key=lambda d: -(d.get("change") or 0))

    result = {
        "generated_at": now.isoformat(timespec="minutes"),
        "universe": len(rows),
        "threshold_pct": THRESHOLD,
        "hits": hits,
        "small_cap_daily_movers": movers[:25],
    }
    path = OUT / f"screener_{now:%Y-%m-%d_%H%M}.json"
    path.write_text(json.dumps(result, indent=1, ensure_ascii=False))
    (OUT / "screener_latest.json").write_text(json.dumps(result, indent=1, ensure_ascii=False))

    print(f"Universe: {len(rows)} saham | Naik >= {THRESHOLD:.0f}% dalam 6 bulan: {len(hits)} | file: {path.name}")
    for d in hits:
        cap = (d.get("market_cap_basic") or 0) / 1e9
        print(f"{d['ticker']:6} {d['cap_tier']:17} cap Rp{cap:,.0f} M  close {d['close']:>7}  "
              f"6B {d.get('Perf.6M') or 0:.0f}%  3B {d.get('Perf.3M') or 0:.0f}%  1B {d.get('Perf.1M') or 0:.0f}%  "
              f"| {d['description'][:40]}")
    print("\nSmall-cap movers hari ini (>=10%):")
    for d in movers[:15]:
        print(f"  {d['ticker']:6} +{d['change']:.1f}%  cap Rp{(d.get('market_cap_basic') or 0)/1e9:,.0f} M")


if __name__ == "__main__":
    sys.exit(main())
