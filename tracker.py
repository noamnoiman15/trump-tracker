import requests
import feedparser
import time
import os
import json
import logging
from datetime import datetime

# ── הגדרות ──────────────────────────────────────────────
TELEGRAM_TOKEN  = os.environ.get("TELEGRAM_TOKEN", "8664987113:AAEwuYXjRUa8rwC7oKN_XxD-EGAT5xm_CEc")
TELEGRAM_CHAT_ID = os.environ.get("TELEGRAM_CHAT_ID", "1087051080")
RSS_URL         = "https://trumpstruth.org/feed"
CHECK_INTERVAL  = 60          # בדיקה כל 60 שניות
SEEN_FILE       = "seen_ids.json"
# ─────────────────────────────────────────────────────────

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S"
)
log = logging.getLogger(__name__)


def load_seen_ids():
    if os.path.exists(SEEN_FILE):
        with open(SEEN_FILE, "r") as f:
            return set(json.load(f))
    return set()


def save_seen_ids(seen_ids):
    with open(SEEN_FILE, "w") as f:
        json.dump(list(seen_ids), f)


def send_telegram(text):
    url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
    payload = {
        "chat_id": TELEGRAM_CHAT_ID,
        "text": text,
        "parse_mode": "HTML",
        "disable_web_page_preview": False
    }
    try:
        r = requests.post(url, json=payload, timeout=15)
        r.raise_for_status()
        log.info("Telegram message sent successfully.")
        return True
    except Exception as e:
        log.error(f"Failed to send Telegram message: {e}")
        return False


def fetch_posts():
    try:
        feed = feedparser.parse(RSS_URL)
        return feed.entries
    except Exception as e:
        log.error(f"Failed to fetch RSS feed: {e}")
        return []


def format_message(entry):
    title = entry.get("title", "").strip()
    link  = entry.get("link", "").strip()
    pub   = entry.get("published", "").strip()

    # נקה HTML מהתוכן אם יש
    import re
    clean_title = re.sub(r"<[^>]+>", "", title)

    msg = (
        f"🇺🇸 <b>Trump Truth Social</b>\n\n"
        f"{clean_title}\n\n"
        f"🕐 {pub}\n"
        f"🔗 <a href=\"{link}\">קישור לפוסט המקורי</a>"
    )
    return msg


def main():
    log.info("Trump Tracker started!")
    send_telegram("✅ <b>Trump Tracker הופעל!</b>\n\nאני עוקב אחרי פוסטים חדשים של טראמפ ב-Truth Social.\nתקבל הודעה ברגע שיפרסם משהו חדש! 🇺🇸")

    seen_ids = load_seen_ids()

    # אתחול: שמור את כל הפוסטים הקיימים כ"נראו" בלי לשלוח
    if not seen_ids:
        log.info("First run – loading existing posts without sending notifications...")
        entries = fetch_posts()
        for entry in entries:
            seen_ids.add(entry.get("id") or entry.get("link"))
        save_seen_ids(seen_ids)
        log.info(f"Loaded {len(seen_ids)} existing posts.")

    log.info(f"Monitoring started. Checking every {CHECK_INTERVAL} seconds...")

    while True:
        try:
            entries = fetch_posts()
            new_posts = []

            for entry in entries:
                post_id = entry.get("id") or entry.get("link")
                if post_id not in seen_ids:
                    new_posts.append(entry)

            # שלח מהישן לחדש
            for entry in reversed(new_posts):
                post_id = entry.get("id") or entry.get("link")
                msg = format_message(entry)
                if send_telegram(msg):
                    seen_ids.add(post_id)
                    log.info(f"New post sent: {post_id}")

            if new_posts:
                save_seen_ids(seen_ids)

        except Exception as e:
            log.error(f"Error in main loop: {e}")

        time.sleep(CHECK_INTERVAL)


if __name__ == "__main__":
    main()
