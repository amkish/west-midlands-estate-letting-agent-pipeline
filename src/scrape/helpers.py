from __future__ import annotations

import re
from datetime import datetime
from urllib.parse import urljoin


BAD_WEBSITE_PATTERNS = [
    "openstreetmap.org",
    "estateagentregister.co.uk",
    "secret-bases.co.uk",
    "copyright",
    "facebook.com",
    "twitter.com",
    "x.com",
    "instagram.com",
    "linkedin.com",
    "youtube.com",
]

def clean_text(value: str | None) -> str:
    if value is None:
        return ""
    value = str(value).strip()
    if value.lower() in {"nan", "none", "null"}:
        return ""
    return re.sub(r"\s+", " ", value).strip()


def make_absolute_url(base_url: str, link: str | None) -> str:
    if not link:
        return ""
    return urljoin(base_url, link)


def get_scrape_date() -> str:
    return datetime.now().strftime("%Y-%m-%d")


def normalise_phone(phone: str | None) -> str:
    phone = clean_text(phone)
    if not phone:
        return ""
    cleaned = re.sub(r"[^\d+]", "", phone)
    return cleaned.strip()


def normalise_website(url: str | None) -> str:
    url = clean_text(url)
    if not url:
        return ""

    if not url.startswith(("http://", "https://")):
        url = f"https://{url}"

    url = url.rstrip("/")

    lowered = url.lower()
    if any(pattern in lowered for pattern in BAD_WEBSITE_PATTERNS):
        return ""

    return url