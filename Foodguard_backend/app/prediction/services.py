import re
import asyncio
import logging
from typing import Optional, List, Dict, Any, Tuple, Set
from datetime import datetime, date, timedelta, timezone
from decimal import Decimal, ROUND_HALF_UP, InvalidOperation
from openai import AsyncOpenAI, APIConnectionError, APITimeoutError, OpenAIError
from fastapi import HTTPException, status
from sqlalchemy import select, or_, and_, desc, delete, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.prediction.models import PredictionHistory
from app.prediction.schemas import (
    FoodAnalysisResponse,
    MarketPriceSummary,
    LocationSummary,
    PsbaPriceSummary,
    AmisPriceSummary,
)
from app.scraper.models import (
    AmisDistrict,
    AmisTehsil,
    AmisCommodity,
    AmisPriceRecord,
    PsbaCity,
    PsbaCommodity,
    PsbaPriceRecord,
    MarketPrice,
)
from app.scraper.services import PUNJAB_DISTRICT_ALIASES

logger = logging.getLogger("foodguard.prediction.services")


def safe_decimal_parse(val: Any) -> Optional[Decimal]:
    """
    Safely parses numeric prices into Decimal.
    Returns None for None, <= 0, empty, strings like 'N/A', or malformed values.
    """
    if val is None:
        return None
    try:
        if isinstance(val, (int, float)):
            if val <= 0:
                return None
            return Decimal(str(val))
        s = str(val).strip()
        if not s or s.lower() in ("-", "--", "n/a", "na", "null", "none"):
            return None
        cleaned = re.sub(r"[^\d.]", "", s).strip(".")
        if not cleaned:
            return None
        d = Decimal(cleaned)
        return d if d > 0 else None
    except (InvalidOperation, ValueError, TypeError):
        return None


def normalize_price_unit(
    modal_price: Optional[float | int | str | Decimal],
    min_price: Optional[float | int | str | Decimal] = None,
    max_price: Optional[float | int | str | Decimal] = None,
    unit: Optional[str] = "Kg / 100Kg",
    is_already_normalized: bool = False,
) -> Dict[str, Any]:
    """
    Safely and repeatably normalizes wholesale market commodity prices into standard per-kilogram rates.
    Uses Decimal arithmetic with ROUND_HALF_UP to 2 decimal places.
    Preserves original price and original unit for full source transparency.
    """
    orig_modal_d = safe_decimal_parse(modal_price)
    orig_min_d = safe_decimal_parse(min_price)
    orig_max_d = safe_decimal_parse(max_price)

    orig_unit_str = (unit or "Kg").strip()
    u_lower = orig_unit_str.lower()

    # If already normalized or unit already pure 'kg' (and not 100kg), avoid double division
    if is_already_normalized or u_lower in ("kg", "1 kg", "1kg", "kilogram"):
        return {
            "modal_price": float(orig_modal_d.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)) if orig_modal_d else None,
            "min_price": float(orig_min_d.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)) if orig_min_d else None,
            "max_price": float(orig_max_d.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)) if orig_max_d else None,
            "unit": "Kg",
            "normalized_price_per_kg": float(orig_modal_d.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)) if orig_modal_d else None,
            "normalized_min_price_per_kg": float(orig_min_d.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)) if orig_min_d else None,
            "normalized_max_price_per_kg": float(orig_max_d.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)) if orig_max_d else None,
            "original_price": float(orig_modal_d) if orig_modal_d else None,
            "original_unit": orig_unit_str,
            "is_normalized": True,
        }

    # Packaging / count units that MUST NOT be converted to per-Kg without weight data
    unconvertible_packaging_terms = (
        "dozen", "100 pcs", "100pcs", "piece", "pcs", "bag", "crate", "sack", "bundle", "carton", "box"
    )
    if any(term in u_lower for term in unconvertible_packaging_terms):
        return {
            "modal_price": float(orig_modal_d.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)) if orig_modal_d else None,
            "min_price": float(orig_min_d.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)) if orig_min_d else None,
            "max_price": float(orig_max_d.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)) if orig_max_d else None,
            "unit": orig_unit_str,
            "normalized_price_per_kg": None,
            "normalized_min_price_per_kg": None,
            "normalized_max_price_per_kg": None,
            "original_price": float(orig_modal_d) if orig_modal_d else None,
            "original_unit": orig_unit_str,
            "is_normalized": False,
        }

    # Determine conversion divider for confirmed weight units
    divider: Optional[Decimal] = None
    if "100kg" in u_lower or "100 kg" in u_lower or u_lower == "kg / 100kg":
        divider = Decimal("100")
    elif u_lower in ("tonne", "metric tonne", "metric ton", "mt"):
        divider = Decimal("1000")
    elif u_lower in ("maund", "40 kg", "40kg", "mann", "mund"):
        divider = Decimal("40")
    elif u_lower in ("1000g", "1000 g", "1000 grams"):
        divider = Decimal("1")
    elif u_lower in ("gram", "g", "1g", "1 g"):
        divider = Decimal("0.001")
    else:
        # Unknown or ambiguous unit (e.g. 'tub', 'barrel', 'heap') -> do NOT convert
        return {
            "modal_price": float(orig_modal_d.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)) if orig_modal_d else None,
            "min_price": float(orig_min_d.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)) if orig_min_d else None,
            "max_price": float(orig_max_d.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)) if orig_max_d else None,
            "unit": orig_unit_str,
            "normalized_price_per_kg": None,
            "normalized_min_price_per_kg": None,
            "normalized_max_price_per_kg": None,
            "original_price": float(orig_modal_d) if orig_modal_d else None,
            "original_unit": orig_unit_str,
            "is_normalized": False,
        }

    # Perform decimal conversion
    norm_modal = (orig_modal_d / divider).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP) if orig_modal_d else None
    norm_min = (orig_min_d / divider).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP) if orig_min_d else None
    norm_max = (orig_max_d / divider).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP) if orig_max_d else None

    return {
        "modal_price": float(norm_modal) if norm_modal else None,
        "min_price": float(norm_min) if norm_min else None,
        "max_price": float(norm_max) if norm_max else None,
        "unit": "Kg",
        "normalized_price_per_kg": float(norm_modal) if norm_modal else None,
        "normalized_min_price_per_kg": float(norm_min) if norm_min else None,
        "normalized_max_price_per_kg": float(norm_max) if norm_max else None,
        "original_price": float(orig_modal_d) if orig_modal_d else None,
        "original_unit": orig_unit_str,
        "is_normalized": True,
    }


# Initialize OpenAI client with configured API key
client = AsyncOpenAI(
    api_key=settings.openai_key,
    timeout=60.0,
    max_retries=2,
)

# Canonical matrices imported from app.prediction.constants
from app.prediction.constants import (
    PUNJAB_GEOGRAPHIC_MATRIX,
    COMMODITY_KEYWORDS,
)



async def analyze_food_image(
    image_data_url: str,
    health_condition: Optional[str] = None,
) -> FoodAnalysisResponse:
    """
    Sends the uploaded food image to gpt-4o-mini with structured output formatting.
    Strictly verifies whether image is edible food, checks freshness, calculates calories,
    and returns targeted medical guidance.
    """
    system_instruction = (
        "You are a clinical nutritionist and food safety specialist.\n\n"
        "1. VERIFICATION GATEWAY:\n"
        "- Verify whether the image shows an edible food item, culinary ingredient, or beverage.\n"
        "- If NON-FOOD (electronics, cards, keys, pens, clothes, tools, vehicles, animals, non-food objects):\n"
        "    * is_food = false\n"
        "    * message = 'This is not a food item. Please upload an image of a valid food item.'\n"
        "    * Leave all other fields null or empty.\n"
        "- If VALID FOOD:\n"
        "    * is_food = true, message = null, and proceed with full analysis.\n"
        "    * In food_name, provide the clear canonical English culinary/agricultural name (e.g., 'Eggplant', 'Okra', 'Bell Pepper', 'Zucchini', 'Turnip', 'Coriander Leaves', 'Spring Onion', 'Bitter Gourd', 'Bottle Gourd', 'Pumpkin', 'Plantain', 'Tomato', 'Apple', etc.).\n\n"
        "2. VISUAL FRESHNESS & SPOILAGE:\n"
        "- Inspect surface discoloration, moisture sheen vs slime, mold spores, oxidation, or bruising.\n"
        "- Categorize strictly as 'fresh', 'semi_fresh' (early oxidation/wilting, safe if cooked immediately), "
        "or 'rotten' (unsafe, mold, slime, foul decay).\n"
        "- In freshness_explanation, describe the exact physical cues observed.\n\n"
        "3. NUTRITIONAL PROFILE (PER 100g):\n"
        "- Estimate protein, carbs, fat per 100g. Set fiber_g to 0.0 for animal proteins; calculate accurately for plant foods.\n"
        "- vitamins_and_minerals: List 4 to 6 key micronutrients with their function (e.g., 'Selenium (antioxidant defense)').\n"
        "- best_for: List 3 to 4 specific physiological benefits.\n\n"
        "4. MEDICAL CONDITION ADVICE:\n"
        "- If a condition is provided, assess biochemical factors (purines, glycemic load, sodium, oxalates, saturated fat).\n"
        "- Set safe_to_consume (true/false), precise recommended_portion, and clinical reasoning.\n\n"
        "5. SAFETY & STORAGE WARNINGS:\n"
        "- Provide 2 to 4 actionable warnings covering safe cooking temperatures, refrigeration limits, and prep tips."
    )

    user_text_prompt = "Identify this food item and provide an in-depth nutritional, freshness, and quality breakdown."
    if health_condition and health_condition.strip().lower() not in ("string", "none", ""):
        user_text_prompt += (
            f"\nMedical Context: The user has '{health_condition.strip()}'. "
            "Provide tailored portion safety guidance and clinical dietary reasoning."
        )

    try:
        response = await client.beta.chat.completions.parse(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": system_instruction},
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": user_text_prompt},
                        {
                            "type": "image_url",
                            "image_url": {
                                "url": image_data_url,
                                "detail": "low",
                            },
                        },
                    ],
                },
            ],
            response_format=FoodAnalysisResponse,
            max_completion_tokens=700,
        )

        return response.choices[0].message.parsed

    except APITimeoutError:
        raise HTTPException(
            status_code=status.HTTP_504_GATEWAY_TIMEOUT,
            detail="OpenAI request timed out. Please try again with a smaller image.",
        )
    except APIConnectionError:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Unable to reach OpenAI servers. Please check your internet connection.",
        )
    except OpenAIError as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e),
        )


def _extract_candidate_names(food_name: str) -> List[str]:
    """
    Extracts prioritized candidate search terms from the identified food name using:
    1. Full normalized phrase lookup in COMMODITY_KEYWORDS.
    2. Multi-word n-gram matching (tri-grams and bi-grams: e.g. 'bell pepper', 'lady finger',
       'bitter gourd', 'bottle gourd', 'coriander leaves', 'spring onion', 'green onion', etc.).
    3. Individual token matching in COMMODITY_KEYWORDS.
    4. Exact title-case variants.
    Deduplicates candidates while preserving high-confidence semantic order.
    """
    if not food_name:
        return []

    candidates: List[str] = [food_name.strip()]
    cleaned = re.sub(r"[^\w\s]", " ", food_name.lower())
    words = [w for w in cleaned.split() if w]

    # 1. Full cleaned phrase lookup
    full_str = " ".join(words)
    if full_str in COMMODITY_KEYWORDS:
        candidates.extend(COMMODITY_KEYWORDS[full_str])

    # 2. Check 3-grams and 2-grams (e.g. 'coriander leaves', 'lady finger', 'bitter melon')
    for n in (3, 2):
        for i in range(len(words) - n + 1):
            ngram = " ".join(words[i : i + n])
            if ngram in COMMODITY_KEYWORDS:
                candidates.extend(COMMODITY_KEYWORDS[ngram])

    # 3. Check individual tokens
    for w in words:
        if w in COMMODITY_KEYWORDS:
            candidates.extend(COMMODITY_KEYWORDS[w])
        else:
            candidates.append(w.capitalize())

    # Deduplicate while preserving priority order
    seen: Set[str] = set()
    unique_candidates: List[str] = []
    for c in candidates:
        norm = c.strip().lower()
        if norm not in seen and len(norm) > 1:
            seen.add(norm)
            unique_candidates.append(c.strip())

    return unique_candidates


async def match_commodity_price(
    food_name: str,
    district: str,
    tehsil: str,
    session: AsyncSession,
) -> MarketPriceSummary:
    """
    Fuzzy/semantic market price matcher querying AMIS and PSBA price tables
    for the identified food item within the user's selected Punjab District & Tehsil.
    """
    location = LocationSummary(
        district=district or "Lahore",
        tehsil=tehsil or "Lahore"
    )

    if not food_name:
        return MarketPriceSummary(
            location=location,
            price_verdict="Non-food item (no price quoted)"
        )

    candidates = _extract_candidate_names(food_name)
    logger.info(f"[PRICE MATCHER] Matching '{food_name}' in {district}/{tehsil} using candidates: {candidates[:6]}")

    amis_summary: Optional[AmisPriceSummary] = None
    psba_summary: Optional[PsbaPriceSummary] = None

    # --------------------------------------------------------------------------
    # 1. AMIS Punjab Lookups
    # --------------------------------------------------------------------------
    canon_dist = PUNJAB_DISTRICT_ALIASES.get(district.strip().lower(), district.strip())
    amis_district = await session.scalar(
        select(AmisDistrict).where(or_(
            AmisDistrict.name.ilike(f"%{district}%"),
            AmisDistrict.name.ilike(f"%{canon_dist}%"),
        ))
    )

    if amis_district:
        # Check if tehsil exists under this district (exact, substring, or stripped spaces)
        clean_teh = re.sub(r"[^a-zA-Z0-9]", "", tehsil.lower()) if tehsil else ""
        amis_tehsil = await session.scalar(
            select(AmisTehsil).where(
                AmisTehsil.district_id == amis_district.id,
                or_(
                    AmisTehsil.name.ilike(f"%{tehsil}%"),
                    func.replace(func.lower(AmisTehsil.name), ' ', '') == clean_teh
                )
            )
        )

        tested_amis_ids: Set[int] = set()
        for candidate in candidates:
            amis_comms = (await session.scalars(
                select(AmisCommodity).where(
                    or_(
                        AmisCommodity.name.ilike(f"{candidate}%"),
                        AmisCommodity.name.ilike(f"%{candidate}%"),
                    )
                )
            )).all()

            for amis_comm in amis_comms:
                if amis_comm.id in tested_amis_ids:
                    continue
                tested_amis_ids.add(amis_comm.id)

                # 1. Try Tehsil-specific price record
                record = None
                coverage_level = None
                if amis_tehsil:
                    record = await session.scalar(
                        select(AmisPriceRecord)
                        .where(
                            AmisPriceRecord.district_id == amis_district.id,
                            AmisPriceRecord.tehsil_id == amis_tehsil.id,
                            AmisPriceRecord.commodity_id == amis_comm.id,
                        )
                        .order_by(desc(AmisPriceRecord.price_date))
                    )
                    if record:
                        coverage_level = "TEHSIL"

                # 2. Fallback to District-level record
                if not record:
                    record = await session.scalar(
                        select(AmisPriceRecord)
                        .where(
                            AmisPriceRecord.district_id == amis_district.id,
                            AmisPriceRecord.commodity_id == amis_comm.id,
                        )
                        .order_by(desc(AmisPriceRecord.price_date))
                    )
                    if record:
                        coverage_level = "DISTRICT"

                if record and (record.min_price or record.modal_price):
                    raw_modal = record.modal_price or record.min_price
                    norm = normalize_price_unit(
                        modal_price=raw_modal,
                        min_price=record.min_price,
                        max_price=record.max_price,
                        unit=amis_comm.unit or "Kg / 100Kg",
                    )
                    amis_summary = AmisPriceSummary(
                        min_price=norm["min_price"],
                        max_price=norm["max_price"],
                        modal_price=norm["modal_price"],
                        unit=norm["unit"],
                        recorded_date=str(record.price_date) if record.price_date else None,
                        normalized_price_per_kg=norm["normalized_price_per_kg"],
                        normalized_min_price_per_kg=norm["normalized_min_price_per_kg"],
                        normalized_max_price_per_kg=norm["normalized_max_price_per_kg"],
                        original_price=norm["original_price"],
                        original_unit=norm["original_unit"],
                        is_normalized=norm["is_normalized"],
                        coverage_level=coverage_level,
                    )
                    break

            if amis_summary:
                break

    # --------------------------------------------------------------------------
    # 2. PSBA Sahulat Bazaar Lookups
    # --------------------------------------------------------------------------
    psba_city = await session.scalar(
        select(PsbaCity).where(
            or_(
                PsbaCity.name.ilike(f"%{district}%"),
                PsbaCity.name.ilike(f"%{tehsil}%")
            )
        )
    )

    if psba_city:
        tested_psba_ids: Set[int] = set()
        for candidate in candidates:
            psba_comms = (await session.scalars(
                select(PsbaCommodity).where(
                    or_(
                        PsbaCommodity.name.ilike(f"{candidate}%"),
                        PsbaCommodity.name.ilike(f"%{candidate}%"),
                    )
                )
            )).all()

            for psba_comm in psba_comms:
                if psba_comm.id in tested_psba_ids:
                    continue
                tested_psba_ids.add(psba_comm.id)

                record = await session.scalar(
                    select(PsbaPriceRecord)
                    .where(
                        PsbaPriceRecord.city_id == psba_city.id,
                        PsbaPriceRecord.commodity_id == psba_comm.id,
                    )
                    .order_by(desc(PsbaPriceRecord.price_date))
                )
                if record and (record.price or record.market_price):
                    psba_summary = PsbaPriceSummary(
                        price=record.price,
                        market_price=record.market_price,
                        unit=psba_comm.unit or "Kg",
                        recorded_date=str(record.price_date) if record.price_date else None,
                        coverage_level="CITY",
                    )
                    break

            if psba_summary:
                break

    # --------------------------------------------------------------------------
    # 3. MarketPrice fallback if both lookups returned None
    # --------------------------------------------------------------------------
    if not amis_summary and not psba_summary:
        for candidate in candidates:
            mp = await session.scalar(
                select(MarketPrice)
                .where(
                    MarketPrice.commodity_name.ilike(f"%{candidate}%"),
                    MarketPrice.district.ilike(f"%{district}%")
                )
                .order_by(desc(MarketPrice.price_date))
            )
            if mp:
                if mp.source == "AMIS":
                    norm = normalize_price_unit(
                        modal_price=mp.fixed_or_modal_price,
                        min_price=mp.min_price,
                        max_price=mp.max_price,
                        unit=mp.unit,
                    )
                    amis_summary = AmisPriceSummary(
                        min_price=norm["min_price"],
                        max_price=norm["max_price"],
                        modal_price=norm["modal_price"],
                        unit=norm["unit"],
                        recorded_date=str(mp.price_date) if mp.price_date else None,
                        normalized_price_per_kg=norm["normalized_price_per_kg"],
                        normalized_min_price_per_kg=norm["normalized_min_price_per_kg"],
                        normalized_max_price_per_kg=norm["normalized_max_price_per_kg"],
                        original_price=norm["original_price"],
                        original_unit=norm["original_unit"],
                        is_normalized=norm["is_normalized"],
                        coverage_level="DISTRICT",
                    )
                else:
                    psba_summary = PsbaPriceSummary(
                        price=mp.fixed_or_modal_price,
                        unit=mp.unit or "Kg",
                        recorded_date=str(mp.price_date) if mp.price_date else None,
                        coverage_level="DISTRICT",
                    )
                break

    # --------------------------------------------------------------------------
    # 4. Formulate Verdict
    # --------------------------------------------------------------------------
    verdict = "Fair Market Rate"
    if (
        psba_summary
        and psba_summary.price
        and amis_summary
        and amis_summary.min_price
        and (psba_summary.unit or "").lower() == "kg"
        and (amis_summary.unit or "").lower() == "kg"
    ):
        if psba_summary.price < amis_summary.min_price:
            verdict = "Subsidized Sahulat Bazaar Rate Available (Lower than Open Market)"
        else:
            verdict = "Fair Market Rate"
    elif psba_summary and psba_summary.price:
        verdict = "Sahulat Bazaar Subsidized Rate"
    elif amis_summary and (amis_summary.modal_price or amis_summary.min_price):
        verdict = "Official AMIS Mandi Rate"
    else:
        verdict = "Local Mandi Rate Not Currently Quoted"

    return MarketPriceSummary(
        location=location,
        psba_price=psba_summary,
        amis_price=amis_summary,
        price_verdict=verdict,
    )

# ==============================================================================
# 5. Food Freshness Scan Retention & Automatic Cleanup (24-Hour Rule)
# ==============================================================================

async def cleanup_expired_scans(session: AsyncSession, retention_hours: int = 24) -> int:
    """
    Deletes scan records from prediction_history that are older than retention_hours (default: 24h).
    - Calculated using UTC timestamps (created_at < now(utc) - retention_hours).
    - Does NOT cascade into users, user_wallets, credit transactions, or admin audit records.
    - Idempotent and safe to run repeatedly.
    """
    cutoff = datetime.now(timezone.utc) - timedelta(hours=retention_hours)
    stmt = delete(PredictionHistory).where(PredictionHistory.created_at < cutoff)
    result = await session.execute(stmt)
    await session.commit()
    deleted_count = result.rowcount or 0
    if deleted_count > 0:
        logger.info(
            f"[CLEANUP] Pruned {deleted_count} expired food scan records older than {retention_hours}h "
            f"(cutoff: {cutoff.isoformat()})."
        )
    return deleted_count


async def start_prediction_cleanup_worker(retention_hours: int = 24, interval_seconds: int = 3600):
    """
    Background worker daemon running inside FastAPI lifespan.
    Periodically prunes prediction_history records older than 24 hours.
    Requires no external dependencies, cloud infrastructure, or Redis.
    """
    from app.db.config import async_session
    logger.info(f"[CLEANUP] Scan retention daemon active (retention: {retention_hours}h, interval: {interval_seconds}s).")
    while True:
        try:
            async with async_session() as session:
                await cleanup_expired_scans(session, retention_hours=retention_hours)
        except asyncio.CancelledError:
            logger.info("[CLEANUP] Scan retention daemon stopped.")
            break
        except Exception as e:
            logger.error(f"[CLEANUP] Error in scan retention daemon: {e}", exc_info=True)
        await asyncio.sleep(interval_seconds)
