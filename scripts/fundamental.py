"""Data makro, fundamental (mikro) emiten di daftar, dan bank besar.

Pemakaian: python scripts/fundamental.py
Butuh    : data/screener_latest.json (jalankan screener.py dulu); opsional data/report_content.json
Output   : data/fundamental_latest.json

- makro : IHSG, USD/IDR, emas, minyak, tembaga, US 10Y, DXY, S&P 500 (Yahoo Finance)
- mikro : fundamental tiap emiten di daftar (screener ≥200%/6B, movers small cap, saham_200,
          radar_akuisisi laporan sebelumnya) dari TradingView + catatan otomatis
- bank  : bank besar (BBCA, BBRI, BMRI, BBNI, BRIS, BBTN, BNGA, NISP, BDMN)
"""
import json
import datetime as dt
from pathlib import Path

import requests
import yfinance as yf

BASE = Path(__file__).resolve().parent.parent
DATA = BASE / "data"

BANKS = ["BBCA", "BBRI", "BMRI", "BBNI", "BRIS", "BBTN", "BNGA", "NISP", "BDMN"]
MAKRO = [
    ("IHSG", "^JKSE"), ("USD/IDR", "IDR=X"), ("Emas (US$/oz)", "GC=F"),
    ("Minyak Brent (US$)", "BZ=F"), ("Tembaga (US$/lb)", "HG=F"),
    ("Yield US 10Y (%)", "^TNX"), ("Indeks Dolar (DXY)", "DX-Y.NYB"), ("S&P 500", "^GSPC"),
]
COLS = [
    "name", "description", "close", "change", "market_cap_basic", "sector",
    "price_earnings_ttm", "price_book_fq", "total_revenue_ttm", "net_income_ttm",
    "total_revenue_yoy_growth_ttm", "net_income_yoy_growth_ttm", "debt_to_equity_fq",
    "return_on_equity_fq", "net_margin_ttm", "dividend_yield_recent",
    "Perf.1M", "Perf.YTD", "Perf.Y",
]


def makro():
    out = []
    for nama, sym in MAKRO:
        try:
            h = yf.Ticker(sym).history(period="1mo")["Close"].dropna()
            last = float(h.iloc[-1])
            out.append({
                "indikator": nama, "nilai": round(last, 2),
                "chg_1d": round((last / float(h.iloc[-2]) - 1) * 100, 2) if len(h) > 1 else None,
                "chg_1m": round((last / float(h.iloc[0]) - 1) * 100, 2),
                "tanggal": str(h.index[-1].date()),
            })
        except Exception as e:  # sumber kadang kosong; jangan hentikan laporan
            out.append({"indikator": nama, "nilai": None, "error": str(e)[:80]})
    return out


def fetch_tv(tickers):
    if not tickers:
        return []
    r = requests.post(
        "https://scanner.tradingview.com/indonesia/scan",
        json={"columns": COLS, "symbols": {"tickers": [f"IDX:{t}" for t in tickers]}},
        headers={"User-Agent": "Mozilla/5.0"}, timeout=60,
    )
    r.raise_for_status()
    rows = []
    for it in r.json().get("data", []):
        d = dict(zip(COLS, it["d"]))
        d["ticker"] = d.pop("name")
        rows.append(d)
    return rows


def catatan(d):
    """Catatan otomatis sederhana dari angka (bukan rekomendasi)."""
    n = []
    ni, per, pbv = d.get("net_income_ttm"), d.get("price_earnings_ttm"), d.get("price_book_fq")
    if ni is not None and ni < 0:
        n.append("masih rugi")
    elif per is not None and per > 50:
        n.append(f"PER {per:.0f}x (mahal vs laba)")
    if pbv is not None and pbv > 5:
        n.append(f"PBV {pbv:.1f}x tinggi")
    g = d.get("net_income_yoy_growth_ttm")
    if g is not None and ni and ni > 0:
        n.append(f"laba {'naik' if g >= 0 else 'turun'} {abs(g):.0f}% yoy")
    rg = d.get("total_revenue_yoy_growth_ttm")
    if rg is not None:
        n.append(f"pendapatan {'naik' if rg >= 0 else 'turun'} {abs(rg):.0f}% yoy")
    der = d.get("debt_to_equity_fq")
    if der is not None and der > 2:
        n.append(f"utang tinggi (DER {der:.1f}x)")
    roe = d.get("return_on_equity_fq")
    if roe is not None and 0 < roe < 5:
        n.append(f"ROE rendah {roe:.1f}%")
    return "; ".join(n) or "-"


def daftar_ticker():
    s = json.loads((DATA / "screener_latest.json").read_text())
    tick = [d["ticker"] for d in s.get("hits", [])]
    tick += [d["ticker"] for d in s.get("small_cap_daily_movers", [])[:10]]
    rc = DATA / "report_content.json"
    if rc.exists():
        c = json.loads(rc.read_text())
        for key in ("saham_200", "radar_akuisisi"):
            for d in c.get(key, []):
                for t in str(d.get("ticker", "")).replace("/", " ").split():
                    if t.isalpha() and t.isupper() and len(t) == 4:
                        tick.append(t)
    seen, out = set(), []
    for t in tick:
        if t not in seen and t not in BANKS:
            seen.add(t)
            out.append(t)
    return out


def main():
    mikro = [d for d in fetch_tv(daftar_ticker())
             if d.get("market_cap_basic") and (d.get("total_revenue_ttm") or d.get("net_income_ttm"))]
    for d in mikro:
        d["catatan"] = catatan(d)
    mikro.sort(key=lambda d: d.get("market_cap_basic") or 0)
    bank = fetch_tv(BANKS)
    bank.sort(key=lambda d: -(d.get("market_cap_basic") or 0))
    res = {
        "generated_at": dt.datetime.now().isoformat(timespec="minutes"),
        "makro": makro(), "mikro": mikro, "bank": bank,
    }
    (DATA / "fundamental_latest.json").write_text(json.dumps(res, indent=1, ensure_ascii=False))
    print(f"makro {len(res['makro'])} indikator | mikro {len(mikro)} emiten | bank {len(bank)}")
    for m in res["makro"]:
        print(f"  {m['indikator']:20} {m.get('nilai')}  1H {m.get('chg_1d')}%  1B {m.get('chg_1m')}%")
    for d in mikro:
        print(f"  {d['ticker']:5} cap {(d.get('market_cap_basic') or 0)/1e9:,.0f}M | {d['catatan']}")
    for d in bank:
        print(f"  {d['ticker']:5} PER {d.get('price_earnings_ttm') or 0:.1f} PBV {d.get('price_book_fq') or 0:.2f} "
              f"ROE {d.get('return_on_equity_fq') or 0:.1f}% laba yoy {d.get('net_income_yoy_growth_ttm') or 0:.1f}% "
              f"YTD {d.get('Perf.YTD') or 0:.0f}%")


if __name__ == "__main__":
    main()
