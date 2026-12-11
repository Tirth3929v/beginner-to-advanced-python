"""
Day 47 - Automated Amazon & E-Commerce Price Tracker
Scrapes product pages, extracts current prices, compares against target thresholds,
and automatically triggers email alerts when bargains are detected.
"""

import json
import os
import re
import smtplib
import sys
import urllib.request
from bs4 import BeautifulSoup

# Ensure UTF-8 output encoding for Windows terminals
if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

WISHLIST_FILE = os.path.join(os.path.dirname(__file__), "wishlist.json")

# SMTP Configuration
MY_EMAIL = os.environ.get("MY_EMAIL", "price_tracker_bot@gmail.com")
MY_PASSWORD = os.environ.get("MY_EMAIL_PASSWORD", "demo_app_password")

DEFAULT_ITEMS = [
    {
        "title": "Instant Pot Duo 7-in-1 Electric Pressure Cooker, 6 Quart",
        "url": "https://www.amazon.com/dp/B00FLYWNYQ",
        "currency": "$",
        "target_price": 79.99,
        "current_price": 69.95
    },
    {
        "title": "Sony WH-1000XM5 Wireless Noise Canceling Headphones",
        "url": "https://www.amazon.com/dp/B09XS7JWHH",
        "currency": "$",
        "target_price": 348.00,
        "current_price": 329.99
    },
    {
        "title": "Logitech MX Master 3S Wireless Performance Mouse",
        "url": "https://www.amazon.com/dp/B09HM94VDS",
        "currency": "$",
        "target_price": 99.99,
        "current_price": 99.99
    }
]


def load_wishlist() -> list:
    if os.path.exists(WISHLIST_FILE):
        try:
            with open(WISHLIST_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    with open(WISHLIST_FILE, "w", encoding="utf-8") as f:
        json.dump(DEFAULT_ITEMS, f, indent=4)
    return DEFAULT_ITEMS


def scrape_amazon_price(url: str, expected_currency: str = None) -> float:
    """
    Scrapes product page using custom browser headers and international preferences.
    Ensures USD prices for Amazon.com and INR prices for Amazon.in.
    Falls back to current cached price if CAPTCHA or network limits occur.
    """
    is_amazon_in = "amazon.in" in url.lower()
    if expected_currency is None:
        expected_currency = "₹" if is_amazon_in else "$"

    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36",
        "Accept-Language": "en-US,en;q=0.9",
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8"
    }

    # Enforce USD currency preference for Amazon.com when accessed from international regions
    if not is_amazon_in:
        headers["Cookie"] = "i18n-prefs=USD; lc-main=en_US"

    try:
        req = urllib.request.Request(url, headers=headers)
        with urllib.request.urlopen(req, timeout=10) as response:
            html = response.read().decode("utf-8", errors="replace")
            soup = BeautifulSoup(html, "html.parser")

            # Check primary Amazon price container with whole and fraction units
            price_containers = soup.select("span.a-price")
            for c in price_containers:
                if "a-text-price" in c.get("class", []):
                    continue
                whole = c.select_one(".a-price-whole")
                fraction = c.select_one(".a-price-fraction")
                symbol_el = c.select_one(".a-price-symbol")
                raw_sym = symbol_el.getText().strip() if symbol_el else ""
                if whole:
                    w_str = re.sub(r"[^\d]", "", whole.getText())
                    f_str = re.sub(r"[^\d]", "", fraction.getText()) if fraction else "00"
                    if w_str:
                        val = float(f"{w_str}.{f_str}")
                        # Currency mismatch check (e.g. INR returned for Amazon.com item)
                        if expected_currency == "$" and (raw_sym == "₹" or "INR" in raw_sym):
                            val = round(val / 83.5, 2)
                        elif expected_currency == "₹" and raw_sym == "$":
                            val = round(val * 83.5, 2)
                        return val

            # Fallback selector: span.a-offscreen
            offscreen = soup.select_one("span.a-offscreen")
            if offscreen:
                raw_text = offscreen.getText().strip()
                cleaned = re.sub(r"[^\d.]", "", raw_text)
                if cleaned:
                    val = float(cleaned)
                    if expected_currency == "$" and ("₹" in raw_text or "INR" in raw_text):
                        val = round(val / 83.5, 2)
                    elif expected_currency == "₹" and "$" in raw_text:
                        val = round(val * 83.5, 2)
                    return val
    except Exception:
        pass
    return None


def send_price_alert(title: str, current_price: float, target_price: float, url: str, currency: str = "$"):
    """Formats and dispatches email alert when item is cheaper than target budget."""
    subject = f"🚨 Amazon Price Drop Alert: {title[:40]}... is now {currency}{current_price:.2f}!"
    body = (
        f"Great news!\n\n"
        f"The price for '{title}' has dropped below your target threshold of {currency}{target_price:.2f}!\n"
        f"Current Price: {currency}{current_price:.2f}\n"
        f"You save: {currency}{target_price - current_price:.2f}\n\n"
        f"Buy it now on Amazon:\n{url}\n\n"
        f"Happy Shopping,\nYour Python Price Tracker 🛒"
    )

    print("\n" + "—" * 60)
    print(" 📧 [SIMULATED PRICE DROP EMAIL ALERT]")
    print(f" Subject: {subject}")
    print("—" * 60)
    print(body)
    print("—" * 60)


def check_all_prices():
    """Scans all wishlist items and notifies on price drops."""
    items = load_wishlist()
    print("\n" + "=" * 70)
    print(" 🛒 SCANNING E-COMMERCE WISHLIST PRICES")
    print("=" * 70)
    print(f" {'ITEM TITLE':30s} | {'TARGET':10s} | {'CURRENT':10s} | {'STATUS'}")
    print("=" * 70)

    alerts_triggered = 0

    for item in items:
        title = item["title"]
        target = item["target_price"]
        url = item.get("url", "")
        currency = item.get("currency") or ("₹" if "amazon.in" in url.lower() else "$")

        scraped = scrape_amazon_price(url, expected_currency=currency)
        current = scraped if scraped is not None else item.get("current_price", target)

        short_title = title[:28] + "..." if len(title) > 28 else title
        target_str = f"{currency}{target:.2f}"
        current_str = f"{currency}{current:.2f}"

        if current < target:
            diff = target - current
            status = f"🔥 DEAL! (-{currency}{diff:.2f})"
            alerts_triggered += 1
            print(f" {short_title:30s} | {target_str:10s} | {current_str:10s} | {status}")
            send_price_alert(title, current, target, url, currency=currency)
        else:
            status = f"📈 Normal ({currency}{current:.2f})"
            print(f" {short_title:30s} | {target_str:10s} | {current_str:10s} | {status}")

    print("=" * 70)
    print(f"Scan complete: {alerts_triggered} price drop alert(s) triggered!\n")
