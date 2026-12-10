"""Check a Flipkart price once and email it on every run."""
import json
import os
import re
import smtplib
from email.message import EmailMessage

from playwright.sync_api import sync_playwright

PRODUCT_URL = "https://www.flipkart.com/apple-iphone-17-sage-256-gb/p/itm410e85a5f1745?pid=MOBHQV9YZPQXFFGM"
EMAIL = os.environ["EMAIL"]
APP_PASSWORD = os.environ["APP_PASSWORD"]
TO_EMAIL = "a.mariastephendavidraj44@gmail.com"


def send(message):
    mail = EmailMessage()
    mail["Subject"] = "iPhone 17 price alert"
    mail["From"] = EMAIL
    mail["To"] = TO_EMAIL
    mail.set_content(message)
    with smtplib.SMTP_SSL("smtp.gmail.com", 465, timeout=30) as server:
        server.login(EMAIL, APP_PASSWORD)
        server.send_message(mail)


def price_from_structured_data(page):
    """Most shop pages describe the product in a hidden JSON block."""
    for block in page.locator('script[type="application/ld+json"]').all_text_contents():
        try:
            data = json.loads(block)
        except json.JSONDecodeError:
            continue
        for item in data if isinstance(data, list) else [data]:
            if not isinstance(item, dict) or item.get("@type") != "Product":
                continue
            offers = item.get("offers") or {}
            if isinstance(offers, list):
                offers = offers[0] if offers else {}
            if offers.get("price"):
                return int(float(str(offers["price"]).replace(",", "")))
    return None


def price_from_visible_text(page):
    """Backup: first rupee amount that is large enough to be a phone price."""
    for amount in re.findall(r"₹\s?([\d,]+)", page.inner_text("body")):
        digits = amount.replace(",", "")
        if digits and int(digits) >= 40000:
            return int(digits)
    return None


def get_price():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        try:
            page = browser.new_page()
            page.goto(PRODUCT_URL, wait_until="domcontentloaded", timeout=60000)
            page.wait_for_timeout(5000)
            title = page.title()
            price = price_from_structured_data(page) or price_from_visible_text(page)
            return title, price
        finally:
            browser.close()


def main():
    title, price = get_price()
    if price is None:
        # Failing the run makes GitHub show it in red
        raise SystemExit(f"No price found. Page title: {title}")
    print(price, title)
    send(f"Rs {price:,}\n{title}\n{PRODUCT_URL}")


if __name__ == "__main__":
    main()
