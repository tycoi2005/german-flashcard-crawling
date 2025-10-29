import requests
from bs4 import BeautifulSoup
import time
import os
import json
from urllib.parse import urljoin

BASE_URL = "https://emojiflashcards.com"
START_URL = "https://emojiflashcards.com/german/flashcards"

HEADERS = {
    "User-Agent": "Mozilla/5.0 (compatible; MyFlashcardCrawler/1.0)"
}

def get_soup(url):
    resp = requests.get(url, headers=HEADERS)
    resp.raise_for_status()
    return BeautifulSoup(resp.text, "html.parser")

def parse_category_links():
    """From the main flashcards page, get the category pages and names."""
    soup = get_soup(START_URL)
    categories = []

    for a in soup.select("div.flashcard-page-list-text a"):
        href = a.get("href")
        name = a.get_text(strip=True)
        if href and name:
            full = urljoin(BASE_URL, href)
            categories.append((name, full))
    return categories

def parse_flashcards_from_category(cat_name, cat_url):
    """Parse flashcards for a given category page."""
    print("Parsing", cat_name, cat_url)
    soup = get_soup(cat_url)
    cards = []

    for card_div in soup.select("div.flashcard"):
        img_tag = card_div.select_one("img")
        img_url = urljoin(BASE_URL, img_tag["src"]) if img_tag else None
        german = card_div.select_one('span[lang="de"]')
        german_text = german.get_text(strip=True) if german else None
        english = card_div.select_one(".english")
        english_text = english.get_text(strip=True) if english else None

        cards.append({
            "category": cat_name,
            "german": german_text,
            "english": english_text,
            "image_url": img_url,
        })
    return cards

def download_image(img_url, save_path):
    """Download an image if not already present."""
    os.makedirs(os.path.dirname(save_path), exist_ok=True)
    if os.path.exists(save_path):
        return
    resp = requests.get(img_url, headers=HEADERS)
    resp.raise_for_status()
    with open(save_path, "wb") as f:
        f.write(resp.content)

def crawl_all():
    all_cards = []
    categories = parse_category_links()
    print("Found categories:", len(categories))
    for name, url in categories:
        cards = parse_flashcards_from_category(name, url)
        for c in cards:
            # optionally download image
            if c["image_url"]:
                fname = os.path.basename(c["image_url"])
                local_path = os.path.join("images", name, fname)
                if not os.path.exists(local_path):
                    try:
                        download_image(c["image_url"], local_path)
                    except Exception as e:
                        print("Failed to download image:", c["image_url"], e)
                c["image_local"] = local_path
            all_cards.append(c)
        time.sleep(1)  # polite delay
    # Save to JSON
    with open("data/german_flashcards.json", "w", encoding="utf-8") as f:
        json.dump(all_cards, f, ensure_ascii=False, indent=2)
    print("Done. Total flashcards:", len(all_cards))

if __name__ == "__main__":
    crawl_all()
