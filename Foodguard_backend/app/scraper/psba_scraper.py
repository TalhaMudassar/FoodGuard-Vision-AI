"""
PSBA (Punjab Sahulat Bazaars Authority) Scraper Engine.
Fetches, cleans, and structures live commodity rates from the official PSBA portal API.
Decoupled schema handler for PSBA categories: Vegetables, Fruits, Grains, Meat & Eggs, Pulses.
"""

import asyncio
import logging
import random
import re
from datetime import datetime, date
from typing import Optional, List, Dict, Any, Tuple
import httpx
from decouple import config

logger = logging.getLogger("foodguard.scraper.psba")

PSBA_API_BASE_URL = "https://psba.gop.pk:3000/api"
PSBA_PORTAL_URL = "https://psba.gop.pk/daily-rate-comparison"

DATAIMPULSE_PROXY_URL = config("DATAIMPULSE_PROXY_URL", default=config("PROXY_URL", default=None))

PSBA_CATEGORIES = [
    "Vegetables",
    "Fruits",
    "Grains",
    "Meat & Eggs",
    "Pulses"
]

PSBA_DEFAULT_ITEMS = [
    {"name": "Garlic", "category": "Vegetables", "unit": "kg"},
    {"name": "Kaddu", "category": "Vegetables", "unit": "kg"},
    {"name": "Lemon", "category": "Vegetables", "unit": "kg"},
    {"name": "Onion", "category": "Vegetables", "unit": "kg"},
    {"name": "Potato", "category": "Vegetables", "unit": "kg"},
    {"name": "Tomato", "category": "Vegetables", "unit": "kg"},
    {"name": "Apple", "category": "Fruits", "unit": "kg"},
    {"name": "Banana", "category": "Fruits", "unit": "dozen"},
    {"name": "Dates", "category": "Fruits", "unit": "kg"},
    {"name": "Guava", "category": "Fruits", "unit": "kg"},
    {"name": "Melon", "category": "Fruits", "unit": "kg"},
    {"name": "Atta 10 kg", "category": "Grains", "unit": "10kg"},
    {"name": "Garam Flour (Basin)", "category": "Grains", "unit": "kg"},
    {"name": "Sugar", "category": "Grains", "unit": "kg"},
    {"name": "Chicken", "category": "Meat & Eggs", "unit": "kg"},
    {"name": "Eggs", "category": "Meat & Eggs", "unit": "dozen"},
    {"name": "Garam Pulse", "category": "Pulses", "unit": "kg"},
    {"name": "Daal Chana", "category": "Pulses", "unit": "kg"},
    {"name": "Daal Moong", "category": "Pulses", "unit": "kg"},
    {"name": "Daal Mash", "category": "Pulses", "unit": "kg"},
    {"name": "Daal Masoor", "category": "Pulses", "unit": "kg"},
]

USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/123.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
]


def get_random_headers() -> Dict[str, str]:
    """Generates browser-like HTTP request headers with randomized User-Agent."""
    return {
        "User-Agent": random.choice(USER_AGENTS),
        "Accept": "application/json, text/plain, */*",
        "Accept-Language": "en-US,en;q=0.9",
        "Connection": "keep-alive",
        "Referer": PSBA_PORTAL_URL,
        "Origin": "https://psba.gop.pk",
    }


def get_psba_http_client(timeout: float = 25.0) -> httpx.AsyncClient:
    """
    Creates an httpx.AsyncClient configured with rotating proxy (e.g. DataImpulse)
    if specified in .env, otherwise connects directly.
    """
    proxy = config("DATAIMPULSE_PROXY_URL", default=config("PROXY_URL", default=None))
    if proxy:
        logger.info("[PSBA] Using rotating proxy for requests.")
        return httpx.AsyncClient(proxy=proxy, timeout=timeout, verify=False)
    return httpx.AsyncClient(timeout=timeout, verify=False)


def clean_numeric_price(val: Any) -> Optional[float]:
    """
    Cleans raw price values:
    - Strips non-numeric characters (commas, currency symbols, dashes).
    - Gracefully handles empty cells, dashes, or malformed strings.
    - Returns None if not a valid positive float.
    """
    if val is None:
        return None
    if isinstance(val, (int, float)):
        return float(val) if val > 0 else None

    raw_str = str(val).strip()
    if not raw_str or raw_str in ("-", "--", "N/A", "NA", "null", "None"):
        return None

    cleaned = re.sub(r"[^\d.]", "", raw_str).strip(".")
    if cleaned.count(".") > 1:
        parts = cleaned.split(".")
        cleaned = parts[0] + "." + "".join(parts[1:])

    try:
        num = float(cleaned)
        return num if num > 0 else None
    except ValueError:
        return None


async def fetch_psba_districts_list(client: httpx.AsyncClient) -> List[Dict[str, str]]:
    """
    Queries the official PSBA API to fetch all participating Punjab districts.
    Returns a list of dicts: [{'id': str, 'name': str}]
    """
    url = f"{PSBA_API_BASE_URL}/districts?forPrices=true"
    headers = get_random_headers()

    for attempt in range(1, 4):
        try:
            resp = await client.get(url, headers=headers, timeout=20.0)
            if resp.status_code == 200:
                body = resp.json()
                items = body if isinstance(body, list) else body.get("data", [])
                districts = []
                for d in items:
                    d_id = str(d.get("_id") or d.get("id", ""))
                    d_name = (d.get("name") or "").strip()
                    if d_id and d_name:
                        districts.append({"id": d_id, "name": d_name})
                if districts:
                    return districts
        except Exception as exc:
            logger.warning(f"[PSBA] Attempt {attempt} failed to fetch districts from {url}: {exc}")
            if attempt < 3:
                await asyncio.sleep(1.0 * attempt)

    # Fallback to general districts endpoint
    fallback_url = f"{PSBA_API_BASE_URL}/districts"
    try:
        resp = await client.get(fallback_url, headers=headers, timeout=20.0)
        if resp.status_code == 200:
            body = resp.json()
            items = body if isinstance(body, list) else body.get("data", [])
            return [
                {"id": str(d.get("_id") or d.get("id")), "name": (d.get("name") or "").strip()}
                for d in items
                if (d.get("_id") or d.get("id")) and d.get("name")
            ]
    except Exception as exc:
        logger.error(f"[PSBA] Fallback districts endpoint also failed: {exc}")

    return []


async def fetch_psba_prices_by_district(
    client: httpx.AsyncClient,
    psba_district_id: str,
) -> List[Dict[str, Any]]:
    """
    Fetches live commodity price records for a specific PSBA district ID.
    Returns list of raw price items.
    """
    url = f"{PSBA_API_BASE_URL}/public/prices?district={psba_district_id}"
    headers = get_random_headers()

    for attempt in range(1, 4):
        try:
            resp = await client.get(url, headers=headers, timeout=25.0)
            if resp.status_code == 200:
                body = resp.json()
                if isinstance(body, list):
                    return body
                elif isinstance(body, dict) and "data" in body:
                    return body["data"]
        except Exception as exc:
            logger.warning(f"[PSBA] Attempt {attempt} failed for district {psba_district_id}: {exc}")
            if attempt < 3:
                await asyncio.sleep(1.0 * attempt)

    return []


def parse_psba_raw_item(raw_item: Dict[str, Any]) -> Dict[str, Any]:
    """
    Normalizes a single PSBA API price item into database-ready fields.
    Extracts the 'product' object containing name, category, unit, image.
    """
    product = raw_item.get("product") or raw_item.get("commodity") or {}
    if isinstance(product, dict):
        name = product.get("name") or raw_item.get("name") or "Unknown"
        category = product.get("category") or raw_item.get("category")
        unit = product.get("unit") or raw_item.get("unit") or "kg"
        image_url = product.get("image") or product.get("imageUrl")
    else:
        name = str(product) if product else raw_item.get("name", "Unknown")
        category = raw_item.get("category")
        unit = raw_item.get("unit") or "kg"
        image_url = None

    category = str(category).strip() if category else "Vegetables"
    psba_price = clean_numeric_price(
        raw_item.get("psbaPrice") or raw_item.get("price") or raw_item.get("psbaRate")
    )
    market_price = clean_numeric_price(
        raw_item.get("marketPrice") or raw_item.get("openMarketPrice") or raw_item.get("marketRate")
    )

    return {
        "commodity_name": str(name).strip(),
        "category": category,
        "unit": str(unit).strip(),
        "psba_price": psba_price,
        "open_market_price": market_price,
        "image_url": image_url,
        "date_str": raw_item.get("date"),
    }
