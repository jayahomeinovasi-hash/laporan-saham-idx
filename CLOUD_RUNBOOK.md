# Runbook Cloud — Laporan Saham IDX (jalan tanpa laptop)

Dijalankan oleh jadwal cloud Claude Code pukul 07.00 dan 12.00 WIB. Ikuti `RUNBOOK.md` langkah 1–6 dengan penyesuaian berikut:

## Persiapan
1. `pip install -q -r requirements.txt` (pakai `python3`, bukan `.venv/bin/python`).
2. Semua perintah `.venv/bin/python` di RUNBOOK.md diganti `python3`.
3. Token Telegram ada di environment variable `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID`, `TELEGRAM_EXTRA_CHAT_IDS` (bukan file .env). Jangan pernah menampilkan nilainya.
4. Jalankan semua perintah python dengan zona waktu WIB, contoh: `TZ=Asia/Jakarta python3 -W ignore scripts/screener.py` (server cloud memakai UTC).
5. Sesi = "Pagi 07.00" bila jam WIB (UTC+7) < 10, selain itu "Siang 12.00". Nama file arsip pakai tanggal/jam WIB.

## Perbedaan dari RUNBOOK.md
- Abaikan baris "Folder", "Python" dan bagian "Aturan agar berjalan otomatis" di RUNBOOK.md (khusus laptop). Jalankan dari root repo; perintah boleh digabung.
- **KSEI**: tidak ada browser di cloud → lewati unduhan. Jika `data/kepemilikan_latest.json` ada, boleh dipakai sebagai data terakhir (sebut tanggalnya). Sebutkan di laporan bahwa data KSEI tidak diperbarui.
- **Langkah 7 (sync bot)**: lewati, itu khusus laptop.
- Jika WebSearch/WebFetch gagal, tetap buat laporan dari data screener + fundamental dan tulis "riset berita terbatas".

## Setelah kirim
- Commit `data/report_content.json` dan arsip `data/report_content_*.json` lalu `git push` ke branch `main` (agar run berikutnya bisa membandingkan BARU/UPDATE). Jika push ditolak, abaikan — laporan tetap sudah terkirim.
- Laporan bersifat informasi, **bukan** rekomendasi beli/jual.
