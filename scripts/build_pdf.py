"""Render laporan PDF dari data/screener_latest.json + data/fundamental_latest.json + data/report_content.json.

Pemakaian: python scripts/build_pdf.py [path_content_json]
Output   : reports/Laporan_Saham_IDX_YYYY-MM-DD_HHMM.pdf (path dicetak ke stdout)

Skema report_content.json:
{
  "sesi": "Pagi 07.00" | "Siang 12.00",
  "ringkasan": ["poin", ...],                       # ringkasan eksekutif (sederhana)
  "makro": ["poin", ...],                           # narasi makro (BI rate, rupiah, inflasi, Fed, komoditas, asing)
  "mikro": [{"ticker","analisa"}],                  # analisa fundamental singkat per emiten di daftar
  "bank": ["poin", ...],                            # narasi bank besar (kredit, NIM, NPL, asing, dividen)
  "saham_200": [{"ticker","pemicu","aksi","pengendali","risiko"}],
  "aksi_korporasi": {"Tender Offer": [{"ticker","aksi","detail","tanggal"}], ...},
  "radar_akuisisi": [{"ticker","cap","pembeli","status","harga","risiko"}],  # small cap yg diambil alih
  "pola_akuisisi": ["poin", ...],                   # pola/risiko umum kasus akuisisi
  "tokoh": [{"nama","aktivitas","saham","implikasi"}],
  "watchlist": [{"ticker","alasan"}],
  "sumber": ["url - judul/tanggal", ...]
}
"""
import json
import sys
import datetime as dt
from pathlib import Path
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (PageBreak, Paragraph, SimpleDocTemplate, Spacer,
                                Table, TableStyle)

BASE = Path(__file__).resolve().parent.parent
NAVY = colors.HexColor("#0B2545")
ACCENT = colors.HexColor("#13A35B")
RED = colors.HexColor("#C0392B")
LIGHT = colors.HexColor("#EEF2F7")

ss = getSampleStyleSheet()
H1 = ParagraphStyle("H1", parent=ss["Title"], textColor=NAVY, fontSize=18, leading=22, alignment=TA_LEFT)
H2 = ParagraphStyle("H2", parent=ss["Heading2"], textColor=NAVY, fontSize=13, spaceBefore=10, spaceAfter=4)
BODY = ParagraphStyle("B", parent=ss["BodyText"], fontSize=9, leading=12)
SMALL = ParagraphStyle("S", parent=BODY, fontSize=7.5, leading=9.5)
CELL = ParagraphStyle("C", parent=BODY, fontSize=7.5, leading=9.2)
CELLB = ParagraphStyle("CB", parent=CELL, fontName="Helvetica-Bold")


def P(text, style=CELL):
    return Paragraph(escape(str(text if text is not None else "-")), style)


HARI = ["Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu", "Minggu"]
BULAN = ["", "Januari", "Februari", "Maret", "April", "Mei", "Juni", "Juli", "Agustus",
         "September", "Oktober", "November", "Desember"]


def tgl_id(t):
    return f"{HARI[t.weekday()]}, {t.day} {BULAN[t.month]} {t.year} {t:%H:%M}"


def rp_m(v):
    v = v or 0
    if v >= 1e12:
        return f"{v / 1e12:,.2f} T".replace(".", ",")
    return f"{v / 1e9:,.0f} M".replace(",", ".")


def pct(v):
    return "-" if v is None else f"{v:+.0f}%"


def rp_signed(v):
    if v is None:
        return "-"
    return ("-" if v < 0 else "") + rp_m(abs(v))


def pct2(v):
    return "-" if v is None else f"{v:+.1f}%".replace(".", ",")


def num(v, fmt="{:.1f}", suffix=""):
    return "-" if v is None else (fmt.format(v) + suffix).replace(".", ",")


def table(data, widths, header_bg=NAVY):
    t = Table(data, colWidths=widths, repeatRows=1)
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), header_bg),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 7.5),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, LIGHT]),
        ("GRID", (0, 0), (-1, -1), 0.25, colors.HexColor("#C8D1DC")),
        ("LEFTPADDING", (0, 0), (-1, -1), 3), ("RIGHTPADDING", (0, 0), (-1, -1), 3),
    ]))
    return t


def footer(canvas, doc):
    canvas.saveState()
    canvas.setFont("Helvetica", 6.5)
    canvas.setFillColor(colors.grey)
    canvas.drawString(15 * mm, 9 * mm,
                      "Bukan rekomendasi beli/jual. Data: TradingView scanner & berita publik; verifikasi di idx.co.id / keterbukaan informasi sebelum bertransaksi.")
    canvas.drawRightString(195 * mm, 9 * mm, f"Hal. {doc.page}")
    canvas.restoreState()


def main():
    content_path = Path(sys.argv[1]) if len(sys.argv) > 1 else BASE / "data" / "report_content.json"
    c = json.loads(content_path.read_text())
    s = json.loads((BASE / "data" / "screener_latest.json").read_text())
    now = dt.datetime.now()
    out = BASE / "reports" / f"Laporan_Saham_IDX_{now:%Y-%m-%d_%H%M}.pdf"
    out.parent.mkdir(exist_ok=True)

    doc = SimpleDocTemplate(str(out), pagesize=A4, leftMargin=15 * mm, rightMargin=15 * mm,
                            topMargin=14 * mm, bottomMargin=16 * mm,
                            title=f"Laporan Saham IDX {now:%d-%m-%Y}")
    el = []
    nomor = [0]

    def sec(title):
        nomor[0] += 1
        return Paragraph(f"{nomor[0]}. {title}", H2)

    fpath = BASE / "data" / "fundamental_latest.json"
    f = json.loads(fpath.read_text()) if fpath.exists() else {}

    el.append(Paragraph("Laporan Saham IDX — Small Cap Radar", H1))
    el.append(Paragraph(f"Sesi <b>{escape(c.get('sesi', ''))}</b> · {tgl_id(now)} WIB · "
                        f"Universe {s['universe']} saham · data harga per {escape(s['generated_at'])}", SMALL))
    el.append(Spacer(1, 6))

    # 1. Ringkasan
    el.append(sec("Ringkasan Singkat"))
    for b in c.get("ringkasan", []):
        el.append(Paragraph("• " + escape(b), BODY))

    # Kondisi makro
    if f.get("makro") or c.get("makro"):
        el.append(sec("Kondisi Makro"))
        if f.get("makro"):
            rows = [["Indikator", "Nilai", "1 Hari", "1 Bulan", "Per tanggal"]]
            for m in f["makro"]:
                v = m.get("nilai")
                rows.append([P(m["indikator"], CELLB), "-" if v is None else f"{v:,.2f}",
                             pct2(m.get("chg_1d")), pct2(m.get("chg_1m")), m.get("tanggal", "-")])
            el.append(table(rows, [45 * mm, 30 * mm, 22 * mm, 22 * mm, 28 * mm]))
            el.append(Spacer(1, 3))
        for b in c.get("makro", []):
            el.append(Paragraph("• " + escape(b), BODY))

    # 2. Screener
    el.append(sec("Saham Naik ≥200% dalam 6 Bulan (prioritas market cap &lt; Rp1 T)"))
    el.append(Paragraph("Kriteria: kenaikan harga 6 bulan terakhir (kolom 6B) ≥200%. Diurutkan: mikro → kecil → besar, lalu kenaikan 6B terbesar.", SMALL))
    if not s["hits"]:
        el.append(Paragraph("Tidak ada saham yang memenuhi kriteria hari ini.", BODY))
    rows = [["Ticker", "Emiten", "Kelas Cap", "Mcap (Rp)", "Harga", "1B", "3B", "6B", "1T", "Dr Low52"]]
    for d in s["hits"]:
        rows.append([P(d["ticker"], CELLB), P(d["description"][:34]), P(d["cap_tier"]), rp_m(d.get("market_cap_basic")),
                     f"{d.get('close') or 0:,.0f}", pct(d.get("Perf.1M")), pct(d.get("Perf.3M")),
                     pct(d.get("Perf.6M")), pct(d.get("Perf.Y")), pct(d.get("from_52w_low"))])
    t = table(rows, [13 * mm, 44 * mm, 22 * mm, 19 * mm, 13 * mm, 12 * mm, 13 * mm, 13 * mm, 13 * mm, 15 * mm])
    for i, d in enumerate(s["hits"], start=1):
        if d["cap_tier"].startswith(("Mikro", "Kecil")):
            t.setStyle(TableStyle([("TEXTCOLOR", (2, i), (2, i), ACCENT)]))
    el.append(t)

    if s.get("small_cap_daily_movers"):
        el.append(Paragraph("Small cap bergerak ≥10% sesi terakhir", H2))
        mv = [["Ticker", "Emiten", "Chg", "Mcap (Rp)", "Nilai Transaksi"]]
        for d in s["small_cap_daily_movers"][:15]:
            mv.append([P(d["ticker"], CELLB), P(d["description"][:40]), pct(d.get("change")),
                       rp_m(d.get("market_cap_basic")), rp_m(d.get("Value.Traded"))])
        el.append(table(mv, [16 * mm, 70 * mm, 18 * mm, 28 * mm, 28 * mm]))

    # 3. Analisa per saham
    if c.get("saham_200"):
        el.append(PageBreak())
        el.append(sec("Kenapa Naik? Aksi Korporasi per Saham"))
        rows = [["Ticker", "Pemicu kenaikan", "Aksi korporasi / tanggal", "Pengendali", "Risiko"]]
        for d in c["saham_200"]:
            rows.append([P(d.get("ticker"), CELLB), P(d.get("pemicu")), P(d.get("aksi")),
                         P(d.get("pengendali")), P(d.get("risiko"))])
        el.append(table(rows, [13 * mm, 55 * mm, 46 * mm, 30 * mm, 36 * mm]))

    # Fundamental (mikro) emiten di daftar
    if f.get("mikro"):
        el.append(sec("Kondisi Mikro: Fundamental Emiten di Daftar"))
        el.append(Paragraph("Data laporan keuangan 12 bulan terakhir (TTM). Laba &amp; pendapatan dalam Rp; yoy = dibanding tahun lalu. "
                            "Catatan otomatis dari angka, bukan rekomendasi.", SMALL))
        rows = [["Ticker", "Mcap", "Pendapatan", "Laba bersih", "Laba yoy", "PER", "PBV", "ROE", "DER", "Catatan"]]
        for d in f["mikro"]:
            rows.append([P(d["ticker"], CELLB), rp_m(d.get("market_cap_basic")), rp_m(d.get("total_revenue_ttm")),
                         rp_signed(d.get("net_income_ttm")), pct(d.get("net_income_yoy_growth_ttm")),
                         num(d.get("price_earnings_ttm"), "{:.0f}", "x"), num(d.get("price_book_fq"), "{:.1f}", "x"),
                         num(d.get("return_on_equity_fq"), "{:.1f}", "%"), num(d.get("debt_to_equity_fq"), "{:.2f}", "x"),
                         P(d.get("catatan"))])
        el.append(table(rows, [12 * mm, 16 * mm, 17 * mm, 17 * mm, 13 * mm, 12 * mm, 11 * mm, 12 * mm, 11 * mm, 59 * mm]))
        if c.get("mikro"):
            el.append(Spacer(1, 3))
            el.append(Paragraph("<b>Analisa singkat per emiten:</b>", BODY))
            for d in c["mikro"]:
                el.append(Paragraph(f"<b>{escape(d.get('ticker', ''))}</b> — {escape(d.get('analisa', ''))}", SMALL))

    # Bank besar
    if f.get("bank"):
        el.append(sec("Bank Besar"))
        rows = [["Ticker", "Emiten", "Harga", "Mcap", "1B", "YTD", "PER", "PBV", "ROE", "Laba yoy"]]
        for d in f["bank"]:
            rows.append([P(d["ticker"], CELLB), P(d.get("description", "")[:30]), f"{d.get('close') or 0:,.0f}",
                         rp_m(d.get("market_cap_basic")), pct(d.get("Perf.1M")), pct(d.get("Perf.YTD")),
                         num(d.get("price_earnings_ttm"), "{:.1f}", "x"), num(d.get("price_book_fq"), "{:.2f}", "x"),
                         num(d.get("return_on_equity_fq"), "{:.1f}", "%"), pct(d.get("net_income_yoy_growth_ttm"))])
        el.append(table(rows, [13 * mm, 47 * mm, 15 * mm, 20 * mm, 12 * mm, 13 * mm, 14 * mm, 14 * mm, 14 * mm, 18 * mm]))
        for b in c.get("bank", []):
            el.append(Paragraph("• " + escape(b), BODY))

    # 4. Aksi korporasi pasar
    if c.get("aksi_korporasi"):
        el.append(sec("Radar Merger · Akuisisi · Tender Offer · Right Issue"))
        for kategori, items in c["aksi_korporasi"].items():
            if not items:
                continue
            el.append(Paragraph(f"<b>{escape(kategori)}</b>", BODY))
            rows = [["Ticker", "Aksi", "Detail", "Tanggal penting"]]
            for d in items:
                rows.append([P(d.get("ticker"), CELLB), P(d.get("aksi")), P(d.get("detail")), P(d.get("tanggal"))])
            el.append(table(rows, [15 * mm, 40 * mm, 85 * mm, 40 * mm], header_bg=ACCENT))
            el.append(Spacer(1, 4))

    # 4b. Radar Akuisisi small cap
    if c.get("radar_akuisisi"):
        el.append(Paragraph("Radar Akuisisi Small Cap (fakta, bukan prediksi / rekomendasi)", H2))
        el.append(Paragraph("Perusahaan kecil yang sedang / baru diambil alih. Status: BARU = muncul pertama kali, "
                            "UPDATE = ada perkembangan, TETAP = belum ada kabar baru.", SMALL))
        rows = [["Ticker", "Cap", "Pembeli / calon pengendali", "Status", "Harga akuisisi / MTO", "Risiko"]]
        for d in c["radar_akuisisi"]:
            rows.append([P(d.get("ticker"), CELLB), P(d.get("cap")), P(d.get("pembeli")), P(d.get("status")),
                         P(d.get("harga")), P(d.get("risiko"))])
        el.append(table(rows, [13 * mm, 17 * mm, 38 * mm, 44 * mm, 30 * mm, 38 * mm], header_bg=ACCENT))
        if c.get("pola_akuisisi"):
            el.append(Spacer(1, 3))
            el.append(Paragraph("<b>Pola kasus akuisisi 2026 yang perlu diketahui:</b>", BODY))
            for b in c["pola_akuisisi"]:
                el.append(Paragraph("• " + escape(b), SMALL))

    # 5. Tokoh
    if c.get("tokoh"):
        el.append(sec("Pergerakan Tokoh / Konglomerat"))
        rows = [["Tokoh", "Aktivitas terbaru", "Saham terkait", "Implikasi"]]
        for d in c["tokoh"]:
            rows.append([P(d.get("nama"), CELLB), P(d.get("aktivitas")), P(d.get("saham")), P(d.get("implikasi"))])
        el.append(table(rows, [28 * mm, 72 * mm, 35 * mm, 45 * mm]))

    # 6. Watchlist
    if c.get("watchlist"):
        el.append(sec("Watchlist untuk Dipantau (bukan rekomendasi)"))
        rows = [["Ticker", "Alasan dipantau"]]
        for d in c["watchlist"]:
            rows.append([P(d.get("ticker"), CELLB), P(d.get("alasan"))])
        el.append(table(rows, [18 * mm, 162 * mm], header_bg=RED))

    if c.get("sumber"):
        el.append(Paragraph("Sumber", H2))
        for u in c["sumber"]:
            el.append(Paragraph(escape(u), SMALL))

    doc.build(el, onFirstPage=footer, onLaterPages=footer)
    print(out)


if __name__ == "__main__":
    main()
