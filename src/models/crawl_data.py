from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(slots=True)
class ImageRecord:
    page_url: str
    image_url: str
    alt: str
    width: str = ""
    height: str = ""
    size: str = "Unknown"


@dataclass(slots=True)
class LinkRecord:
    page_url: str
    url: str
    anchor: str
    link_type: str
    status: str = "Unchecked"


@dataclass(slots=True)
class PageRecord:
    url: str
    status_code: int
    title: str
    depth: int
    response_time: float
    content_type: str
    word_count: int
    headers: dict[str, str] = field(default_factory=dict)
    html: str = ""
    internal_links: list[LinkRecord] = field(default_factory=list)
    external_links: list[LinkRecord] = field(default_factory=list)
    images: list[ImageRecord] = field(default_factory=list)
    resources: dict[str, list[str]] = field(default_factory=dict)
    emails: set[str] = field(default_factory=set)
    socials: dict[str, set[str]] = field(default_factory=dict)
    seo: dict[str, Any] = field(default_factory=dict)
    security: dict[str, str] = field(default_factory=dict)


@dataclass(slots=True)
class CrawlSettings:
    max_threads: int = 10
    timeout: int = 20
    max_depth: int = 2
    max_pages: int = 100
    user_agent: str = "SEO Inspector Pro/1.0"
    respect_robots: bool = False
