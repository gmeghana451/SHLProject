SITEMAP_URL = "https://www.shl.com/sitemap.xml"
"""
Scrape SHL Product Catalog for Individual Test Solutions.

Improvements:
- Traverses pagination to collect many items (aiming for full catalog, not just first page).
- Skips pre-packaged/job solutions by keyword filters.
- Dedupe by URL, fetch per-item description, and infer test_type heuristically.
"""

import json
import time
from pathlib import Path
from typing import List, Dict, Set, Tuple
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

BASE_URL = "https://www.shl.com/solutions/products/product-catalog/"
OUTPUT_FILE = Path(__file__).resolve().parent / "data" / "catalog.jsonl"
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
}

EXCLUDE_KEYWORDS = ["pre-packaged", "prepackaged", "job solution", "solution package"]
PERSONALITY_HINTS = ["personality", "behavior", "behaviour", "opq", "leadership", "motivation", "situational", "sjq", "sjt", "trait"]

def fetch(url: str) -> BeautifulSoup:
    resp = requests.get(url, headers=HEADERS, timeout=15)
    resp.raise_for_status()
    return BeautifulSoup(resp.content, "html.parser")

def is_excluded(title: str, url: str) -> bool:
    text = f"{title} {url}".lower()
    return any(k in text for k in EXCLUDE_KEYWORDS)

def infer_test_type(title: str, description: str) -> str:
    blob = f"{title} {description}".lower()
    return "P" if any(h in blob for h in PERSONALITY_HINTS) else "K"

def parse_product_links(soup: BeautifulSoup) -> List[str]:
    links = []
    for a in soup.find_all("a", href=True):
        href = a.get("href", "")
        if "/view/" in href:
            links.append(href)
    return links

def fetch_sitemap_links() -> List[str]:
    """Fetch product links from the public sitemap as a fallback/augmenter."""
    try:
        resp = requests.get(SITEMAP_URL, headers=HEADERS, timeout=20)
        resp.raise_for_status()
        from xml.etree import ElementTree as ET

        urls = []
        root = ET.fromstring(resp.content)
        for loc in root.iter("{http://www.sitemaps.org/schemas/sitemap/0.9}loc"):
            url = loc.text or ""
            if "/product-catalog/view/" in url:
                urls.append(url.strip())
        print(f"Sitemap links found: {len(urls)}")
        return urls
    except Exception as e:
        print(f"Sitemap fetch failed: {e}")
        return []

def parse_next_pages(soup: BeautifulSoup) -> List[str]:
    pages = []
    for a in soup.find_all("a", href=True):
        href = a.get("href", "")
        if "page" in href.lower() or "pagen" in href.lower():
            pages.append(href)
    return pages

def normalize_url(href: str) -> str:
    if href.startswith("/"):
        return urljoin(BASE_URL, href)
    if href.startswith("http"):
        return href
    return urljoin(BASE_URL, href)

def fetch_description(url: str) -> str:
    try:
        soup = fetch(url)
        # Prefer og:description, then meta description, then first paragraph
        og = soup.find("meta", property="og:description")
        if og and og.get("content"):
            return og.get("content").strip()
        meta = soup.find("meta", attrs={"name": "description"})
        if meta and meta.get("content"):
            return meta.get("content").strip()
        p = soup.find("p")
        if p:
            return p.get_text(strip=True)
    except Exception:
        return ""
    return ""

def scrape_catalog(max_pages: int = 50, sleep_s: float = 0.4) -> List[Dict[str, str]]:
    solutions: List[Dict[str, str]] = []
    seen_urls: Set[str] = set()
    to_visit: List[str] = [BASE_URL]
    visited: Set[str] = set()

    print(f"Scraping SHL catalog starting at {BASE_URL} (max {max_pages} pages)...")

    try:
        while to_visit and len(visited) < max_pages:
            page_url = to_visit.pop(0)
            page_url_norm = normalize_url(page_url)
            if page_url_norm in visited:
                continue
            visited.add(page_url_norm)

            print(f"Page {len(visited)}: {page_url_norm}")
            soup = fetch(page_url_norm)

            product_links = parse_product_links(soup)
            next_pages = parse_next_pages(soup)

            # Queue pagination targets
            for np_url in next_pages:
                np_norm = normalize_url(np_url)
                if np_norm not in visited and np_norm not in to_visit:
                    to_visit.append(np_norm)

            print(f"  Found {len(product_links)} product links on this page.")

            for href in product_links:
                try:
                    full_url = normalize_url(href)
                    url_path = urlparse(full_url).path
                    if full_url in seen_urls:
                        continue

                    # Basic filter: keep only catalog view pages
                    if "/view/" not in url_path:
                        continue

                    # Attempt to extract title from link text if available
                    title = None
                    # We can't rely on the original anchor here, so fetch details for better metadata
                    title = ""

                    if is_excluded(title, full_url):
                        continue

                    try:
                        detail_soup = fetch(full_url)
                    except Exception as e:
                        print(f"  Detail fetch failed: {e}")
                        detail_soup = None

                    description = ""
                    if detail_soup:
                        og = detail_soup.find("meta", property="og:description")
                        meta = detail_soup.find("meta", attrs={"name": "description"})
                        if og and og.get("content"):
                            description = og.get("content").strip()
                        elif meta and meta.get("content"):
                            description = meta.get("content").strip()
                        else:
                            p = detail_soup.find("p")
                            if p:
                                description = p.get_text(strip=True)

                    if not title and detail_soup:
                        h1 = detail_soup.find("h1")
                        if h1 and h1.get_text(strip=True):
                            title = h1.get_text(strip=True)
                        else:
                            title_tag = detail_soup.find("title")
                            if title_tag and title_tag.get_text(strip=True):
                                title = title_tag.get_text(strip=True)

                    if not title:
                        # Fallback to URL segment
                        title = url_path.rstrip("/").split("/")[-1].replace("-", " ")

                    if is_excluded(title, full_url):
                        continue

                    test_type = infer_test_type(title, description)

                    solution = {
                        "title": title.strip(),
                        "url": full_url,
                        "test_type": test_type,
                        "description": description.strip()
                    }

                    solutions.append(solution)
                    seen_urls.add(full_url)
                    if len(solutions) % 25 == 0:
                        print(f"  Collected {len(solutions)} items so far...")

                    time.sleep(sleep_s)
                except Exception as e:
                    print(f"  Skipped one link due to error: {e}")
                    continue

            # If we still have a small catalog, augment from sitemap
            if len(solutions) < 200:
                print("Augmenting with sitemap URLs...")
                site_links = fetch_sitemap_links()
                for href in site_links:
                    full_url = normalize_url(href)
                    if full_url in seen_urls:
                        continue
                    try:
                        detail_soup = fetch(full_url)
                    except Exception as e:
                        print(f"  Skipped sitemap link fetch error: {e}")
                        continue

                    title = ""
                    h1 = detail_soup.find("h1")
                    if h1 and h1.get_text(strip=True):
                        title = h1.get_text(strip=True)
                    else:
                        title_tag = detail_soup.find("title")
                        if title_tag and title_tag.get_text(strip=True):
                            title = title_tag.get_text(strip=True)

                    description = ""
                    og = detail_soup.find("meta", property="og:description")
                    meta = detail_soup.find("meta", attrs={"name": "description"})
                    if og and og.get("content"):
                        description = og.get("content").strip()
                    elif meta and meta.get("content"):
                        description = meta.get("content").strip()
                    else:
                        p = detail_soup.find("p")
                        if p:
                            description = p.get_text(strip=True)

                    if not title:
                        title = urlparse(full_url).path.rstrip("/").split("/")[-1].replace("-", " ")

                    if is_excluded(title, full_url):
                        continue

                    test_type = infer_test_type(title, description)

                    solution = {
                        "title": title.strip(),
                        "url": full_url,
                        "test_type": test_type,
                        "description": description.strip()
                    }

                    solutions.append(solution)
                    seen_urls.add(full_url)

                    if len(solutions) % 50 == 0:
                        print(f"  Sitemap augmented to {len(solutions)} items...")
                    time.sleep(sleep_s)

        print(f"\nTotal solutions scraped: {len(solutions)}")

        OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)
        with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
            for sol in solutions:
                f.write(json.dumps(sol) + "\n")

        print(f"Saved to {OUTPUT_FILE}")
        return solutions

    except requests.RequestException as e:
        print(f"Error fetching {BASE_URL}: {e}")
        print("\nFallback: Using sample data for testing...")

        sample_solutions = [
            {
                "title": "Professional 7.1 Solution",
                "url": "https://www.shl.com/solutions/products/product-catalog/view/professional-7-1-solution/",
                "test_type": "K",
                "description": "Comprehensive ability assessment for professional roles"
            },
            {
                "title": "Occupational Personality Questionnaire (OPQ32r)",
                "url": "https://www.shl.com/products/product-catalog/view/occupational-personality-questionnaire-opq32r/",
                "test_type": "P",
                "description": "Personality assessment for behavioral insights"
            },
            {
                "title": "Verify Verbal Ability",
                "url": "https://www.shl.com/solutions/products/product-catalog/view/verify-verbal-ability-next-generation/",
                "test_type": "K",
                "description": "Verbal reasoning and comprehension test"
            },
            {
                "title": "Core Java Advanced Level",
                "url": "https://www.shl.com/solutions/products/product-catalog/view/core-java-advanced-level-new/",
                "test_type": "K",
                "description": "Advanced Java programming assessment"
            },
            {
                "title": "Python Coding Assessment",
                "url": "https://www.shl.com/solutions/products/product-catalog/view/python-new/",
                "test_type": "K",
                "description": "Python programming and problem-solving test"
            },
        ]

        OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)
        with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
            for sol in sample_solutions:
                f.write(json.dumps(sol) + "\n")

        print(f"Saved sample data to {OUTPUT_FILE}")
        return sample_solutions


if __name__ == "__main__":
    scrape_catalog()
