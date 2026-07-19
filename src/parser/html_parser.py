from __future__ import annotations

import re
from urllib.parse import urlparse

from bs4 import BeautifulSoup

from src.models.crawl_data import ImageRecord, LinkRecord
from src.utils.url_tools import normalize_url, same_domain

EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
SOCIAL_HOSTS = {
    "Facebook": "facebook.com", "Instagram": "instagram.com", "X (Twitter)": "twitter.com",
    "LinkedIn": "linkedin.com", "TikTok": "tiktok.com", "YouTube": "youtube.com",
    "Discord": "discord.", "Telegram": "t.me",
}


class HtmlParser:
    def parse(self, url: str, html: str) -> dict[str, object]:
        soup = BeautifulSoup(html, "lxml")
        title = soup.title.get_text(strip=True) if soup.title else ""
        text = soup.get_text(" ", strip=True)
        words = [word for word in re.split(r"\W+", text) if word]
        links = self._links(url, soup)
        images = self._images(url, soup)
        return {
            "title": title,
            "word_count": len(words),
            "links": links,
            "images": images,
            "resources": self._resources(url, soup),
            "emails": set(EMAIL_RE.findall(text)),
            "socials": self._socials(links),
            "soup": soup,
        }

    def _links(self, page_url: str, soup: BeautifulSoup) -> list[LinkRecord]:
        records: list[LinkRecord] = []
        for tag in soup.find_all("a", href=True):
            href = normalize_url(tag.get("href", ""), page_url)
            if not href:
                continue
            link_type = "Internal" if same_domain(page_url, href) else "External"
            records.append(LinkRecord(page_url, href, tag.get_text(" ", strip=True), link_type))
        return records

    def _images(self, page_url: str, soup: BeautifulSoup) -> list[ImageRecord]:
        records: list[ImageRecord] = []
        for tag in soup.find_all("img"):
            src = normalize_url(tag.get("src", ""), page_url)
            if src:
                records.append(ImageRecord(page_url, src, tag.get("alt", ""), tag.get("width", ""), tag.get("height", "")))
        return records

    def _resources(self, page_url: str, soup: BeautifulSoup) -> dict[str, list[str]]:
        data = {"CSS": [], "JavaScript": [], "Fonts": [], "Videos": [], "Documents": []}
        for tag in soup.find_all("link", href=True):
            href = normalize_url(tag["href"], page_url)
            rel = " ".join(tag.get("rel", [])).lower()
            if href and "stylesheet" in rel:
                data["CSS"].append(href)
            if href and any(ext in href.lower() for ext in (".woff", ".woff2", ".ttf")):
                data["Fonts"].append(href)
        for tag in soup.find_all("script", src=True):
            src = normalize_url(tag["src"], page_url)
            if src:
                data["JavaScript"].append(src)
        for tag in soup.find_all(["video", "source"], src=True):
            src = normalize_url(tag["src"], page_url)
            if src:
                data["Videos"].append(src)
        for tag in soup.find_all("a", href=True):
            href = normalize_url(tag["href"], page_url)
            if href and any(urlparse(href).path.lower().endswith(ext) for ext in (".pdf", ".doc", ".docx", ".xls", ".xlsx")):
                data["Documents"].append(href)
        return data

    def _socials(self, links: list[LinkRecord]) -> dict[str, set[str]]:
        found = {name: set() for name in SOCIAL_HOSTS}
        for link in links:
            lower = link.url.lower()
            for name, marker in SOCIAL_HOSTS.items():
                if marker in lower:
                    found[name].add(link.url)
        return found
