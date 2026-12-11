"""
Day 47 - Automated Amazon Price Tracker Studio
Main launcher to monitor product prices and dispatch automated deal alerts.
"""

import json
import sys
from art import logo
from price_tracker import (
    WISHLIST_FILE,
    check_all_prices,
    load_wishlist,
)

# Ensure UTF-8 output encoding for Windows terminals
if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass


def add_tracked_item():
    """Adds a new item to the wishlist."""
    title = input("👉 Enter Product Name: ").strip()
    url = input("👉 Enter Product URL: ").strip()
    currency = "₹" if "amazon.in" in url.lower() else "$"
    try:
        example_str = "12000" if currency == "₹" else "99.99"
        target = float(input(f"👉 Enter Target Alert Price in {currency} (e.g. {example_str}): ").strip())
        items = load_wishlist()
        items.append({
            "title": title,
            "url": url,
            "currency": currency,
            "target_price": target,
            "current_price": target
        })
        with open(WISHLIST_FILE, "w", encoding="utf-8") as f:
            json.dump(items, f, indent=4)
        print(f"✅ Successfully added '{title}' ({currency}{target:.2f}) to tracking wishlist!\n")
    except ValueError:
        print("⚠️ Invalid target price number!\n")


def view_wishlist():
    items = load_wishlist()
    print("\n" + "=" * 65)
    print(f" {'PRODUCT':32s} | {'TARGET PRICE':14s} | {'CURRENT'}")
    print("=" * 65)
    for it in items:
        curr = it.get("currency") or ("₹" if "amazon.in" in it.get("url", "").lower() else "$")
        t = it["title"][:29] + "..." if len(it["title"]) > 29 else it["title"]
        target_display = f"{curr}{it['target_price']:.2f}"
        current_display = f"{curr}{it.get('current_price', 0):.2f}"
        print(f" {t:32s} | {target_display:14s} | {current_display}")
    print("=" * 65 + "\n")


def main():
    print(logo)
    print("Welcome to Day 47 - Amazon Price Tracker Studio! 🛒📉\n")

    try:
        while True:
            print("Select an option:")
            print(" 1. 🔍 Scan Wishlist for Price Drops & Trigger Alerts")
            print(" 2. 📋 View Tracked Products in Wishlist")
            print(" 3. ➕ Add New Product to Wishlist")
            print(" 4. 🚪 Exit\n")

            choice = input("👉 Enter choice (1-4): ").strip()
            if choice == "1":
                check_all_prices()
            elif choice == "2":
                view_wishlist()
            elif choice == "3":
                add_tracked_item()
            elif choice == "4":
                print("\nExiting Price Tracker... Happy deal hunting! 👋\n")
                break
            else:
                print("⚠️ Invalid choice! Please select 1-4.\n")

    except (KeyboardInterrupt, EOFError):
        print("\n\n👋 Exiting Day 47 Studio gracefully... Goodbye!\n")


if __name__ == "__main__":
    main()
