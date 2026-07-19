from __future__ import annotations


class SecurityAnalyzer:
    def analyze(self, url: str, headers: dict[str, str]) -> dict[str, str]:
        lower = {key.lower(): value for key, value in headers.items()}
        return {
            "HTTPS": "Enabled" if url.startswith("https://") else "Not enabled",
            "HSTS": lower.get("strict-transport-security", "Missing"),
            "Content Security Policy": lower.get("content-security-policy", "Missing"),
            "X-Frame-Options": lower.get("x-frame-options", "Missing"),
            "X-XSS-Protection": lower.get("x-xss-protection", "Missing"),
            "Permissions Policy": lower.get("permissions-policy", "Missing"),
            "Referrer Policy": lower.get("referrer-policy", "Missing"),
            "Server Header": lower.get("server", "Not disclosed"),
        }
