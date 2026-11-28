"""
Business Logic, Database Operations, and Bidirectional Fallback Inheritance Engine.
Strictly eliminates N+1 query patterns using SQLAlchemy selectinload and joinedload.
Features:
1. Daily idempotency (runs scraper strictly 1 time per day, skips if today already scraped).
2. Prevents scraper from running on server startup/reload when today's data exists.
3. 3-Day fallback search when today's data is not yet published by government portals.
4. 7-Day data retention policy with automated pruning.
5. Bidirectional District <-> Tehsil fallback inheritance.
6. Daily background scheduler (AMIS @ 08:00 PKT, PSBA @ 10:00 PKT).
"""

import asyncio
import logging
from datetime import datetime, date, timedelta, timezone
from typing import Optional, List, Dict, Any, Tuple
import httpx
from sqlalchemy import select, func, and_, or_, delete
from sqlalchemy.orm import selectinload, joinedload
from sqlalchemy.ext.asyncio import AsyncSession
from decouple import config

from .amis_scraper import (
    PUNJAB_DISTRICTS_MATRIX,
    AMIS_COMMODITIES_LIST,
    AMIS_BASE_URL,
    clean_numeric_price,
    fetch_amis_page_async,
    parse_amis_html_table,
    get_amis_http_client,
    AMIS_REQUEST_DELAY,
)
from .psba_scraper import (
    PSBA_CATEGORIES,
    PSBA_DEFAULT_ITEMS,
    fetch_psba_districts_list,
    fetch_psba_prices_by_district,
    parse_psba_raw_item,
    get_psba_http_client,
)
from .models import (
    AmisDistrict,
    AmisTehsil,
    AmisCommodity,
    AmisPriceRecord,
    PsbaCity,
    PsbaCommodity,
    PsbaPriceRecord,
)

logger = logging.getLogger("foodguard.scraper.services")


def get_effective_price_date(service: str = "amis", dt: Optional[datetime] = None) -> date:
    """
    Returns the active agricultural trading price date for Punjab markets.
    Wholesale mandis and consumer bazaars publish daily market rates in the morning:
      - AMIS (wholesale mandi): new price day starts at 06:00 AM PKT (UTC+5).
      - PSBA (Sahulat Bazaar): new price day starts at 09:00 AM PKT (UTC+5).
    During night hours (00:00 - morning window, e.g. 2:21 AM), the active trading date
    is the previous calendar day, ensuring prices match published mandi hours.
    """
    pkt_tz = timezone(timedelta(hours=5))
    now = dt or datetime.now(pkt_tz)
    cutoff_hour = 6 if service.lower() == "amis" else 9
    if now.hour < cutoff_hour:
        return now.date() - timedelta(days=1)
    return now.date()


# ==============================================================================
# 1. Idempotency Verification Helpers (1 Run Per Day)
# ==============================================================================

async def has_scraped_today_amis(session: AsyncSession, target_date: Optional[date] = None) -> bool:
    """
    Checks if direct AMIS price records already exist for today or the active trading date.
    Ensures the scraper only runs ONCE per day and skips redundant boots/requests.
    """
    effective_date = target_date or get_effective_price_date("amis")
    today_date = datetime.now(timezone(timedelta(hours=5))).date()
    stmt = (
        select(func.count(AmisPriceRecord.id))
        .where(
            or_(
                AmisPriceRecord.price_date == effective_date,
                AmisPriceRecord.price_date == today_date,
            ),
            AmisPriceRecord.is_inherited == False  # noqa: E712
        )
    )
    count = await session.scalar(stmt)
    return (count or 0) > 0


async def has_scraped_today_psba(session: AsyncSession, target_date: Optional[date] = None) -> bool:
    """
    Checks if PSBA price records already exist for today or the active trading date.
    Ensures the scraper only runs ONCE per day and skips redundant boots/requests.
    """
    effective_date = target_date or get_effective_price_date("psba")
    today_date = datetime.now(timezone(timedelta(hours=5))).date()
    stmt = (
        select(func.count(PsbaPriceRecord.id))
        .where(
            or_(
                PsbaPriceRecord.price_date == effective_date,
                PsbaPriceRecord.price_date == today_date,
            )
        )
    )
    count = await session.scalar(stmt)
    return (count or 0) > 0


# ==============================================================================
# 2. Metadata Seeding Pipelines (Database as Dynamic Source of Truth)
# ==============================================================================

async def seed_amis_metadata(session: AsyncSession) -> Tuple[int, int, int]:
    """
    Populates districts, tehsils/market cities, and 136 commodities from the matrix.
    Safe to run repeatedly; uses idempotent checks.
    Once in DB, the database is the primary source of truth for all scraper runs.
    """
    logger.info("[SEEDS] Verifying AMIS metadata...")

    # A. Seed & Synchronize Commodities (All 136 items)
    existing_comms = {c.id: c for c in (await session.scalars(select(AmisCommodity))).all()}
    new_commodities = []
    for c in AMIS_COMMODITIES_LIST:
        comm_obj = existing_comms.get(c["id"])
        if not comm_obj:
            new_commodities.append(
                AmisCommodity(
                    id=c["id"],
                    name=c["name"],
                    category=c["category"],
                    unit=c.get("unit", "Kg / 100Kg")
                )
            )
        else:
            if comm_obj.name != c["name"]:
                comm_obj.name = c["name"]
            if comm_obj.category != c["category"]:
                comm_obj.category = c["category"]
            if comm_obj.unit != c.get("unit", "Kg / 100Kg"):
                comm_obj.unit = c.get("unit", "Kg / 100Kg")

    if new_commodities:
        session.add_all(new_commodities)
        await session.flush()
        logger.info(f"[SEEDS] Seeded {len(new_commodities)} AMIS commodities.")

    # B. Seed Districts and Tehsils
    existing_districts = {
        d.name.lower(): d
        for d in (await session.scalars(select(AmisDistrict).options(selectinload(AmisDistrict.tehsils)))).all()
    }

    districts_created = 0
    tehsils_created = 0

    for d_data in PUNJAB_DISTRICTS_MATRIX:
        d_name = d_data["district"]
        dist_obj = existing_districts.get(d_name.lower())
        if not dist_obj:
            dist_obj = AmisDistrict(name=d_name)
            session.add(dist_obj)
            await session.flush()
            existing_districts[d_name.lower()] = dist_obj
            districts_created += 1

        existing_tehsil_params = {t.commodity_id_param for t in dist_obj.tehsils}
        for t_data in d_data["tehsils"]:
            param = t_data["commodity_id_param"]
            if param not in existing_tehsil_params:
                new_tehsil = AmisTehsil(
                    district_id=dist_obj.id,
                    name=t_data["name"],
                    commodity_id_param=param,
                    source_url=AMIS_BASE_URL.format(id=param),
                    is_district_headquarter=t_data["is_hq"]
                )
                session.add(new_tehsil)
                tehsils_created += 1

    await session.commit()
    logger.info(
        f"[SEEDS] AMIS Metadata verified: {districts_created} new districts, "
        f"{tehsils_created} new tehsils, {len(new_commodities)} new commodities."
    )
    return districts_created, tehsils_created, len(new_commodities)


async def seed_psba_metadata(session: AsyncSession) -> Tuple[int, int]:
    """
    Seeds standard PSBA categories and common commodities into the PSBA schema.
    """
    logger.info("[SEEDS] Verifying PSBA metadata...")
    existing_comm_stmt = select(PsbaCommodity.name)
    existing_names = set((await session.scalars(existing_comm_stmt)).all())

    commodities_created = 0
    for item in PSBA_DEFAULT_ITEMS:
        if item["name"] not in existing_names:
            comm = PsbaCommodity(
                name=item["name"],
                category=item["category"],
                unit=item["unit"]
            )
            session.add(comm)
            commodities_created += 1

    await session.commit()
    logger.info(f"[SEEDS] PSBA Metadata verified: {commodities_created} new commodities.")
    return 0, commodities_created


# ==============================================================================
# 3. Dynamic Database-Driven AMIS Ingestion & Fallback Engine
# ==============================================================================

async def scrape_and_ingest_amis(
    session: AsyncSession,
    target_district_id: Optional[int] = None,
    target_date: Optional[date] = None,
    concurrency_limit: int = 5,
    force: bool = False
) -> Dict[str, Any]:
    """
    Comprehensive AMIS Ingestion Pipeline:
    1. Idempotency Check: Skips if today is already scraped (unless force=True).
    2. Dynamic DB-Driven: Pulls target tehsils and URLs directly from the database.
    3. Asynchronously fetches with rotating proxy support (DataImpulse) & rate limiting.
    4. Persists all 136 commodities parsed.
    5. Triggers Bidirectional Fallback Inheritance (District <-> Tehsil).
    6. Automatically cleans up price records older than 7 days.
    """
    await seed_amis_metadata(session)

    effective_date = target_date or get_effective_price_date("amis")

    # Idempotency check: if full run and not forced, check if already scraped today
    if not force and not target_district_id:
        already_scraped = await has_scraped_today_amis(session, effective_date)
        if already_scraped:
            logger.info(f"[AMIS] Data already exists for {effective_date}. Skipping duplicate scrape.")
            return {
                "status": "skipped",
                "message": f"Data already scraped for {effective_date}. Serving stored database records.",
                "date": effective_date.isoformat(),
            }

    # 1. Fetch relevant Tehsils dynamically from the database
    query = select(AmisTehsil).join(AmisDistrict).options(joinedload(AmisTehsil.district))
    if target_district_id:
        query = query.where(AmisTehsil.district_id == target_district_id)

    tehsils = (await session.scalars(query)).all()
    if not tehsils:
        return {"status": "error", "message": "No tehsils found for given scope."}

    logger.info(f"[AMIS] Beginning DB-driven scrape of {len(tehsils)} tehsils (Concurrency: {concurrency_limit})...")

    # 2. Asynchronous Fetching with Semaphore and Rotating Proxy
    semaphore = asyncio.Semaphore(concurrency_limit)

    async def scrape_tehsil_task(teh: AmisTehsil) -> Tuple[int, Optional[str], Optional[date], List[Dict[str, Any]]]:
        async with semaphore:
            async with get_amis_http_client() as client:
                html = await fetch_amis_page_async(
                    client,
                    commodity_id_param=teh.commodity_id_param,
                    url=teh.source_url
                )
                if not html:
                    return teh.id, None, None, []
                market_name, p_date, items = parse_amis_html_table(html, teh.name)

                # Polite delay between requests if direct connection (no proxy)
                if AMIS_REQUEST_DELAY > 0:
                    await asyncio.sleep(AMIS_REQUEST_DELAY)

                return teh.id, market_name, (p_date or effective_date), items

    tasks = [scrape_tehsil_task(t) for t in tehsils]
    results = await asyncio.gather(*tasks, return_exceptions=True)

    # 3. Database Ingestion
    tehsil_map = {t.id: t for t in tehsils}
    total_ingested = 0
    scraped_dates = set()

    for res in results:
        if isinstance(res, Exception) or not res:
            continue
        tehsil_id, _, item_date, items = res
        if not items:
            continue

        item_date = item_date or effective_date
        scraped_dates.add(item_date)
        tehsil_obj = tehsil_map[tehsil_id]

        # Purge existing direct records for this tehsil and date to avoid duplicates
        delete_stmt = delete(AmisPriceRecord).where(
            AmisPriceRecord.tehsil_id == tehsil_id,
            AmisPriceRecord.price_date == item_date,
            AmisPriceRecord.is_inherited == False  # noqa: E712
        )
        await session.execute(delete_stmt)

        for it in items:
            p_rec = AmisPriceRecord(
                district_id=tehsil_obj.district_id,
                tehsil_id=tehsil_id,
                commodity_id=it["commodity_id"],
                min_price=it["min_price"],
                max_price=it["max_price"],
                modal_price=it["modal_price"],
                price_date=item_date,
                is_inherited=False,
                inheritance_source=None
            )
            session.add(p_rec)
            total_ingested += 1

    await session.commit()
    logger.info(f"[AMIS] Direct ingestion complete. Stored {total_ingested} records. Resolving fallbacks...")

    # 4. Bidirectional Fallback Inheritance Execution
    target_dates_to_resolve = list(scraped_dates) if scraped_dates else [effective_date]
    fallback_stats = {}
    for dt in target_dates_to_resolve:
        stats = await resolve_amis_fallbacks(session, dt, target_district_id)
        fallback_stats[dt.isoformat()] = stats

    # 5. Enforce 7-Day Data Retention Policy
    cleanup_stats = await cleanup_old_records(session, days=7)

    return {
        "status": "success",
        "tehsils_processed": len(tehsils),
        "total_records_ingested": total_ingested,
        "fallback_inheritance": fallback_stats,
        "retention_cleanup": cleanup_stats,
        "dates": [d.isoformat() for d in target_dates_to_resolve]
    }


async def resolve_amis_fallbacks(
    session: AsyncSession,
    price_date: date,
    target_district_id: Optional[int] = None
) -> Dict[str, int]:
    """
    Deterministic Bidirectional Fallback Data Inheritance Engine:
    
    Rule 1 (Tehsil -> District):
    If a District lacks direct/benchmark entries for a commodity on `price_date`,
    compute representative value across reporting tehsils in that district (average modal price).
    Write as District benchmark: is_inherited=True, inheritance_source="TEHSIL_TO_DISTRICT".

    Rule 2 (District -> Tehsil):
    If a Tehsil has no price for a commodity on `price_date`, query parent District benchmark.
    Propagate to Tehsil: is_inherited=True, inheritance_source="DISTRICT_TO_TEHSIL".
    """
    dist_query = select(AmisDistrict).options(selectinload(AmisDistrict.tehsils))
    if target_district_id:
        dist_query = dist_query.where(AmisDistrict.id == target_district_id)

    districts = (await session.scalars(dist_query)).all()

    tehsil_to_district_count = 0
    district_to_tehsil_count = 0

    for dist in districts:
        tehsil_ids = [t.id for t in dist.tehsils]
        hq_tehsil = next((t for t in dist.tehsils if t.is_district_headquarter), None)

        # Clean existing inherited records for recalculation idempotency
        clean_stmt = delete(AmisPriceRecord).where(
            AmisPriceRecord.district_id == dist.id,
            AmisPriceRecord.price_date == price_date,
            AmisPriceRecord.is_inherited == True  # noqa: E712
        )
        await session.execute(clean_stmt)
        await session.flush()

        # Query all direct prices in this district for this date
        direct_stmt = (
            select(AmisPriceRecord)
            .where(
                AmisPriceRecord.district_id == dist.id,
                AmisPriceRecord.price_date == price_date,
                AmisPriceRecord.is_inherited == False  # noqa: E712
            )
        )
        direct_records = (await session.scalars(direct_stmt)).all()

        # Map by commodity_id -> list of records
        comm_map: Dict[int, List[AmisPriceRecord]] = {}
        for r in direct_records:
            comm_map.setdefault(r.commodity_id, []).append(r)

        # ----------------------------------------------------------------------
        # Rule 1: Calculate District Benchmark (Tehsil -> District)
        # ----------------------------------------------------------------------
        district_benchmarks: Dict[int, AmisPriceRecord] = {}

        for comm_id, records in comm_map.items():
            district_rec = next((r for r in records if r.tehsil_id is None), None)

            if not district_rec:
                hq_rec = next((r for r in records if hq_tehsil and r.tehsil_id == hq_tehsil.id), None)
                if hq_rec:
                    min_p, max_p, modal_p = hq_rec.min_price, hq_rec.max_price, hq_rec.modal_price
                else:
                    valid_modals = [r.modal_price for r in records if r.modal_price is not None]
                    valid_mins = [r.min_price for r in records if r.min_price is not None]
                    valid_maxs = [r.max_price for r in records if r.max_price is not None]

                    modal_p = round(sum(valid_modals) / len(valid_modals), 2) if valid_modals else None
                    min_p = round(sum(valid_mins) / len(valid_mins), 2) if valid_mins else None
                    max_p = round(sum(valid_maxs) / len(valid_maxs), 2) if valid_maxs else None

                if any(p is not None for p in [min_p, max_p, modal_p]):
                    bench = AmisPriceRecord(
                        district_id=dist.id,
                        tehsil_id=None,
                        commodity_id=comm_id,
                        min_price=min_p,
                        max_price=max_p,
                        modal_price=modal_p,
                        price_date=price_date,
                        is_inherited=True,
                        inheritance_source="TEHSIL_TO_DISTRICT"
                    )
                    session.add(bench)
                    district_benchmarks[comm_id] = bench
                    tehsil_to_district_count += 1
            else:
                district_benchmarks[comm_id] = district_rec

        await session.flush()

        # ----------------------------------------------------------------------
        # Rule 2: Propagate Benchmark to Missing Tehsils (District -> Tehsil)
        # ----------------------------------------------------------------------
        for comm_id, bench in district_benchmarks.items():
            existing_tehsil_ids_for_comm = {
                r.tehsil_id for r in comm_map.get(comm_id, []) if r.tehsil_id is not None
            }

            for t_id in tehsil_ids:
                if t_id not in existing_tehsil_ids_for_comm:
                    inherited_tehsil_rec = AmisPriceRecord(
                        district_id=dist.id,
                        tehsil_id=t_id,
                        commodity_id=comm_id,
                        min_price=bench.min_price,
                        max_price=bench.max_price,
                        modal_price=bench.modal_price,
                        price_date=price_date,
                        is_inherited=True,
                        inheritance_source="DISTRICT_TO_TEHSIL"
                    )
                    session.add(inherited_tehsil_rec)
                    district_to_tehsil_count += 1

    await session.commit()
    logger.info(
        f"[FALLBACK] Resolution complete for {price_date}: "
        f"TEHSIL_TO_DISTRICT={tehsil_to_district_count}, "
        f"DISTRICT_TO_TEHSIL={district_to_tehsil_count}."
    )
    return {
        "tehsil_to_district_count": tehsil_to_district_count,
        "district_to_tehsil_count": district_to_tehsil_count,
    }


# ==============================================================================
# 4. PSBA Ingestion Pipeline (1 Run Per Day & Stored DB Serving)
# ==============================================================================

async def scrape_and_ingest_psba(
    session: AsyncSession,
    target_city_id: Optional[int] = None,
    target_date: Optional[date] = None,
    force: bool = False
) -> Dict[str, Any]:
    """
    Ingests live commodity prices from the official Punjab Sahulat Bazaars Authority API.
    Skips if today is already scraped (unless force=True).
    All user queries are served strictly from the database.
    """
    await seed_psba_metadata(session)

    effective_date = target_date or get_effective_price_date("psba")

    # Idempotency check: skip if already scraped today
    if not force and not target_city_id:
        already_scraped = await has_scraped_today_psba(session, effective_date)
        if already_scraped:
            logger.info(f"[PSBA] Data already exists for {effective_date}. Skipping duplicate scrape.")
            return {
                "status": "skipped",
                "message": f"Data already scraped for {effective_date}. Serving stored database records.",
                "date": effective_date.isoformat(),
            }

    async with get_psba_http_client() as client:
        # 1. Fetch available PSBA districts from remote API
        raw_districts = await fetch_psba_districts_list(client)
        if not raw_districts:
            logger.error("[PSBA] Could not retrieve districts from PSBA API.")
            return {"status": "error", "message": "Failed to reach PSBA API."}

        # 2. Local City Mapping
        city_stmt = select(PsbaCity)
        if target_city_id:
            city_stmt = city_stmt.where(PsbaCity.id == target_city_id)
        local_cities = {c.name.lower(): c for c in (await session.scalars(city_stmt)).all()}

        # 3. Cache Existing PSBA Commodities
        comm_stmt = select(PsbaCommodity)
        existing_commodities = {c.name.lower(): c for c in (await session.scalars(comm_stmt)).all()}

        total_records_ingested = 0
        cities_processed = 0

        for dist_item in raw_districts:
            d_id = dist_item["id"]
            d_name = dist_item["name"]

            # Filter if target_city_id was specified
            if target_city_id:
                city_obj = local_cities.get(d_name.lower())
                if not city_obj or city_obj.id != target_city_id:
                    continue
            else:
                city_obj = local_cities.get(d_name.lower())
                if not city_obj:
                    city_obj = PsbaCity(name=d_name, psba_district_id=d_id)
                    session.add(city_obj)
                    await session.flush()
                    local_cities[d_name.lower()] = city_obj
                elif not city_obj.psba_district_id:
                    city_obj.psba_district_id = d_id

            # 4. Fetch Prices for District
            prices_data = await fetch_psba_prices_by_district(client, d_id)
            if not prices_data:
                continue

            cities_processed += 1

            # Purge existing records for this city and date
            await session.execute(
                delete(PsbaPriceRecord).where(
                    PsbaPriceRecord.city_id == city_obj.id,
                    PsbaPriceRecord.price_date == effective_date
                )
            )

            for raw_p in prices_data:
                parsed = parse_psba_raw_item(raw_p)
                comm_name = parsed["commodity_name"]
                if not comm_name or comm_name.lower() == "unknown":
                    continue

                comm_obj = existing_commodities.get(comm_name.lower())
                if not comm_obj:
                    comm_obj = PsbaCommodity(
                        name=comm_name,
                        category=parsed["category"],
                        unit=parsed["unit"]
                    )
                    session.add(comm_obj)
                    await session.flush()
                    existing_commodities[comm_name.lower()] = comm_obj
                else:
                    if parsed["category"] and comm_obj.category != parsed["category"]:
                        comm_obj.category = parsed["category"]
                    if parsed["unit"] and comm_obj.unit != parsed["unit"]:
                        comm_obj.unit = parsed["unit"]

                if parsed["psba_price"] is not None:
                    p_rec = PsbaPriceRecord(
                        city_id=city_obj.id,
                        commodity_id=comm_obj.id,
                        price=parsed["psba_price"],
                        market_price=parsed.get("open_market_price"),
                        price_date=effective_date
                    )
                    session.add(p_rec)
                    total_records_ingested += 1

        await session.commit()
        logger.info(f"[PSBA] Ingested {total_records_ingested} price records for date {effective_date}.")

        # 5. Enforce 7-Day Data Retention Policy
        cleanup_stats = await cleanup_old_records(session, days=7)

        return {
            "status": "success",
            "cities_processed": cities_processed,
            "total_records_ingested": total_records_ingested,
            "retention_cleanup": cleanup_stats,
            "date": effective_date.isoformat()
        }


# ==============================================================================
# 5. 7-Day Data Retention Engine
# ==============================================================================

async def cleanup_old_records(session: AsyncSession, days: int = 7) -> Dict[str, Any]:
    """
    Strict 7-Day Data Retention Policy.
    Deletes all price records older than 7 days from both AMIS and PSBA tables.
    Runs automatically after every scraper execution and scheduler cycle.
    """
    cutoff_date = date.today() - timedelta(days=days)
    amis_del = await session.execute(
        delete(AmisPriceRecord).where(AmisPriceRecord.price_date < cutoff_date)
    )
    psba_del = await session.execute(
        delete(PsbaPriceRecord).where(PsbaPriceRecord.price_date < cutoff_date)
    )
    await session.commit()
    logger.info(
        f"[RETENTION] Cleaned up records older than {cutoff_date} ({days} days): "
        f"AMIS deleted={amis_del.rowcount}, PSBA deleted={psba_del.rowcount}"
    )
    return {
        "cutoff_date": cutoff_date.isoformat(),
        "retention_days": days,
        "amis_records_deleted": amis_del.rowcount,
        "psba_records_deleted": psba_del.rowcount,
    }


# ==============================================================================
# 6. Optimized Database Query Services (3-Day Fallback Search & N+1 Elimination)
# ==============================================================================

async def get_all_amis_districts(session: AsyncSession) -> List[AmisDistrict]:
    """
    Fetches all 36 districts with nested tehsils using selectinload.
    Completely eliminates N+1 queries.
    """
    stmt = (
        select(AmisDistrict)
        .options(selectinload(AmisDistrict.tehsils))
        .order_by(AmisDistrict.name)
    )
    return list((await session.scalars(stmt)).all())


async def get_amis_district_by_id(session: AsyncSession, district_id: int) -> Optional[AmisDistrict]:
    """Fetches a single district with its tehsils eagerly loaded."""
    stmt = (
        select(AmisDistrict)
        .where(AmisDistrict.id == district_id)
        .options(selectinload(AmisDistrict.tehsils))
    )
    return (await session.scalars(stmt)).first()


PUNJAB_DISTRICT_ALIASES = {
    "dera ghazi khan": "DGKhan",
    "dg khan": "DGKhan",
    "dgkhan": "DGKhan",
    "toba tek singh": "TTSing",
    "ttsingh": "TTSing",
    "ttsing": "TTSing",
    "nankana sahib": "Nankana Sb.",
    "nankana sb.": "Nankana Sb.",
    "nankana sb": "Nankana Sb.",
    "mandi bahauddin": "MandiBahaudin",
    "mandi bahaudin": "MandiBahaudin",
    "rahim yar khan": "RahimYarKhan",
    "rahim parkhan": "RahimYarKhan",
}


async def get_amis_district_by_identifier(session: AsyncSession, identifier: Any) -> Optional[AmisDistrict]:
    """Fetches a single district by its numeric ID or string name (case-insensitive with alias resolution)."""
    if isinstance(identifier, int) or (isinstance(identifier, str) and identifier.isdigit()):
        d_id = int(identifier)
        stmt = (
            select(AmisDistrict)
            .where(AmisDistrict.id == d_id)
            .options(selectinload(AmisDistrict.tehsils))
        )
    else:
        name_str = str(identifier).strip()
        canon_name = PUNJAB_DISTRICT_ALIASES.get(name_str.lower(), name_str)
        stmt = (
            select(AmisDistrict)
            .where(or_(
                func.lower(AmisDistrict.name) == name_str.lower(),
                func.lower(AmisDistrict.name) == canon_name.lower()
            ))
            .options(selectinload(AmisDistrict.tehsils))
        )
    return (await session.scalars(stmt)).first()


_market_refresh_lock = asyncio.Lock()


async def ensure_fresh_market_data(session: AsyncSession, service: str = "amis") -> bool:
    """
    Evaluates whether market price data for the active trading date is present in DB.
    If missing and within trading hours, triggers an opportunistic refresh.
    Guarded by asyncio.Lock to prevent concurrent duplicate scrapes.
    Returns True if current data exists or was freshly scraped, False if scrape failed/skipped.
    """
    if config("DISABLE_STARTUP_SCRAPE", default=False, cast=bool):
        return False

    pkt_tz = timezone(timedelta(hours=5))
    now_pkt = datetime.now(pkt_tz)
    cutoff = 6 if service.lower() == "amis" else 9
    if now_pkt.hour < cutoff:
        return False

    eff_date = get_effective_price_date(service, now_pkt)

    if service.lower() == "amis":
        present = await has_scraped_today_amis(session, eff_date)
    else:
        present = await has_scraped_today_psba(session, eff_date)

    if present:
        return True

    if _market_refresh_lock.locked():
        # Another worker or request is actively scraping; avoid waiting/blocking
        return False

    async with _market_refresh_lock:
        try:
            if service.lower() == "amis":
                if await has_scraped_today_amis(session, eff_date):
                    return True
                logger.info(f"[FRESHNESS] On-demand scrape triggered for AMIS active date {eff_date}...")
                await scrape_and_ingest_amis(session, target_date=eff_date)
                return True
            else:
                if await has_scraped_today_psba(session, eff_date):
                    return True
                logger.info(f"[FRESHNESS] On-demand scrape triggered for PSBA active date {eff_date}...")
                await scrape_and_ingest_psba(session, target_date=eff_date)
                return True
        except Exception as err:
            logger.warning(f"[FRESHNESS] On-demand {service} scrape encountered an error: {err}")
            return False


async def get_amis_district_prices(
    session: AsyncSession,
    district_identifier: Any,
    price_date: Optional[date] = None
) -> Tuple[Optional[AmisDistrict], Optional[date], List[AmisPriceRecord]]:
    """
    Queries district and tehsil prices strictly from database records.
    Uses joinedload(AmisPriceRecord.commodity) and joinedload(AmisPriceRecord.tehsil).
    
    Supports district_identifier as integer ID or case-insensitive district name (e.g. 'Lahore').
    3-Day Fallback Search:
    If price_date is omitted or has no data, systematically checks today, today-1, today-2,
    today-3 and then the latest available date within the 7-day retention window.
    """
    district = await get_amis_district_by_identifier(session, district_identifier)
    if not district:
        return None, None, []

    district_id = district.id

    # If price_date not provided, evaluate freshness and query the latest available date for this district
    if not price_date:
        await ensure_fresh_market_data(session, service="amis")
        latest_date_stmt = (
            select(func.max(AmisPriceRecord.price_date))
            .where(AmisPriceRecord.district_id == district_id)
        )
        price_date = await session.scalar(latest_date_stmt)

    if not price_date:
        return district, None, []

    stmt = (
        select(AmisPriceRecord)
        .where(
            AmisPriceRecord.district_id == district_id,
            AmisPriceRecord.price_date == price_date
        )
        .options(
            joinedload(AmisPriceRecord.commodity),
            joinedload(AmisPriceRecord.tehsil)
        )
        .order_by(AmisPriceRecord.commodity_id, AmisPriceRecord.tehsil_id)
    )
    records = list((await session.scalars(stmt)).all())

    # 3-Day Fallback Search if no records found for the requested date
    if not records:
        for day_offset in range(1, 4):
            trial_date = price_date - timedelta(days=day_offset)
            trial_stmt = (
                select(AmisPriceRecord)
                .where(
                    AmisPriceRecord.district_id == district_id,
                    AmisPriceRecord.price_date == trial_date
                )
                .options(
                    joinedload(AmisPriceRecord.commodity),
                    joinedload(AmisPriceRecord.tehsil)
                )
                .order_by(AmisPriceRecord.commodity_id, AmisPriceRecord.tehsil_id)
            )
            trial_records = list((await session.scalars(trial_stmt)).all())
            if trial_records:
                return district, trial_date, trial_records

        # Broad fallback to latest date within 7-day window
        fallback_date_stmt = (
            select(func.max(AmisPriceRecord.price_date))
            .where(AmisPriceRecord.district_id == district_id)
        )
        latest_date = await session.scalar(fallback_date_stmt)
        if latest_date and latest_date != price_date:
            price_date = latest_date
            stmt = (
                select(AmisPriceRecord)
                .where(
                    AmisPriceRecord.district_id == district_id,
                    AmisPriceRecord.price_date == price_date
                )
                .options(
                    joinedload(AmisPriceRecord.commodity),
                    joinedload(AmisPriceRecord.tehsil)
                )
                .order_by(AmisPriceRecord.commodity_id, AmisPriceRecord.tehsil_id)
            )
            records = list((await session.scalars(stmt)).all())

    return district, price_date, records


async def get_amis_tehsil_prices(
    session: AsyncSession,
    tehsil_id: int,
    price_date: Optional[date] = None
) -> Tuple[Optional[AmisTehsil], Optional[date], List[AmisPriceRecord]]:
    """
    Queries prices for a specific Tehsil strictly from database records.
    3-Day Fallback Search: if requested date has no records, checks today-1, today-2, today-3.
    """
    tehsil_stmt = (
        select(AmisTehsil)
        .where(AmisTehsil.id == tehsil_id)
        .options(joinedload(AmisTehsil.district))
    )
    tehsil = (await session.scalars(tehsil_stmt)).first()
    if not tehsil:
        return None, None, []

    if not price_date:
        await ensure_fresh_market_data(session, service="amis")
        latest_date_stmt = (
            select(func.max(AmisPriceRecord.price_date))
            .where(AmisPriceRecord.tehsil_id == tehsil_id)
        )
        price_date = await session.scalar(latest_date_stmt)

    if not price_date:
        return tehsil, None, []

    stmt = (
        select(AmisPriceRecord)
        .where(
            AmisPriceRecord.tehsil_id == tehsil_id,
            AmisPriceRecord.price_date == price_date
        )
        .options(joinedload(AmisPriceRecord.commodity))
        .order_by(AmisPriceRecord.commodity_id)
    )
    records = list((await session.scalars(stmt)).all())

    # 3-Day Fallback Search
    if not records:
        for day_offset in range(1, 4):
            trial_date = price_date - timedelta(days=day_offset)
            trial_stmt = (
                select(AmisPriceRecord)
                .where(
                    AmisPriceRecord.tehsil_id == tehsil_id,
                    AmisPriceRecord.price_date == trial_date
                )
                .options(joinedload(AmisPriceRecord.commodity))
                .order_by(AmisPriceRecord.commodity_id)
            )
            trial_records = list((await session.scalars(trial_stmt)).all())
            if trial_records:
                return tehsil, trial_date, trial_records

        # Broad fallback
        fallback_date_stmt = (
            select(func.max(AmisPriceRecord.price_date))
            .where(AmisPriceRecord.tehsil_id == tehsil_id)
        )
        latest_date = await session.scalar(fallback_date_stmt)
        if latest_date and latest_date != price_date:
            price_date = latest_date
            stmt = (
                select(AmisPriceRecord)
                .where(
                    AmisPriceRecord.tehsil_id == tehsil_id,
                    AmisPriceRecord.price_date == price_date
                )
                .options(joinedload(AmisPriceRecord.commodity))
                .order_by(AmisPriceRecord.commodity_id)
            )
            records = list((await session.scalars(stmt)).all())

    return tehsil, price_date, records


async def get_all_amis_commodities(session: AsyncSession) -> List[AmisCommodity]:
    """Lists all 136 AMIS commodities ordered by category and ID."""
    stmt = select(AmisCommodity).order_by(AmisCommodity.id)
    return list((await session.scalars(stmt)).all())


async def get_all_psba_cities(session: AsyncSession) -> List[PsbaCity]:
    """Lists supported PSBA cities."""
    stmt = select(PsbaCity).order_by(PsbaCity.name)
    return list((await session.scalars(stmt)).all())


async def get_psba_city_by_identifier(session: AsyncSession, identifier: Any) -> Optional[PsbaCity]:
    """Fetches a single PSBA city by numeric ID or city name (case-insensitive)."""
    if isinstance(identifier, int) or (isinstance(identifier, str) and identifier.isdigit()):
        c_id = int(identifier)
        stmt = select(PsbaCity).where(PsbaCity.id == c_id)
    else:
        name_str = str(identifier).strip()
        stmt = select(PsbaCity).where(func.lower(PsbaCity.name) == name_str.lower())
    return (await session.scalars(stmt)).first()


async def get_psba_city_prices(
    session: AsyncSession,
    city_identifier: Any,
    price_date: Optional[date] = None
) -> Tuple[Optional[PsbaCity], Optional[date], List[PsbaPriceRecord]]:
    """
    Retrieves prices for a given PSBA city strictly from stored database records.
    Uses joinedload(PsbaPriceRecord.commodity) to eliminate N+1 queries.
    Supports city_identifier as integer ID or case-insensitive city name (e.g. 'Lahore').
    3-Day Fallback Search: if requested date has no records, checks today-1, today-2, today-3.
    """
    city = await get_psba_city_by_identifier(session, city_identifier)
    if not city:
        return None, None, []

    city_id = city.id

    if not price_date:
        await ensure_fresh_market_data(session, service="psba")
        latest_date_stmt = (
            select(func.max(PsbaPriceRecord.price_date))
            .where(PsbaPriceRecord.city_id == city_id)
        )
        price_date = await session.scalar(latest_date_stmt)

    if not price_date:
        return city, None, []

    stmt = (
        select(PsbaPriceRecord)
        .where(
            PsbaPriceRecord.city_id == city_id,
            PsbaPriceRecord.price_date == price_date
        )
        .options(joinedload(PsbaPriceRecord.commodity))
        .order_by(PsbaPriceRecord.commodity_id)
    )
    records = list((await session.scalars(stmt)).all())

    # 3-Day Fallback Search
    if not records:
        for day_offset in range(1, 4):
            trial_date = price_date - timedelta(days=day_offset)
            trial_stmt = (
                select(PsbaPriceRecord)
                .where(
                    PsbaPriceRecord.city_id == city_id,
                    PsbaPriceRecord.price_date == trial_date
                )
                .options(joinedload(PsbaPriceRecord.commodity))
                .order_by(PsbaPriceRecord.commodity_id)
            )
            trial_records = list((await session.scalars(trial_stmt)).all())
            if trial_records:
                return city, trial_date, trial_records

        # Broad fallback
        fallback_date_stmt = (
            select(func.max(PsbaPriceRecord.price_date))
            .where(PsbaPriceRecord.city_id == city_id)
        )
        latest_date = await session.scalar(fallback_date_stmt)
        if latest_date and latest_date != price_date:
            price_date = latest_date
            stmt = (
                select(PsbaPriceRecord)
                .where(
                    PsbaPriceRecord.city_id == city_id,
                    PsbaPriceRecord.price_date == price_date
                )
                .options(joinedload(PsbaPriceRecord.commodity))
                .order_by(PsbaPriceRecord.commodity_id)
            )
            records = list((await session.scalars(stmt)).all())

    return city, price_date, records


# ==============================================================================
# 7. Automated Daily Scheduler Daemon (Idempotent 1-Time Run & No Boot-Run)
# ==============================================================================

async def start_background_scheduler():
    """
    Automated Background Scraper & Retention Daemon:
    1. First-Run / On-Startup Ingestion Check:
       Checks if today's price records exist in the database (Asia/Karachi).
       If today's data is missing (or table is empty on first run), immediately
       triggers background ingestion for AMIS and PSBA so the website is populated.
    2. Daily Morning Scheduled Scrapes:
       - AMIS Mandi prices: daily at 06:00 - 07:00 AM PKT (UTC+5), strictly once per day.
       - PSBA Sahulat Bazaar: daily at 09:00 - 10:00 AM PKT (UTC+5), strictly once per day.
    3. Day Transition & Retention:
       Idempotent daily tracking resets at 00:00. Automatically prunes records older than 7 days.
    """
    from app.db.config import async_session

    logger.info("[SCHEDULER] Daily Scraper Daemon initialized (AMIS @ 06:00-07:00 PKT | PSBA @ 09:00-10:00 PKT | 1 run/day).")
    
    pkt_tz = timezone(timedelta(hours=5))
    now_pkt = datetime.now(pkt_tz)
    boot_date = now_pkt.date()

    last_amis_run_date: Optional[date] = None
    last_psba_run_date: Optional[date] = None

    # Step 1: Initial Bootstrap Scrape on Startup if data is missing for active trading date
    async def initial_bootstrap_scrape():
        nonlocal last_amis_run_date, last_psba_run_date
        disable_startup_scrape = config("DISABLE_STARTUP_SCRAPE", default=False, cast=bool)
        if disable_startup_scrape:
            logger.info("[SCHEDULER] Startup bootstrap scrape bypassed via DISABLE_STARTUP_SCRAPE=True. Existing price records retained.")
            return

        try:
            async with async_session() as session:

                now_pkt = datetime.now(pkt_tz)
                boot_amis_date = get_effective_price_date("amis", now_pkt)
                boot_psba_date = get_effective_price_date("psba", now_pkt)

                amis_present = await has_scraped_today_amis(session, boot_amis_date)
                psba_present = await has_scraped_today_psba(session, boot_psba_date)

                if amis_present:
                    last_amis_run_date = now_pkt.date()
                    logger.info(f"[SCHEDULER] AMIS data already verified in DB for active trading cycle. Will not re-scrape on boot.")
                else:
                    logger.info(f"[SCHEDULER] No AMIS price data found in DB for active trading date ({boot_amis_date}). Starting background bootstrap scrape...")
                    try:
                        res = await scrape_and_ingest_amis(session, target_date=boot_amis_date, force=True)
                        last_amis_run_date = now_pkt.date()
                        logger.info(f"[SCHEDULER] Startup AMIS scrape completed successfully: {res.get('status')} ({res.get('total_records_ingested', 0)} records).")
                    except Exception as err:
                        logger.error(f"[SCHEDULER] Startup AMIS scrape error: {err}", exc_info=True)

                if psba_present:
                    last_psba_run_date = now_pkt.date()
                    logger.info(f"[SCHEDULER] PSBA data already verified in DB for active trading cycle. Will not re-scrape on boot.")
                else:
                    logger.info(f"[SCHEDULER] No PSBA price data found in DB for active trading date ({boot_psba_date}). Starting background bootstrap scrape...")
                    try:
                        res = await scrape_and_ingest_psba(session, target_date=boot_psba_date)
                        last_psba_run_date = boot_psba_date
                        logger.info(f"[SCHEDULER] Startup PSBA scrape completed successfully: {res.get('status')} ({res.get('total_records_ingested', 0)} records).")
                    except Exception as err:
                        logger.error(f"[SCHEDULER] Startup PSBA scrape error: {err}", exc_info=True)
        except Exception as e:
            logger.warning(f"[SCHEDULER] Error during initial bootstrap check: {e}")

    # Launch bootstrap check non-blockingly
    asyncio.create_task(initial_bootstrap_scrape())

    # Step 2: Main Recurring Schedule Loop
    while True:
        try:
            now_pkt = datetime.now(pkt_tz)
            current_date = now_pkt.date()
            current_hour = now_pkt.hour

            effective_amis_date = get_effective_price_date("amis", now_pkt)
            effective_psba_date = get_effective_price_date("psba", now_pkt)

            # 1. Check AMIS Scrape Window (06:00 AM PKT onwards for active trading cycle)
            if current_hour >= 6 and last_amis_run_date != effective_amis_date:
                async with async_session() as session:
                    already_scraped = await has_scraped_today_amis(session, effective_amis_date)
                    if not already_scraped:
                        logger.info(f"[SCHEDULER] AMIS window reached (PKT hour {current_hour}:00). Active trading date: {effective_amis_date}. Initiating scrape...")
                        try:
                            res = await scrape_and_ingest_amis(session, target_date=effective_amis_date)
                            logger.info(f"[SCHEDULER] AMIS scrape completed: {res.get('status')} ({res.get('total_records_ingested', 0)} records).")
                        except Exception as err:
                            logger.error(f"[SCHEDULER] Error during scheduled AMIS scrape: {err}", exc_info=True)
                    else:
                        logger.info(f"[SCHEDULER] AMIS data already present for {effective_amis_date}. Skipping duplicate run.")
                    last_amis_run_date = effective_amis_date

            # 2. Check PSBA Scrape Window (09:00 AM PKT onwards for active trading cycle)
            if current_hour >= 9 and last_psba_run_date != effective_psba_date:
                async with async_session() as session:
                    already_scraped = await has_scraped_today_psba(session, effective_psba_date)
                    if not already_scraped:
                        logger.info(f"[SCHEDULER] PSBA window reached (PKT hour {current_hour}:00). Active trading date: {effective_psba_date}. Initiating scrape...")
                        try:
                            res = await scrape_and_ingest_psba(session, target_date=effective_psba_date)
                            logger.info(f"[SCHEDULER] PSBA scrape completed: {res.get('status')} ({res.get('total_records_ingested', 0)} records).")
                        except Exception as err:
                            logger.error(f"[SCHEDULER] Error during scheduled PSBA scrape: {err}", exc_info=True)
                    else:
                        logger.info(f"[SCHEDULER] PSBA data already present for {effective_psba_date}. Skipping duplicate run.")
                    last_psba_run_date = effective_psba_date

        except asyncio.CancelledError:
            logger.info("[SCHEDULER] Background scraper daemon cancelled cleanly.")
            break
        except Exception as exc:
            logger.error(f"[SCHEDULER] Unexpected loop error: {exc}", exc_info=True)

        # Poll every 45 seconds
        await asyncio.sleep(45)
