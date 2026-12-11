# Runbook: Laporan Saham IDX (07.00 & 12.00 WIB)

Folder: `/Users/jasperjovinkusuma/Documents/jasper Kusuma/laporan-saham-idx`
Python: `.venv/bin/python -W ignore` (jalankan dari folder ini)

**Aturan agar berjalan otomatis tanpa izin (sejak 9 Des 2026):** izin tanpa-tanya ada di `~/.claude/settings.json`. Agar cocok dengan aturan itu:
- Pertama jalankan `cd "/Users/jasperjovinkusuma/Documents/jasper Kusuma/laporan-saham-idx"` sebagai perintah tersendiri.
- Setelah itu jalankan setiap perintah **satu per satu**, diawali `.venv/bin/python ...`, `zsh scripts/sync_bot_data.sh`, `ls`, `cat data/...`, atau `cp data/report_content.json data/...`. **Jangan** gabung dengan `cd ... &&`, `;`, pipe, atau path absolut.
- Untuk analisa data JSON, pakai `.venv/bin/python -c "..."` atau tool Read; untuk menulis file pakai tool Write/Edit.

## Langkah setiap run
1. **Screener**: `.venv/bin/python -W ignore scripts/screener.py`
   Menghasilkan `data/screener_latest.json` (saham naik ≥200% dalam 6 bulan, prioritas cap < Rp1 T / < Rp500 M, dan small-cap movers ≥10%).
1b. **Makro, mikro & bank**: `.venv/bin/python -W ignore scripts/fundamental.py`
   Menghasilkan `data/fundamental_latest.json`: indikator makro (IHSG, USD/IDR, emas, Brent, tembaga, US10Y, DXY, S&P 500), fundamental tiap emiten di daftar (pendapatan, laba, PER, PBV, ROE, DER + catatan otomatis), dan bank besar (BBCA, BBRI, BMRI, BBNI, BRIS, BBTN, BNGA, NISP, BDMN). Tabelnya otomatis masuk PDF.
2. **Riset web** (WebSearch, bahasa Indonesia; sumber: kontan, bisnis, cnbcindonesia, idxchannel, emitennews, investor.id, katadata, pasardana). Fokus berita **24 jam terakhir** + cek laporan sebelumnya di `data/report_content_*.json` agar tidak mengulang dan bisa menandai perkembangan baru ("BARU" / "UPDATE"):
   - Untuk tiap saham hasil screener dengan cap < Rp1 T dan movers: pemicu kenaikan, aksi korporasi, pengendali, UMA/suspensi/FCA.
   - Radar: merger, akuisisi/pengendali baru, tender offer (wajib/sukarela), right issue (PMHMETD), private placement (PMTHMETD), backdoor listing, go-private. Utamakan cap < Rp1 T.
   - Tokoh: Andry Hakim, Hengky Adinata, Prajogo Pangestu, Garibaldi (Boy) Thohir, Patrick Walujo, Chairul Tanjung, Happy Hapsoro, Haji Isam, Hary Tanoesoedibjo, Lo Kheng Hong, Aguan, Kiki Barki, Low Tuck Kwong.
   - **Radar Akuisisi (wajib tiap run, sejak 8 Des 2026)**: cari perusahaan kecil (utamakan cap < Rp1 T, lalu < Rp500 M) yang sedang/baru diambil alih, terutama oleh perusahaan besar atau tokoh/nama besar. Mulai dari daftar `radar_akuisisi` di laporan sebelumnya, cek perkembangan tiap kasus (uji tuntas, CSPA, tuntas, harga MTO, batal/ganti pembeli), lalu tambah kasus baru. Isi field `radar_akuisisi` + `pola_akuisisi` (lihat docstring `build_pdf.py`), status diawali BARU / UPDATE / TETAP. Hanya fakta + risiko; **jangan** memilih "saham terbaik" atau memprediksi harga naik.
   - **Data kepemilikan KSEI (sejak 8 Des 2026)**: buka https://www.idx.co.id/id/perusahaan-tercatat/data-kepemilikan-saham di browser bawaan (curl diblokir Cloudflare), klik unduh file "Pemegang Saham di Atas 5%" terbaru (harian) dan "di Atas 1%" terbaru (bulanan), pindahkan dari ~/Downloads ke `data/kepemilikan/`, lalu jalankan `.venv/bin/python -W ignore scripts/kepemilikan.py data/kepemilikan/<file5%> data/kepemilikan/<file1%>`. Masukkan temuan penting (lonjakan/penurunan besar di small cap, calon pengendali baru, posisi tokoh) ke radar_akuisisi/tokoh dengan tanda "(perlu cek)" bila belum ada berita. Jika unduhan gagal, lewati dan sebutkan.
   - **Makro (sejak 8 Des 2026)**: BI Rate & jadwal RDG, inflasi, rupiah, PDB, The Fed/FOMC, aliran dana asing di BEI, kebijakan (Danantara, APBN, OJK/BEI, MSCI), komoditas (batu bara, nikel, CPO). Isi field `makro` (6–9 poin, pakai angka dari fundamental_latest.json + berita). Jelaskan dampaknya ke saham small cap secara sederhana.
   - **Mikro (sejak 8 Des 2026)**: untuk tiap emiten di `fundamental_latest.json` → `mikro`, tulis 1–2 kalimat di field `mikro` [{ticker, analisa}]: apakah kenaikan harga didukung kinerja (laba/pendapatan) atau hanya sentimen/aksi korporasi; sebut risiko utama (rugi, valuasi, utang, likuiditas).
   - **Bank besar (sejak 8 Des 2026)**: pertumbuhan kredit, NIM, NPL, laporan kuartalan terbaru, aliran asing, dividen/buyback, berita besar bank BUMN/Danantara. Isi field `bank` (5–8 poin).
   - Jangan mengarang. Tulis "tidak ada berita baru" bila kosong. Tandai data yang belum pasti dengan "(perlu cek)".
3. **Isi laporan**: tulis `data/report_content.json` (skema ada di docstring `scripts/build_pdf.py`), lalu salin juga ke `data/report_content_YYYY-MM-DD_HHMM.json` sebagai arsip. Bahasa sederhana, ringkasan maks ±8 poin. Watchlist = "untuk dipantau", **bukan** rekomendasi beli/jual.
4. **PDF**: `.venv/bin/python -W ignore scripts/build_pdf.py` → path PDF tercetak.
5. **Ringkasan teks** (maks 3.500 karakter) ke `data/ringkasan_latest.txt`: judul + tanggal/sesi + poin-poin ringkasan + 2–3 baris makro & bank besar + blok "🎯 Radar Akuisisi" (1 baris per kasus: ticker – pembeli – status) + jadwal penting.
6. **Kirim**: jika `.env` berisi `TELEGRAM_BOT_TOKEN` dan `TELEGRAM_CHAT_ID`, jalankan
   `.venv/bin/python -W ignore scripts/send_telegram.py <path_pdf> data/ringkasan_latest.txt`.
   Jika belum dikonfigurasi, cukup simpan PDF di `reports/` dan sebutkan di ringkasan run.
7. **Sinkron data bot Telegram**: `zsh scripts/sync_bot_data.sh` (agar bot penjawab Telegram memakai laporan terbaru).
