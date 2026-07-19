from __future__ import annotations

from bs4 import BeautifulSoup


class SeoAnalyzer:
    def analyze(self, soup: BeautifulSoup, page: dict[str, object]) -> dict[str, object]:
        title = str(page.get("title", ""))
        description_tag = soup.find("meta", attrs={"name": "description"})
        description = description_tag.get("content", "") if description_tag else ""
        h1 = [tag.get_text(" ", strip=True) for tag in soup.find_all("h1")]
        h2 = [tag.get_text(" ", strip=True) for tag in soup.find_all("h2")]
        canonical = soup.find("link", rel="canonical")
        robots = soup.find("meta", attrs={"name": "robots"})
        og = bool(soup.find("meta", property=lambda value: value and value.startswith("og:")))
        twitter = bool(soup.find("meta", attrs={"name": lambda value: value and value.startswith("twitter:")}))
        structured = bool(soup.find("script", type="application/ld+json"))
        issues = self._issues(title, description, h1, int(page.get("word_count", 0)), int(page.get("missing_alt", 0)))
        score = max(0, 100 - sum({"Critical": 15, "Warning": 7, "Info": 2}[i["severity"]] for i in issues))
        return {
            "title": title, "title_length": len(title), "meta_description": description,
            "description_length": len(description), "h1": h1, "h2": h2,
            "canonical": canonical.get("href", "") if canonical else "",
            "meta_robots": robots.get("content", "") if robots else "", "open_graph": og,
            "twitter_cards": twitter, "structured_data": structured, "issues": issues, "score": score,
        }

    def _issues(self, title: str, description: str, h1: list[str], word_count: int, missing_alt: int) -> list[dict[str, str]]:
        issues: list[dict[str, str]] = []
        if not title:
            issues.append({"severity": "Critical", "issue": "Missing page title", "recommendation": "Add a unique, descriptive title tag."})
        elif len(title) > 60:
            issues.append({"severity": "Warning", "issue": "Title is longer than 60 characters", "recommendation": "Shorten the title for search result readability."})
        if not description:
            issues.append({"severity": "Warning", "issue": "Missing meta description", "recommendation": "Add a concise meta description."})
        if len(h1) != 1:
            issues.append({"severity": "Warning", "issue": "Page should have exactly one H1", "recommendation": "Use one primary H1 heading."})
        if word_count < 250:
            issues.append({"severity": "Info", "issue": "Low word count", "recommendation": "Add useful content where appropriate."})
        if missing_alt:
            issues.append({"severity": "Warning", "issue": f"{missing_alt} images missing ALT text", "recommendation": "Add meaningful ALT text to informative images."})
        return issues
