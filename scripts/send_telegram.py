"""Kirim PDF laporan + ringkasan teks ke Telegram.

Konfigurasi di file .env (folder laporan-saham-idx):
  TELEGRAM_BOT_TOKEN=123456:ABC...
  TELEGRAM_CHAT_ID=123456789
  TELEGRAM_EXTRA_CHAT_IDS=111,222   (opsional, penerima tambahan)

Pemakaian:
  python scripts/send_telegram.py chatid              -> tampilkan chat id dari pesan terakhir ke bot
  python scripts/send_telegram.py <file.pdf> [ringkasan.txt]
"""
import os
import sys
from pathlib import Path

import requests

BASE = Path(__file__).resolve().parent.parent


def load_env():
    # Di cloud tidak ada file .env: ambil dari environment variable dulu.
    env = {k: os.environ[k] for k in ("TELEGRAM_BOT_TOKEN", "TELEGRAM_CHAT_ID", "TELEGRAM_EXTRA_CHAT_IDS")
           if os.environ.get(k)}
    f = BASE / ".env"
    if f.exists():
        for line in f.read_text().splitlines():
            if "=" in line and not line.strip().startswith("#"):
                k, v = line.split("=", 1)
                env[k.strip()] = v.strip()
    return env


def main():
    env = load_env()
    token = env.get("TELEGRAM_BOT_TOKEN")
    if not token:
        sys.exit("TELEGRAM_BOT_TOKEN belum diisi di .env")
    api = f"https://api.telegram.org/bot{token}"

    if sys.argv[1] == "chatid":
        r = requests.get(f"{api}/getUpdates", timeout=30).json()
        chats = {u["message"]["chat"]["id"]: u["message"]["chat"].get("first_name", "")
                 for u in r.get("result", []) if "message" in u}
        print(chats or "Belum ada pesan. Kirim /start ke bot dulu.")
        return

    chats = [env.get("TELEGRAM_CHAT_ID", "")]
    chats += env.get("TELEGRAM_EXTRA_CHAT_IDS", "").split(",")
    chats = [c.strip() for c in chats if c.strip()]
    if not chats:
        sys.exit("TELEGRAM_CHAT_ID belum diisi di .env")
    pdf = Path(sys.argv[1])
    text = Path(sys.argv[2]).read_text()[:4000] if len(sys.argv) > 2 else None
    gagal = 0
    for chat in chats:  # satu penerima gagal tidak menghentikan yang lain
        try:
            if text:
                r = requests.post(f"{api}/sendMessage", data={"chat_id": chat, "text": text}, timeout=60)
                r.raise_for_status()
            with pdf.open("rb") as fh:
                r = requests.post(f"{api}/sendDocument", data={"chat_id": chat, "caption": pdf.stem},
                                  files={"document": (pdf.name, fh, "application/pdf")}, timeout=120)
            r.raise_for_status()
            print(f"Terkirim ke {chat}: {pdf.name}")
        except Exception as e:
            gagal += 1
            print(f"GAGAL kirim ke {chat}: {e}")
    if gagal == len(chats):
        sys.exit(1)


if __name__ == "__main__":
    main()
