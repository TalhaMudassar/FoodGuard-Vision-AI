"""
AMIS (Agricultural Marketing Information Service - amis.pk) Scraper Engine.
Contains:
1. Complete Punjab 36-district to Tehsil / Market City mapping matrix with verified amis.pk IDs.
2. Complete 136 canonical AMIS commodities metadata.
3. Asynchronous HTTP fetching with exponential backoff and randomized headers.
4. Robust BeautifulSoup HTML table parser with numeric cleaning and unit handling.
"""

import asyncio
import logging
import random
import re
from datetime import datetime, date
from typing import Optional, List, Dict, Any, Tuple
import httpx
from bs4 import BeautifulSoup

from decouple import config

logger = logging.getLogger("foodguard.scraper.amis")

DATAIMPULSE_PROXY_URL = config("DATAIMPULSE_PROXY_URL", default=config("PROXY_URL", default=None))
AMIS_REQUEST_DELAY = config("AMIS_REQUEST_DELAY", default=1.5, cast=float)


def get_amis_http_client(timeout: float = 30.0) -> httpx.AsyncClient:
    """
    Creates an httpx.AsyncClient configured with rotating proxy (e.g. DataImpulse)
    if specified in .env, otherwise connects directly.
    """
    proxy = config("DATAIMPULSE_PROXY_URL", default=config("PROXY_URL", default=None))
    if proxy:
        logger.info("[AMIS] Using rotating proxy (DataImpulse) for scraping requests.")
        return httpx.AsyncClient(proxy=proxy, timeout=timeout, verify=False)
    return httpx.AsyncClient(timeout=timeout)


AMIS_BASE_URL = "http://www.amis.pk/ViewPrices.aspx?searchType=1&commodityId={id}"

USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/123.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
]

# --------------------------------------------------------------------------
# Punjab 36 Administrative Districts & Tehsils / Market Cities Mapping Matrix
# --------------------------------------------------------------------------
PUNJAB_DISTRICTS_MATRIX = [
    {
        "district": "Attock",
        "tehsils": [
            {"name": "Hasanabdal", "commodity_id_param": 99, "is_hq": True},
            {"name": "Hazro", "commodity_id_param": 126, "is_hq": False},
        ]
    },
    {
        "district": "Bahawalnagar",
        "tehsils": [
            {"name": "BahawalNagar", "commodity_id_param": 27, "is_hq": True},
            {"name": "Chistian", "commodity_id_param": 30, "is_hq": False},
            {"name": "Fortabas", "commodity_id_param": 85, "is_hq": False},
            {"name": "HaroonAbad", "commodity_id_param": 29, "is_hq": False},
            {"name": "Minchanabad", "commodity_id_param": 139, "is_hq": False},
        ]
    },
    {
        "district": "Bahawalpur",
        "tehsils": [
            {"name": "BahawalPur", "commodity_id_param": 20, "is_hq": True},
            {"name": "AhmadPurEast", "commodity_id_param": 52, "is_hq": False},
            {"name": "HasalPur", "commodity_id_param": 53, "is_hq": False},
            {"name": "Yazman", "commodity_id_param": 76, "is_hq": False},
            {"name": "Khairpurtamewali", "commodity_id_param": 138, "is_hq": False},
        ]
    },
    {
        "district": "Bhakkar",
        "tehsils": [
            {"name": "Bhakhar", "commodity_id_param": 9, "is_hq": True},
            {"name": "Kalurkot", "commodity_id_param": 84, "is_hq": False},
        ]
    },
    {
        "district": "Chakwal",
        "tehsils": [
            {"name": "Chakwal", "commodity_id_param": 59, "is_hq": True},
            {"name": "ChuaSaidanShah", "commodity_id_param": 89, "is_hq": False},
            {"name": "TalaGang", "commodity_id_param": 87, "is_hq": False},
        ]
    },
    {
        "district": "Chiniot",
        "tehsils": [
            {"name": "Chiniot", "commodity_id_param": 81, "is_hq": True},
            {"name": "Lalian", "commodity_id_param": 101, "is_hq": False},
        ]
    },
    {
        "district": "DGKhan",
        "tehsils": [
            {"name": "DGKhan", "commodity_id_param": 36, "is_hq": True},
            {"name": "KotChutta", "commodity_id_param": 54, "is_hq": False},
            {"name": "Taunsasharif", "commodity_id_param": 140, "is_hq": False},
        ]
    },
    {
        "district": "Faisalabad",
        "tehsils": [
            {"name": "Faisalabad", "commodity_id_param": 2, "is_hq": True},
            {"name": "ChackJhumra", "commodity_id_param": 72, "is_hq": False},
            {"name": "Jaranwala", "commodity_id_param": 25, "is_hq": False},
            {"name": "Summandri", "commodity_id_param": 73, "is_hq": False},
            {"name": "Mamunkanjan", "commodity_id_param": 75, "is_hq": False},
            {"name": "Tandlianwala", "commodity_id_param": 74, "is_hq": False},
        ]
    },
    {
        "district": "Gujranwala",
        "tehsils": [
            {"name": "Gujranwala", "commodity_id_param": 3, "is_hq": True},
            {"name": "AliPurChatta", "commodity_id_param": 88, "is_hq": False},
            {"name": "Eminabad", "commodity_id_param": 91, "is_hq": False},
            {"name": "Ghakhar", "commodity_id_param": 118, "is_hq": False},
            {"name": "Noshehrawirkan", "commodity_id_param": 120, "is_hq": False},
            {"name": "Qiladedarsingh", "commodity_id_param": 119, "is_hq": False},
            {"name": "Kamoke", "commodity_id_param": 80, "is_hq": False},
            {"name": "Wazirabad", "commodity_id_param": 105, "is_hq": False},
        ]
    },
    {
        "district": "Gujrat",
        "tehsils": [
            {"name": "Gujrat", "commodity_id_param": 17, "is_hq": True},
            {"name": "Dinga", "commodity_id_param": 122, "is_hq": False},
            {"name": "JalalPurJattan", "commodity_id_param": 42, "is_hq": False},
            {"name": "LalaMusa", "commodity_id_param": 39, "is_hq": False},
            {"name": "Sraialamgir", "commodity_id_param": 127, "is_hq": False},
        ]
    },
    {
        "district": "Hafizabad",
        "tehsils": [
            {"name": "Hafizabad", "commodity_id_param": 104, "is_hq": True},
            {"name": "Sukheke", "commodity_id_param": 107, "is_hq": False},
            {"name": "Pindibhattian", "commodity_id_param": 106, "is_hq": False},
        ]
    },
    {
        "district": "Jhang",
        "tehsils": [
            {"name": "Jhang", "commodity_id_param": 64, "is_hq": True},
            {"name": "Shahjewana", "commodity_id_param": 135, "is_hq": False},
            {"name": "Shorkot", "commodity_id_param": 82, "is_hq": False},
        ]
    },
    {
        "district": "Jhelum",
        "tehsils": [
            {"name": "Jhelum", "commodity_id_param": 60, "is_hq": True},
            {"name": "Pinanwal", "commodity_id_param": 128, "is_hq": False},
        ]
    },
    {
        "district": "Kasur",
        "tehsils": [
            {"name": "Kasur", "commodity_id_param": 11, "is_hq": True},
            {"name": "Chunian", "commodity_id_param": 37, "is_hq": False},
            {"name": "Kanganpur", "commodity_id_param": 116, "is_hq": False},
            {"name": "Khudian", "commodity_id_param": 117, "is_hq": False},
            {"name": "Kotradhakishan", "commodity_id_param": 115, "is_hq": False},
            {"name": "Patoki", "commodity_id_param": 23, "is_hq": False},
            {"name": "PhoolNagar", "commodity_id_param": 38, "is_hq": False},
        ]
    },
    {
        "district": "Khanewal",
        "tehsils": [
            {"name": "Khanewal", "commodity_id_param": 18, "is_hq": True},
            {"name": "Abdulhakim", "commodity_id_param": 95, "is_hq": False},
            {"name": "Jahanian", "commodity_id_param": 49, "is_hq": False},
            {"name": "KabirWala", "commodity_id_param": 22, "is_hq": False},
            {"name": "KachaKhu", "commodity_id_param": 51, "is_hq": False},
            {"name": "MianChannu", "commodity_id_param": 50, "is_hq": False},
        ]
    },
    {
        "district": "Khushab",
        "tehsils": [
            {"name": "Jauharabad", "commodity_id_param": 131, "is_hq": True},
            {"name": "Mithatiwana", "commodity_id_param": 132, "is_hq": False},
            {"name": "Quaidabad", "commodity_id_param": 133, "is_hq": False},
        ]
    },
    {
        "district": "Lahore",
        "tehsils": [
            {"name": "Lahore", "commodity_id_param": 1, "is_hq": True},
            {"name": "Kotlakhpat", "commodity_id_param": 111, "is_hq": False},
            {"name": "Lahore(Singhpura)", "commodity_id_param": 110, "is_hq": False},
            {"name": "MultanRoadLahore", "commodity_id_param": 109, "is_hq": False},
            {"name": "Raiwind", "commodity_id_param": 98, "is_hq": False},
        ]
    },
    {
        "district": "Layyah",
        "tehsils": [
            {"name": "Layyah", "commodity_id_param": 16, "is_hq": True},
            {"name": "Fatehpur", "commodity_id_param": 77, "is_hq": False},
        ]
    },
    {
        "district": "Lodhran",
        "tehsils": [
            {"name": "Lodhran", "commodity_id_param": 28, "is_hq": True},
            {"name": "DunyaPur", "commodity_id_param": 35, "is_hq": False},
            {"name": "Kahrorpacca", "commodity_id_param": 33, "is_hq": False},
        ]
    },
    {
        "district": "MandiBahaudin",
        "tehsils": [
            {"name": "MandiBahaudin", "commodity_id_param": 41, "is_hq": True},
            {"name": "Malakwal", "commodity_id_param": 121, "is_hq": False},
        ]
    },
    {
        "district": "Mianwali",
        "tehsils": [
            {"name": "Mianwali", "commodity_id_param": 62, "is_hq": True},
            {"name": "Piplan", "commodity_id_param": 134, "is_hq": False},
        ]
    },
    {
        "district": "Multan",
        "tehsils": [
            {"name": "Multan", "commodity_id_param": 7, "is_hq": True},
            {"name": "Jalalpurpirwala", "commodity_id_param": 48, "is_hq": False},
            {"name": "ShujaAbad", "commodity_id_param": 47, "is_hq": False},
            {"name": "Qadirpurrawan", "commodity_id_param": 136, "is_hq": False},
        ]
    },
    {
        "district": "Muzaffargarh",
        "tehsils": [
            {"name": "MuzafarGhar", "commodity_id_param": 19, "is_hq": True},
            {"name": "Alipur", "commodity_id_param": 141, "is_hq": False},
            {"name": "KotAdu", "commodity_id_param": 68, "is_hq": False},
            {"name": "ShahrSultan", "commodity_id_param": 55, "is_hq": False},
        ]
    },
    {
        "district": "Nankana Sb.",
        "tehsils": [
            {"name": "Nankana", "commodity_id_param": 70, "is_hq": True},
            {"name": "Warberten", "commodity_id_param": 100, "is_hq": False},
            {"name": "Sanglahill", "commodity_id_param": 97, "is_hq": False},
        ]
    },
    {
        "district": "Narowal",
        "tehsils": [
            {"name": "Narowal", "commodity_id_param": 58, "is_hq": True},
            {"name": "Badomalhi", "commodity_id_param": 124, "is_hq": False},
            {"name": "Shakargarh", "commodity_id_param": 125, "is_hq": False},
        ]
    },
    {
        "district": "Okara",
        "tehsils": [
            {"name": "Okara", "commodity_id_param": 4, "is_hq": True},
            {"name": "Basirpur", "commodity_id_param": 103, "is_hq": False},
            {"name": "Depalpur", "commodity_id_param": 79, "is_hq": False},
            {"name": "Havelilakha", "commodity_id_param": 102, "is_hq": False},
            {"name": "HujraShahmuqeem", "commodity_id_param": 92, "is_hq": False},
            {"name": "RenalaKhurd", "commodity_id_param": 69, "is_hq": False},
        ]
    },
    {
        "district": "Pakpattan",
        "tehsils": [
            {"name": "PakPattan", "commodity_id_param": 26, "is_hq": True},
            {"name": "ArifWala", "commodity_id_param": 24, "is_hq": False},
        ]
    },
    {
        "district": "RahimYarKhan",
        "tehsils": [
            {"name": "RahimYarKhan", "commodity_id_param": 8, "is_hq": True},
            {"name": "Khanpur", "commodity_id_param": 67, "is_hq": False},
            {"name": "LiaqatPur", "commodity_id_param": 71, "is_hq": False},
            {"name": "SadiqAbad", "commodity_id_param": 66, "is_hq": False},
        ]
    },
    {
        "district": "Rajanpur",
        "tehsils": [
            {"name": "RajanPur", "commodity_id_param": 63, "is_hq": True},
            {"name": "JamPur", "commodity_id_param": 56, "is_hq": False},
        ]
    },
    {
        "district": "Rawalpindi",
        "tehsils": [
            {"name": "Rawalpindi", "commodity_id_param": 6, "is_hq": True},
            {"name": "GujarKhan", "commodity_id_param": 31, "is_hq": False},
        ]
    },
    {
        "district": "Sahiwal",
        "tehsils": [
            {"name": "Sahiwal", "commodity_id_param": 13, "is_hq": True},
            {"name": "Chichawatni", "commodity_id_param": 34, "is_hq": False},
            {"name": "Kassowal", "commodity_id_param": 137, "is_hq": False},
        ]
    },
    {
        "district": "Sargodha",
        "tehsils": [
            {"name": "Sargodha", "commodity_id_param": 5, "is_hq": True},
            {"name": "Bhalwal", "commodity_id_param": 10, "is_hq": False},
            {"name": "Kotmoman", "commodity_id_param": 142, "is_hq": False},
            {"name": "Phularwan", "commodity_id_param": 129, "is_hq": False},
            {"name": "Sillanwali", "commodity_id_param": 94, "is_hq": False},
        ]
    },
    {
        "district": "Sheikhupura",
        "tehsils": [
            {"name": "Sheikhupura", "commodity_id_param": 78, "is_hq": True},
            {"name": "Farooqabad", "commodity_id_param": 90, "is_hq": False},
            {"name": "Mananwala", "commodity_id_param": 114, "is_hq": False},
            {"name": "Muridke", "commodity_id_param": 83, "is_hq": False},
            {"name": "Narangmandi", "commodity_id_param": 108, "is_hq": False},
            {"name": "Safdarabad", "commodity_id_param": 113, "is_hq": False},
        ]
    },
    {
        "district": "Sialkot",
        "tehsils": [
            {"name": "Sialkot", "commodity_id_param": 57, "is_hq": True},
            {"name": "Daska", "commodity_id_param": 43, "is_hq": False},
            {"name": "Pasroor", "commodity_id_param": 96, "is_hq": False},
            {"name": "Sambrial", "commodity_id_param": 123, "is_hq": False},
        ]
    },
    {
        "district": "TTSing",
        "tehsils": [
            {"name": "TTSingh", "commodity_id_param": 21, "is_hq": True},
            {"name": "Gojra", "commodity_id_param": 44, "is_hq": False},
            {"name": "Kamalia", "commodity_id_param": 45, "is_hq": False},
            {"name": "PirMahal", "commodity_id_param": 46, "is_hq": False},
        ]
    },
    {
        "district": "Vehari",
        "tehsils": [
            {"name": "Vehari", "commodity_id_param": 14, "is_hq": True},
            {"name": "Burewala", "commodity_id_param": 15, "is_hq": False},
            {"name": "Mailsi", "commodity_id_param": 32, "is_hq": False},
        ]
    },
]

# --------------------------------------------------------------------------
# AMIS 136 Canonical Commodities
# --------------------------------------------------------------------------
AMIS_COMMODITIES_LIST = [
    # Grains (1 - 46)
    {"id": 1, "name": "Wheat", "category": "Grains", "unit": "Kg / 100Kg"},
    {"id": 2, "name": "Rice Basmati Super (New)", "category": "Grains", "unit": "Kg / 100Kg"},
    {"id": 3, "name": "Rice (IRRI)", "category": "Grains", "unit": "Kg / 100Kg"},
    {"id": 4, "name": "Paddy Basmati", "category": "Grains", "unit": "Kg / 100Kg"},
    {"id": 5, "name": "Paddy (IRRI)", "category": "Grains", "unit": "Kg / 100Kg"},
    {"id": 6, "name": "Sugar", "category": "Grains", "unit": "Kg / 100Kg"},
    {"id": 7, "name": "Gram White Bareek", "category": "Grains", "unit": "Kg / 100Kg"},
    {"id": 8, "name": "Gram Black Bareek", "category": "Grains", "unit": "Kg / 100Kg"},
    {"id": 9, "name": "Gram Pulse(Bareek)", "category": "Grains", "unit": "Kg / 100Kg"},
    {"id": 10, "name": "Moong", "category": "Grains", "unit": "Kg / 100Kg"},
    {"id": 11, "name": "Moong Pulse Kori", "category": "Grains", "unit": "Kg / 100Kg"},
    {"id": 12, "name": "Mash", "category": "Grains", "unit": "Kg / 100Kg"},
    {"id": 13, "name": "Mash Pulse(Imported) washed", "category": "Grains", "unit": "Kg / 100Kg"},
    {"id": 14, "name": "Masoor Whole(local)", "category": "Grains", "unit": "Kg / 100Kg"},
    {"id": 15, "name": "Masoor Pulse(local) Bareek", "category": "Grains", "unit": "Kg / 100Kg"},
    {"id": 16, "name": "Maize", "category": "Grains", "unit": "Kg / 100Kg"},
    {"id": 17, "name": "Millet", "category": "Grains", "unit": "Kg / 100Kg"},
    {"id": 18, "name": "Sorghum", "category": "Grains", "unit": "Kg / 100Kg"},
    {"id": 19, "name": "RapeSeed (Torya)", "category": "Grains", "unit": "Kg / 100Kg"},
    {"id": 20, "name": "Red Chilli Whole (Dry)", "category": "Grains", "unit": "Kg / 100Kg"},
    {"id": 21, "name": "Seed Cotton(Phutti)", "category": "Grains", "unit": "Kg / 100Kg"},
    {"id": 22, "name": "Banola", "category": "Grains", "unit": "Kg / 100Kg"},
    {"id": 23, "name": "Banola Cake", "category": "Grains", "unit": "Kg / 100Kg"},
    {"id": 24, "name": "Green Fodder", "category": "Grains", "unit": "Kg / 100Kg"},
    {"id": 25, "name": "Wheat Straw", "category": "Grains", "unit": "Kg / 100Kg"},
    {"id": 26, "name": "Rice Basmati Super (Old)", "category": "Grains", "unit": "Kg / 100Kg"},
    {"id": 27, "name": "Rice Basmati (385)", "category": "Grains", "unit": "Kg / 100Kg"},
    {"id": 28, "name": "Groundnut", "category": "Grains", "unit": "Kg / 100Kg"},
    {"id": 29, "name": "Jaggery (گڑ)", "category": "Grains", "unit": "Kg / 100Kg"},
    {"id": 30, "name": "Mash Pulse(local)", "category": "Grains", "unit": "Kg / 100Kg"},
    {"id": 31, "name": "Gram White(Imported) Mota", "category": "Grains", "unit": "Kg / 100Kg"},
    {"id": 32, "name": "Masoor Whole (Imported)", "category": "Grains", "unit": "Kg / 100Kg"},
    {"id": 33, "name": "Masoor Pulse (Imported) Moti", "category": "Grains", "unit": "Kg / 100Kg"},
    {"id": 34, "name": "Gram Flour (بیسن)", "category": "Grains", "unit": "Kg / 100Kg"},
    {"id": 35, "name": "Paddy Kainat", "category": "Grains", "unit": "Kg / 100Kg"},
    {"id": 36, "name": "Rice Kainat (New)", "category": "Grains", "unit": "Kg / 100Kg"},
    {"id": 37, "name": "Sunflower", "category": "Grains", "unit": "Kg / 100Kg"},
    {"id": 38, "name": "Canola", "category": "Grains", "unit": "Kg / 100Kg"},
    {"id": 39, "name": "Sesame(تل)", "category": "Grains", "unit": "Kg / 100Kg"},
    {"id": 40, "name": "Mustard seed", "category": "Grains", "unit": "Kg / 100Kg"},
    {"id": 41, "name": "Brown Sugar(شکر)", "category": "Grains", "unit": "Kg / 100Kg"},
    {"id": 42, "name": "Barley(جو)", "category": "Grains", "unit": "Kg / 100Kg"},
    {"id": 43, "name": "Gram Pulse(Moti)", "category": "Grains", "unit": "Kg / 100Kg"},
    {"id": 44, "name": "Mash Pulse(imported) Unwashed", "category": "Grains", "unit": "Kg / 100Kg"},
    {"id": 45, "name": "Gram Black Mota", "category": "Grains", "unit": "Kg / 100Kg"},
    {"id": 46, "name": "Rice Kainat Old", "category": "Grains", "unit": "Kg / 100Kg"},

    # Vegetables (47 - 86)
    {"id": 47, "name": "Potato Fresh", "category": "Vegetables", "unit": "Kg / 100Kg"},
    {"id": 48, "name": "Potato Store", "category": "Vegetables", "unit": "Kg / 100Kg"},
    {"id": 49, "name": "Onion", "category": "Vegetables", "unit": "Kg / 100Kg"},
    {"id": 50, "name": "Garlic (China)", "category": "Vegetables", "unit": "Kg / 100Kg"},
    {"id": 51, "name": "Ginger(China)", "category": "Vegetables", "unit": "Kg / 100Kg"},
    {"id": 52, "name": "Tomato", "category": "Vegetables", "unit": "Kg / 100Kg"},
    {"id": 53, "name": "Spinach", "category": "Vegetables", "unit": "Kg / 100Kg"},
    {"id": 54, "name": "Brinjal", "category": "Vegetables", "unit": "Kg / 100Kg"},
    {"id": 55, "name": "Lady Finger/Okra (بھنڈی توری)", "category": "Vegetables", "unit": "Kg / 100Kg"},
    {"id": 56, "name": "Bitter Gourd (کریلا)", "category": "Vegetables", "unit": "Kg / 100Kg"},
    {"id": 57, "name": "Tinda Desi", "category": "Vegetables", "unit": "Kg / 100Kg"},
    {"id": 58, "name": "Pumpkin", "category": "Vegetables", "unit": "Kg / 100Kg"},
    {"id": 59, "name": "Cauliflower", "category": "Vegetables", "unit": "Kg / 100Kg"},
    {"id": 60, "name": "Peas", "category": "Vegetables", "unit": "Kg / 100Kg"},
    {"id": 61, "name": "Turnip", "category": "Vegetables", "unit": "Kg / 100Kg"},
    {"id": 62, "name": "Radish", "category": "Vegetables", "unit": "Kg / 100Kg"},
    {"id": 63, "name": "Carrot", "category": "Vegetables", "unit": "Kg / 100Kg"},
    {"id": 64, "name": "Cabbage", "category": "Vegetables", "unit": "Kg / 100Kg"},
    {"id": 65, "name": "Ginger (Thai)", "category": "Vegetables", "unit": "Kg / 100Kg"},
    {"id": 66, "name": "Garlic (Local)", "category": "Vegetables", "unit": "Kg / 100Kg"},
    {"id": 67, "name": "Cucumber (Kheera)", "category": "Vegetables", "unit": "Kg / 100Kg"},
    {"id": 68, "name": "Green Chilli", "category": "Vegetables", "unit": "Kg / 100Kg"},
    {"id": 69, "name": "Capsicum (شملہ مرچ)", "category": "Vegetables", "unit": "Kg / 100Kg"},
    {"id": 70, "name": "Bottle Gourd (کدو)", "category": "Vegetables", "unit": "Kg / 100Kg"},
    {"id": 71, "name": "Zucchini (گھیا توری)", "category": "Vegetables", "unit": "Kg / 100Kg"},
    {"id": 72, "name": "Fenugreek(میتھی)", "category": "Vegetables", "unit": "Kg / 100Kg"},
    {"id": 73, "name": "Mongray", "category": "Vegetables", "unit": "Kg / 100Kg"},
    {"id": 74, "name": "Cocoyam(اروی)", "category": "Vegetables", "unit": "Kg / 100Kg"},
    {"id": 75, "name": "Mustard Greens(ساگ سرسوں)", "category": "Vegetables", "unit": "Kg / 100Kg"},
    {"id": 76, "name": "Carrot China", "category": "Vegetables", "unit": "Kg / 100Kg"},
    {"id": 77, "name": "Coriander (دھنیا)", "category": "Vegetables", "unit": "Kg / 100Kg"},
    {"id": 78, "name": "Mint(پودینہ)", "category": "Vegetables", "unit": "Kg / 100Kg"},
    {"id": 79, "name": "Turmeric Whole(ثابت ہلدی)", "category": "Vegetables", "unit": "Kg / 100Kg"},
    {"id": 80, "name": "green chickpeas(چھولیا)", "category": "Vegetables", "unit": "Kg / 100Kg"},
    {"id": 81, "name": "Green Onion", "category": "Vegetables", "unit": "Kg / 100Kg"},
    {"id": 82, "name": "Batho", "category": "Vegetables", "unit": "Kg / 100Kg"},
    {"id": 83, "name": "Potato Sugar free", "category": "Vegetables", "unit": "Kg / 100Kg"},
    {"id": 84, "name": "Tindian", "category": "Vegetables", "unit": "Kg / 100Kg"},
    {"id": 85, "name": "Suger Beet(چقندر)", "category": "Vegetables", "unit": "Kg / 100Kg"},
    {"id": 86, "name": "Water chestnut(سنگھاڑا)", "category": "Vegetables", "unit": "Kg / 100Kg"},

    # Fruits (87 - 136)
    {"id": 87, "name": "Apple Kala Kullu (Pahari)", "category": "Fruits", "unit": "Kg / 100Kg"},
    {"id": 88, "name": "Apple (Golden)", "category": "Fruits", "unit": "Kg / 100Kg"},
    {"id": 89, "name": "Apple (Ammre)", "category": "Fruits", "unit": "Kg / 100Kg"},
    {"id": 90, "name": "Banana(DOZEN)", "category": "Fruits", "unit": "Dozen"},
    {"id": 91, "name": "Guava", "category": "Fruits", "unit": "Kg / 100Kg"},
    {"id": 92, "name": "Orange(100Pcs)", "category": "Fruits", "unit": "100 Pcs"},
    {"id": 93, "name": "Kinnow (100Pcs)", "category": "Fruits", "unit": "100 Pcs"},
    {"id": 94, "name": "Pomegranate(Kandhari)", "category": "Fruits", "unit": "Kg / 100Kg"},
    {"id": 95, "name": "Grapes (Other)", "category": "Fruits", "unit": "Kg / 100Kg"},
    {"id": 96, "name": "Mango(Chounsa)", "category": "Fruits", "unit": "Kg / 100Kg"},
    {"id": 97, "name": "Mango(Desahri)", "category": "Fruits", "unit": "Kg / 100Kg"},
    {"id": 98, "name": "Mango(Sindhri)", "category": "Fruits", "unit": "Kg / 100Kg"},
    {"id": 99, "name": "Pomegranate(Badana)", "category": "Fruits", "unit": "Kg / 100Kg"},
    {"id": 100, "name": "Musambi(100Pcs)", "category": "Fruits", "unit": "100 Pcs"},
    {"id": 101, "name": "Grapefruit(100Pcs)", "category": "Fruits", "unit": "100 Pcs"},
    {"id": 102, "name": "Mango(Anwer Ratol)", "category": "Fruits", "unit": "Kg / 100Kg"},
    {"id": 103, "name": "Melon", "category": "Fruits", "unit": "Kg / 100Kg"},
    {"id": 104, "name": "Watermelon", "category": "Fruits", "unit": "Kg / 100Kg"},
    {"id": 105, "name": "Apple Kala Kullu (Madani)", "category": "Fruits", "unit": "Kg / 100Kg"},
    {"id": 106, "name": "Mango (Malda)", "category": "Fruits", "unit": "Kg / 100Kg"},
    {"id": 107, "name": "Lychee", "category": "Fruits", "unit": "Kg / 100Kg"},
    {"id": 108, "name": "Strawberry", "category": "Fruits", "unit": "Kg / 100Kg"},
    {"id": 109, "name": "Dates (Aseel)", "category": "Fruits", "unit": "Kg / 100Kg"},
    {"id": 110, "name": "Apple (Gatcha)", "category": "Fruits", "unit": "Kg / 100Kg"},
    {"id": 111, "name": "Lemon (Other)", "category": "Fruits", "unit": "Kg / 100Kg"},
    {"id": 112, "name": "Lemon (Desi)", "category": "Fruits", "unit": "Kg / 100Kg"},
    {"id": 113, "name": "Lemon (China)", "category": "Fruits", "unit": "Kg / 100Kg"},
    {"id": 114, "name": "Peach", "category": "Fruits", "unit": "Kg / 100Kg"},
    {"id": 115, "name": "Peach Special", "category": "Fruits", "unit": "Kg / 100Kg"},
    {"id": 116, "name": "Plum", "category": "Fruits", "unit": "Kg / 100Kg"},
    {"id": 117, "name": "Mango Saharni", "category": "Fruits", "unit": "Kg / 100Kg"},
    {"id": 118, "name": "Mango Desi", "category": "Fruits", "unit": "Kg / 100Kg"},
    {"id": 119, "name": "Apricot Yellow", "category": "Fruits", "unit": "Kg / 100Kg"},
    {"id": 120, "name": "Apricot White", "category": "Fruits", "unit": "Kg / 100Kg"},
    {"id": 121, "name": "Pomegranate Desi", "category": "Fruits", "unit": "Kg / 100Kg"},
    {"id": 122, "name": "Grapes Gola", "category": "Fruits", "unit": "Kg / 100Kg"},
    {"id": 123, "name": "Grapes Sundekhani", "category": "Fruits", "unit": "Kg / 100Kg"},
    {"id": 124, "name": "Pear", "category": "Fruits", "unit": "Kg / 100Kg"},
    {"id": 125, "name": "Sweet Musk Melon", "category": "Fruits", "unit": "Kg / 100Kg"},
    {"id": 126, "name": "Sweet Musk Melon (Shireen)", "category": "Fruits", "unit": "Kg / 100Kg"},
    {"id": 127, "name": "Jaman", "category": "Fruits", "unit": "Kg / 100Kg"},
    {"id": 128, "name": "Persimmon(جاپانی پھل)", "category": "Fruits", "unit": "Kg / 100Kg"},
    {"id": 129, "name": "Sweet Potato(شکر قندی)", "category": "Fruits", "unit": "Kg / 100Kg"},
    {"id": 130, "name": "jujube(بیر)", "category": "Fruits", "unit": "Kg / 100Kg"},
    {"id": 131, "name": "Cocunut", "category": "Fruits", "unit": "Piece / 100 Pcs"},
    {"id": 132, "name": "Papaya(پپیتا)", "category": "Fruits", "unit": "Kg / 100Kg"},
    {"id": 133, "name": "sugarcane(گنڈیری)", "category": "Fruits", "unit": "Kg / 100Kg"},
    {"id": 134, "name": "feutral early(100 Pcs)فروٹر", "category": "Fruits", "unit": "100 Pcs"},
    {"id": 135, "name": "Loquat", "category": "Fruits", "unit": "Kg / 100Kg"},
    {"id": 136, "name": "Dates(Irani)", "category": "Fruits", "unit": "Kg / 100Kg"},
]


def get_random_headers() -> Dict[str, str]:
    """Generates browser-like HTTP request headers with randomized User-Agent."""
    return {
        "User-Agent": random.choice(USER_AGENTS),
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8",
        "Accept-Language": "en-US,en;q=0.9",
        "Connection": "keep-alive",
        "Cache-Control": "max-age=0",
    }


def clean_numeric_price(val: Any) -> Optional[float]:
    """
    Cleans raw price values:
    - Strips non-numeric characters except decimals.
    - Handles hyphens ('-'), empty values, multiple dots.
    - Returns None if not a valid positive number.
    """
    if val is None:
        return None
    if isinstance(val, (int, float)):
        return float(val) if val > 0 else None

    raw_str = str(val).strip()
    if not raw_str or raw_str in ("-", "--", "N/A", "NA", "null", "None"):
        return None

    cleaned = re.sub(r"[^\d.]", "", raw_str)
    cleaned = cleaned.strip(".")

    if cleaned.count(".") > 1:
        parts = cleaned.split(".")
        cleaned = parts[0] + "." + "".join(parts[1:])

    try:
        num = float(cleaned)
        return num if num > 0 else None
    except ValueError:
        return None


async def fetch_amis_tehsil_html(
    client: httpx.AsyncClient,
    commodity_id_param: int,
    max_retries: int = 3,
    initial_backoff: float = 1.0,
    timeout_seconds: float = 20.0,
    url: Optional[str] = None
) -> Optional[str]:
    """
    Fetches HTML for a specific tehsil endpoint from amis.pk with exponential backoff.
    Gracefully handles network errors, timeouts, and server errors.
    """
    target_url = url or AMIS_BASE_URL.format(id=commodity_id_param)
    backoff = initial_backoff

    for attempt in range(1, max_retries + 1):
        try:
            headers = get_random_headers()
            response = await client.get(target_url, headers=headers, timeout=timeout_seconds)
            if response.status_code == 200 and len(response.text) > 1000:
                return response.text
            elif response.status_code == 404:
                logger.warning(f"[AMIS] Endpoint {target_url} returned 404. Skipping.")
                return None
            else:
                logger.warning(
                    f"[AMIS] Attempt {attempt} for param {commodity_id_param} returned HTTP {response.status_code}."
                )
        except (httpx.TimeoutException, httpx.NetworkError, httpx.HTTPError) as exc:
            logger.warning(
                f"[AMIS] Attempt {attempt}/{max_retries} failed for param {commodity_id_param}: {type(exc).__name__} ({exc})"
            )

        if attempt < max_retries:
            sleep_duration = backoff + random.uniform(0.5, 1.5)
            await asyncio.sleep(sleep_duration)
            backoff *= 2.0

    logger.error(f"[AMIS] All {max_retries} retries exhausted for endpoint param {commodity_id_param}.")
    return None


def parse_amis_html_table(html_content: str, fallback_market_name: Optional[str] = None) -> Tuple[Optional[str], Optional[date], List[Dict[str, Any]]]:
    """
    Parses amis.pk ViewPrices HTML.
    Returns:
    - market_name: Detected tehsil/market title
    - price_date: Detected report date as datetime.date
    - parsed_records: List of dicts with keys:
        commodity_id: int (1 - 136)
        commodity_name: str
        category: str (Grains, Vegetables, Fruits)
        min_price: Optional[float]
        max_price: Optional[float]
        modal_price: Optional[float]
    """
    if not html_content:
        return None, None, []

    soup = BeautifulSoup(html_content, "html.parser")

    # 1. Market Name from label
    market_name = None
    market_el = soup.find(id=re.compile(r"cphPage.*lblMsg", re.I))
    if market_el:
        market_name = market_el.get_text(strip=True)
    elif fallback_market_name:
        market_name = fallback_market_name

    # 2. Extract Date (Format: Dated:DD-MM-YYYY or DD/MM/YYYY)
    price_date = None
    date_match = re.search(r"Dated:\s*(\d{2})[-/](\d{2})[-/](\d{4})", html_content)
    if date_match:
        try:
            day, month, year = int(date_match.group(1)), int(date_match.group(2)), int(date_match.group(3))
            price_date = date(year, month, day)
        except ValueError:
            price_date = date.today()
    else:
        price_date = date.today()

    # 3. Locate the primary commodity table containing Min, Max, FQP
    data_table = None
    for t in soup.find_all("table"):
        txt = t.get_text()
        if "Min" in txt and "Max" in txt and "FQP" in txt:
            data_table = t
            inner_tables = t.find_all("table")
            for it in inner_tables:
                it_txt = it.get_text()
                if "Min" in it_txt and "Max" in it_txt and "FQP" in it_txt:
                    data_table = it
            break

    if not data_table:
        logger.warning(f"[AMIS] No valid commodity table found for market: {market_name}")
        return market_name, price_date, []

    records: List[Dict[str, Any]] = []
    rows = data_table.find_all("tr")
    current_category = "General"

    for row in rows:
        cols = row.find_all(["td", "th"])
        col_texts = [c.get_text(strip=True) for c in cols]

        if not col_texts:
            continue

        first_col = col_texts[0]
        if first_col in ("Grains", "Vegetables", "Fruits"):
            current_category = first_col
            continue
        elif len(col_texts) == 1 and not first_col.isdigit():
            current_category = first_col
            continue

        if len(col_texts) >= 5:
            match = re.match(r"^(\d+)\s*(.*)$", first_col)
            if not match:
                continue

            comm_id = int(match.group(1))
            comm_name = match.group(2).strip()

            min_p = clean_numeric_price(col_texts[2])
            max_p = clean_numeric_price(col_texts[3])
            modal_p = clean_numeric_price(col_texts[4])

            cat = current_category
            if cat in ("General", None):
                if 1 <= comm_id <= 46:
                    cat = "Grains"
                elif 47 <= comm_id <= 86:
                    cat = "Vegetables"
                elif 87 <= comm_id <= 136:
                    cat = "Fruits"

            records.append({
                "commodity_id": comm_id,
                "commodity_name": comm_name,
                "category": cat,
                "min_price": min_p,
                "max_price": max_p,
                "modal_price": modal_p
            })

    return market_name, price_date, records


# Functional aliases
fetch_amis_page_async = fetch_amis_tehsil_html
