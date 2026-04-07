from __future__ import annotations

import json
import re
from pathlib import Path
from urllib.parse import urljoin, urlparse

import pandas as pd
import requests
import yaml
from bs4 import BeautifulSoup

from src.scrape.helpers import clean_text, get_scrape_date


HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0 Safari/537.36"
    )
}

POSTCODE_RE = re.compile(r"\b([A-Z]{1,2}\d[A-Z\d]?\s?\d[A-Z]{2})\b", re.I)
PHONE_RE = re.compile(r"(\+44\s?\(?0?\)?[\d\s]{8,}|0\d{2,5}\s?\d{3,4}\s?\d{3,4})")


def load_config(config_path: str = "config/onthemarket_agents.yaml") -> dict:
    with open(config_path, "r", encoding="utf-8") as file:
        return yaml.safe_load(file)


def get_soup(url: str) -> BeautifulSoup:
    response = requests.get(url, headers=HEADERS, timeout=30)
    response.raise_for_status()
    return BeautifulSoup(response.text, "lxml")


def make_absolute_url(base_url: str, link: str | None) -> str:
    if not link:
        return ""
    return urljoin(base_url, link)


def is_branch_profile_url(url: str) -> bool:
    parsed = urlparse(url)
    path = parsed.path.rstrip("/").lower()

    if "/agents/branch/" not in path:
        return False

    tail = path.split("/agents/branch/", 1)[-1]
    parts = [p for p in tail.split("/") if p]
    return len(parts) == 1


def extract_postcode(text: str) -> str:
    match = POSTCODE_RE.search(text)
    return match.group(1).upper().strip() if match else ""


def extract_phone(text: str) -> str:
    matches = PHONE_RE.findall(text)
    if not matches:
        return ""

    for match in matches:
        phone = clean_text(match)
        digits = re.sub(r"\D", "", phone)
        if len(digits) >= 10:
            return phone

    return ""


def split_name_and_city(title: str) -> tuple[str, str]:
    title = clean_text(title)
    if " - " in title:
        left, right = title.split(" - ", 1)
        return clean_text(left), clean_text(right)
    return title, ""


def infer_business_type(card_text: str, business_name: str) -> str:
    lowered = f"{business_name} {card_text}".lower()

    has_sale = any(term in lowered for term in [
        "properties for sale",
        "for sale",
        "sales",
        "estate agent",
        "estate agents",
    ])

    has_rent = any(term in lowered for term in [
        "properties to rent",
        "to rent",
        "to let",
        "letting",
        "lettings",
        "letting agent",
        "letting agents",
    ])

    if has_sale and has_rent:
        return "Estate & Letting Agents"
    if has_rent:
        return "Letting Agents"
    if has_sale:
        return "Estate Agents"

    name_lower = business_name.lower()
    if "letting" in name_lower or "lettings" in name_lower:
        return "Letting Agents"
    if "estate" in name_lower or "sales" in name_lower:
        return "Estate Agents"

    return "Unknown"


def parse_next_data_agent(soup: BeautifulSoup) -> dict:
    script = soup.find("script", id="__NEXT_DATA__")
    if not script:
        return {}

    try:
        payload = json.loads(script.string or script.get_text())
    except json.JSONDecodeError:
        return {}

    return payload.get("props", {}).get("initialReduxState", {}).get("agent", {}) or {}


def split_address(address_raw: str) -> tuple[str, str, str]:
    lines = [clean_text(line.strip(" ,")) for line in str(address_raw or "").splitlines()]
    lines = [line for line in lines if line]

    if not lines:
        return "", "", ""

    postcode = ""
    city = ""

    if extract_postcode(lines[-1]):
        postcode = extract_postcode(lines[-1])
        if len(lines) >= 2:
            city = lines[-2]
    else:
        postcode = extract_postcode(" ".join(lines))
        city = lines[-1]

    return ", ".join(lines), city, postcode


def infer_business_type_from_agent(agent: dict, business_name: str) -> str:
    has_sale = bool(agent.get("resale?") or agent.get("sale") or agent.get("search-for-sale-url"))
    has_rent = bool(agent.get("lettings?") or agent.get("search-to-rent-url"))

    if has_sale and has_rent:
        return "Estate & Letting Agents"
    if has_rent:
        return "Letting Agents"
    if has_sale:
        return "Estate Agents"

    return infer_business_type("", business_name)


def extract_email_from_detail_soup(soup: BeautifulSoup) -> str:
    for anchor in soup.select('a[href^="mailto:"]'):
        email = clean_text(anchor.get("href", "")).removeprefix("mailto:")
        if email:
            return email
    return ""


def scrape_branch_detail(detail_url: str, fallback_name: str, fallback_city: str) -> dict:
    soup = get_soup(detail_url)
    agent = parse_next_data_agent(soup)

    structured_name = clean_text(agent.get("name"))
    business_name, title_city = split_name_and_city(structured_name or fallback_name)

    address_raw, address_city, address_postcode = split_address(agent.get("address", ""))
    postcode = clean_text(agent.get("postcode")) or address_postcode
    phone = clean_text(agent.get("telephone")) or extract_phone(clean_text(soup.get_text(" ", strip=True)))
    website = make_absolute_url(detail_url, clean_text(agent.get("website-redirect-url")))
    email = extract_email_from_detail_soup(soup)
    description = clean_text(BeautifulSoup(agent.get("description", ""), "lxml").get_text(" ", strip=True))

    return {
        "business_name": business_name or fallback_name,
        "business_type": infer_business_type_from_agent(agent, business_name or fallback_name),
        "address_raw": address_raw,
        "city": title_city or fallback_city or address_city,
        "postcode": postcode,
        "phone": phone,
        "email": email,
        "website": website,
        "description": description,
    }


def scrape_directory_page(page_url: str) -> list[dict]:
    soup = get_soup(page_url)
    records = []
    seen = set()

    for anchor in soup.select("h3 a[href]"):
        href = anchor.get("href", "").strip()
        full_url = make_absolute_url(page_url, href)

        if not is_branch_profile_url(full_url):
            continue
        if full_url in seen:
            continue

        title = clean_text(anchor.get_text(" ", strip=True))
        if not title:
            continue

        business_name, city = split_name_and_city(title)

        records.append({
            "business_name": business_name,
            "business_type": infer_business_type(title, business_name),
            "address_raw": "",
            "city": city,
            "region": "West Midlands",
            "postcode": "",
            "phone": "",
            "email": "",
            "website": "",
            "listing_url": full_url,
            "source_name": "OnTheMarket",
            "description": "",
            "scrape_date": get_scrape_date(),
        })

        seen.add(full_url)

    return records


def save_raw_data(records: list[dict], output_path: str) -> None:
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(records).to_csv(output_path, index=False)


def main() -> None:
    config = load_config()
    all_rows = []

    for page in range(config["start_page"], config["end_page"] + 1):
        url = config["base_url"].format(page=page)
        page_rows = scrape_directory_page(url)
        print(f"Page {page}: {len(page_rows)} rows")
        all_rows.extend(page_rows)

    if not all_rows:
        print("No rows scraped.")
        return

    df = pd.DataFrame(all_rows)
    df = df.drop_duplicates(subset=["listing_url"], keep="first")

    enriched_rows = []

    for idx, row in enumerate(df.to_dict(orient="records"), start=1):
        try:
            detail_values = scrape_branch_detail(
                row["listing_url"],
                row["business_name"],
                row["city"],
            )
            row.update({key: value for key, value in detail_values.items() if value})
        except Exception as exc:
            print(f"Detail scrape failed for {row['listing_url']}: {exc}")

        enriched_rows.append(row)

        if idx % 25 == 0:
            print(f"Processed {idx}/{len(df)} branch pages")

    out_df = pd.DataFrame(enriched_rows)
    save_raw_data(out_df.to_dict(orient="records"), config["output_raw_csv"])

    print(f"Saved {len(out_df)} raw records to {config['output_raw_csv']}")
    print("\nBusiness type counts:")
    print(out_df["business_type"].value_counts(dropna=False))
    print("\nRows with phone:", (out_df["phone"] != "").sum())
    print("Rows with postcode:", (out_df["postcode"] != "").sum())


if __name__ == "__main__":
    main()
