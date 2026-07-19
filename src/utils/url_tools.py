from __future__ import annotations

from urllib.parse import urldefrag, urljoin, urlparse

import tldextract
import validators


def normalize_url(url: str, base_url: str | None = None) -> str | None:
    candidate = urljoin(base_url, url.strip()) if base_url else url.strip()
    candidate, _ = urldefrag(candidate)
    parsed = urlparse(candidate)
    if parsed.scheme not in {"http", "https"} or not validators.url(candidate):
        return None
    return candidate.rstrip("/") if parsed.path == "/" else candidate


def same_domain(left: str, right: str) -> bool:
    l_ext = tldextract.extract(left)
    r_ext = tldextract.extract(right)
    return (l_ext.domain, l_ext.suffix) == (r_ext.domain, r_ext.suffix)
