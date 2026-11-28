"""
FastAPI route registrations for AMIS and PSBA Scraper & API Engine.
Separated into dedicated router groupings with complete documentation and schemas.
"""

import re
from datetime import datetime, date
from typing import Optional, List, Dict
from fastapi import APIRouter, Depends, HTTPException, status, BackgroundTasks, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.config import get_session
from app.account.deps import require_admin, get_current_user
from app.account.models import User

from .schemas import (
    AmisDistrictOut,
    AmisTehsilOut,
    AmisCommodityOut,
    AmisCommoditiesGroupedResponse,
    AmisPriceRecordOut,
    AmisDistrictPricesResponse,
    AmisTehsilPricesResponse,
    AmisTriggerRequest,
    AmisTriggerResponse,
    PsbaCityOut,
    PsbaCommodityOut,
    PsbaPriceRecordOut,
    PsbaCityPricesResponse,
    PsbaTriggerRequest,
    PsbaTriggerResponse,
    ScraperHealthOut,
)
from .commodity_categories import classify_commodity, COMMODITY_CATEGORIES
from .services import (
    seed_amis_metadata,
    seed_psba_metadata,
    scrape_and_ingest_amis,
    scrape_and_ingest_psba,
    get_all_amis_districts,
    get_amis_district_by_id,
    get_amis_district_prices,
    get_amis_tehsil_prices,
    get_all_amis_commodities,
    get_all_psba_cities,
    get_psba_city_prices,
    get_effective_price_date,
    AmisPriceRecord,
    AmisDistrict,
    AmisTehsil,
    AmisCommodity,
    PsbaCity,
    PsbaCommodity,
    PsbaPriceRecord,
)
from sqlalchemy import select, func

# Dedicated routers
amis_router = APIRouter(prefix="/api/v1/amis", tags=["AMIS Scraper & Prices"])
psba_router = APIRouter(prefix="/api/v1/psba", tags=["PSBA Sahulat Bazaar"])
unified_scraper_router = APIRouter(prefix="/api/v1/scraper", tags=["Scraper Administration"])


# ==============================================================================
# Background worker task functions
# ==============================================================================

async def _run_amis_scrape_background(district_id: Optional[int], target_date: Optional[date]):
    """Background task to run AMIS scraper without blocking the API client."""
    from app.db.config import async_session
    async with async_session() as session:
        try:
            await scrape_and_ingest_amis(session, target_district_id=district_id, target_date=target_date)
        except Exception as e:
            import logging
            logging.getLogger("foodguard.scraper").error(f"Background AMIS scrape failed: {e}")


async def _run_psba_scrape_background(city_id: Optional[int], target_date: Optional[date]):
    """Background task to run PSBA scraper without blocking the API client."""
    from app.db.config import async_session
    async with async_session() as session:
        try:
            await scrape_and_ingest_psba(session, target_city_id=city_id, target_date=target_date)
        except Exception as e:
            import logging
            logging.getLogger("foodguard.scraper").error(f"Background PSBA scrape failed: {e}")


# ==============================================================================
# AMIS Endpoints (/api/v1/amis)
# ==============================================================================

@amis_router.post(
    "/trigger",
    response_model=AmisTriggerResponse,
    summary="Trigger AMIS Web Scraper (Admin Only)",
    description="Asynchronously triggers the AMIS scraping pipeline across Punjab districts/tehsils with fallback inheritance."
)
async def trigger_amis_scraper(
    payload: Optional[AmisTriggerRequest] = None,
    background_tasks: BackgroundTasks = BackgroundTasks(),
    admin_user: User = Depends(require_admin),
    session: AsyncSession = Depends(get_session)
):
    # Ensure metadata exists before triggering
    await seed_amis_metadata(session)

    dist_id = payload.district_id if payload else None
    raw_date = payload.date_str if payload else None
    parsed_date = None
    if raw_date:
        try:
            parsed_date = datetime.strptime(raw_date, "%Y-%m-%d").date()
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid date format. Use YYYY-MM-DD.")

    background_tasks.add_task(_run_amis_scrape_background, dist_id, parsed_date)

    districts_count = 1 if dist_id else 36
    return AmisTriggerResponse(
        status="queued",
        message="AMIS Punjab agricultural price scraper initiated in background.",
        districts_queued=districts_count,
        target_date=(parsed_date or get_effective_price_date("amis")).isoformat()
    )


@amis_router.get(
    "/districts",
    response_model=List[AmisDistrictOut],
    summary="List all 36 Punjab Districts with Tehsils",
    description="Returns all 36 administrative districts with nested tehsils and tehsil counts using eager selectinload (zero N+1 queries)."
)
async def list_amis_districts(session: AsyncSession = Depends(get_session)):
    await seed_amis_metadata(session)
    districts = await get_all_amis_districts(session)
    results = []
    for d in districts:
        tehsil_models = [AmisTehsilOut.model_validate(t) for t in d.tehsils]
        results.append(
            AmisDistrictOut(
                id=d.id,
                name=d.name,
                created_at=d.created_at,
                tehsil_count=len(tehsil_models),
                tehsils=tehsil_models
            )
        )
    return results


@amis_router.get(
    "/prices/{district_identifier}",
    response_model=AmisDistrictPricesResponse,
    summary="Get District and Tehsil Commodity Prices by ID or Name",
    description="Returns price list for a district, including aggregated or fallback inherited values. Uses joinedload."
)
@amis_router.get(
    "/districts/{district_identifier}/prices",
    response_model=AmisDistrictPricesResponse,
    summary="Get District and Tehsil Commodity Prices by Name or ID"
)
async def get_district_prices(
    district_identifier: str,
    price_date: Optional[str] = Query(None, description="Optional date filter YYYY-MM-DD"),
    tehsil: Optional[str] = Query(None, description="Optional tehsil name or ID filter"),
    category: Optional[str] = Query(None, description="Optional commodity category filter"),
    session: AsyncSession = Depends(get_session)
):
    filter_date = None
    if price_date:
        try:
            filter_date = datetime.strptime(price_date, "%Y-%m-%d").date()
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid date format. Use YYYY-MM-DD.")

    district, effective_date, records = await get_amis_district_prices(session, district_identifier, filter_date)
    if not district:
        raise HTTPException(status_code=404, detail="District not found.")

    if tehsil:
        clean_teh = re.sub(r"[^a-zA-Z0-9]", "", tehsil.lower())
        records = [
            r for r in records
            if r.tehsil and (
                clean_teh == re.sub(r"[^a-zA-Z0-9]", "", r.tehsil.name.lower())
                or clean_teh in re.sub(r"[^a-zA-Z0-9]", "", r.tehsil.name.lower())
            )
        ]

    # Group by commodity_id to aggregate across mandis and eliminate duplicate rows
    comm_groups: Dict[int, List[AmisPriceRecord]] = {}
    for r in records:
        comm_groups.setdefault(r.commodity_id, []).append(r)

    price_outs = []
    direct_count = 0
    inherited_count = 0

    for comm_id, group in sorted(comm_groups.items(), key=lambda x: x[0]):
        bench_rec = next((r for r in group if r.tehsil_id is None), None)
        valid_mins = [r.min_price for r in group if r.min_price is not None]
        valid_maxs = [r.max_price for r in group if r.max_price is not None]
        valid_modals = [r.modal_price for r in group if r.modal_price is not None]
        first_r = group[0]

        if bench_rec and (bench_rec.modal_price is not None or not valid_modals):
            chosen_rec = bench_rec
            min_p = bench_rec.min_price
            max_p = bench_rec.max_price
            modal_p = bench_rec.modal_price
            is_inh = bench_rec.is_inherited
            inh_src = bench_rec.inheritance_source or "DISTRICT_BENCHMARK"
            tehsil_lbl = "All District Mandis (Aggregated)"
        else:
            chosen_rec = first_r
            min_p = min(valid_mins) if valid_mins else None
            max_p = max(valid_maxs) if valid_maxs else None
            modal_p = round(sum(valid_modals) / len(valid_modals), 2) if valid_modals else None
            is_inh = any(r.is_inherited for r in group)
            inh_src = "DISTRICT_AGGREGATE"
            if len(group) == 1 and first_r.tehsil:
                tehsil_lbl = first_r.tehsil.name
            else:
                tehsil_lbl = "All District Mandis (Aggregated)"

        if is_inh:
            inherited_count += 1
        else:
            direct_count += 1

        comm_item_name = chosen_rec.commodity.name if chosen_rec.commodity else ""
        item_cat = classify_commodity(comm_item_name, chosen_rec.commodity.category if chosen_rec.commodity else None)
        price_outs.append(
            AmisPriceRecordOut(
                id=chosen_rec.id,
                district_id=district.id,
                tehsil_id=None if len(group) > 1 else chosen_rec.tehsil_id,
                commodity_id=comm_id,
                min_price=min_p,
                max_price=max_p,
                modal_price=modal_p,
                price_date=chosen_rec.price_date,
                is_inherited=is_inh,
                inheritance_source=inh_src,
                created_at=chosen_rec.created_at,
                commodity=AmisCommodityOut.model_validate(chosen_rec.commodity) if chosen_rec.commodity else None,
                tehsil_name=tehsil_lbl,
                district_name=district.name,
                category=item_cat
            )
        )

    if category and category.strip().lower() not in ("all", "all items", ""):
        req_cat = category.strip().lower()
        price_outs = [p for p in price_outs if p.category and p.category.lower() == req_cat]

    tehsil_outs = [AmisTehsilOut.model_validate(t) for t in district.tehsils]

    is_stale = (effective_date is not None and effective_date < get_effective_price_date("amis"))
    return AmisDistrictPricesResponse(
        district_id=district.id,
        district_name=district.name,
        price_date=effective_date,
        is_stale=is_stale,
        freshness_status="HISTORICAL_FALLBACK" if is_stale else "LIVE",
        total_records=len(price_outs),
        direct_records=direct_count,
        inherited_records=inherited_count,
        prices=price_outs,
        tehsils=tehsil_outs
    )


@amis_router.get(
    "/tehsils/{tehsil_id}/prices",
    response_model=AmisTehsilPricesResponse,
    summary="Get Specific Tehsil Prices with Fallback Tracking",
    description="Returns price list for a tehsil with is_inherited and inheritance_source indicators."
)
async def get_tehsil_prices(
    tehsil_id: int,
    price_date: Optional[str] = Query(None, description="Optional date filter YYYY-MM-DD"),
    category: Optional[str] = Query(None, description="Optional commodity category filter"),
    session: AsyncSession = Depends(get_session)
):
    filter_date = None
    if price_date:
        try:
            filter_date = datetime.strptime(price_date, "%Y-%m-%d").date()
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid date format. Use YYYY-MM-DD.")

    tehsil, effective_date, records = await get_amis_tehsil_prices(session, tehsil_id, filter_date)
    if not tehsil:
        raise HTTPException(status_code=404, detail="Tehsil not found.")

    price_outs = []
    direct_count = 0
    inherited_count = 0

    for r in records:
        if r.is_inherited:
            inherited_count += 1
        else:
            direct_count += 1

        comm_item_name = r.commodity.name if r.commodity else ""
        item_cat = classify_commodity(comm_item_name, r.commodity.category if r.commodity else None)
        price_outs.append(
            AmisPriceRecordOut(
                id=r.id,
                district_id=r.district_id,
                tehsil_id=r.tehsil_id,
                commodity_id=r.commodity_id,
                min_price=r.min_price,
                max_price=r.max_price,
                modal_price=r.modal_price,
                price_date=r.price_date,
                is_inherited=r.is_inherited,
                inheritance_source=r.inheritance_source,
                created_at=r.created_at,
                commodity=AmisCommodityOut.model_validate(r.commodity) if r.commodity else None,
                tehsil_name=tehsil.name,
                district_name=tehsil.district.name if tehsil.district else "",
                category=item_cat
            )
        )

    if category and category.strip().lower() not in ("all", "all items", ""):
        req_cat = category.strip().lower()
        price_outs = [p for p in price_outs if p.category and p.category.lower() == req_cat]

    is_stale = (effective_date is not None and effective_date < get_effective_price_date("amis"))
    return AmisTehsilPricesResponse(
        tehsil_id=tehsil.id,
        tehsil_name=tehsil.name,
        district_id=tehsil.district_id,
        district_name=tehsil.district.name if tehsil.district else "",
        is_district_headquarter=tehsil.is_district_headquarter,
        price_date=effective_date,
        is_stale=is_stale,
        freshness_status="HISTORICAL_FALLBACK" if is_stale else "LIVE",
        total_records=len(price_outs),
        direct_records=direct_count,
        inherited_records=inherited_count,
        prices=price_outs
    )


@amis_router.get(
    "/commodities",
    response_model=AmisCommoditiesGroupedResponse,
    summary="List AMIS Commodities Grouped by Category",
    description="Returns all 136 tracked commodities categorized into Grains, Vegetables, and Fruits."
)
async def list_amis_commodities(session: AsyncSession = Depends(get_session)):
    await seed_amis_metadata(session)
    commodities = await get_all_amis_commodities(session)

    grouped: Dict[str, List[AmisCommodityOut]] = {
        "Grains": [],
        "Vegetables": [],
        "Fruits": []
    }

    for c in commodities:
        cat = c.category or "Grains"
        if cat not in grouped:
            grouped[cat] = []
        grouped[cat].append(AmisCommodityOut.model_validate(c))

    return AmisCommoditiesGroupedResponse(
        total_count=len(commodities),
        categories=grouped
    )


# ==============================================================================
# PSBA Endpoints (/api/v1/psba)
# ==============================================================================

@psba_router.post(
    "/trigger",
    response_model=PsbaTriggerResponse,
    summary="Trigger PSBA Web Scraper (Admin Only)",
    description="Asynchronously triggers the Sahulat Bazaar daily rates scraper from the PSBA API."
)
async def trigger_psba_scraper(
    payload: Optional[PsbaTriggerRequest] = None,
    background_tasks: BackgroundTasks = BackgroundTasks(),
    admin_user: User = Depends(require_admin),
    session: AsyncSession = Depends(get_session)
):
    await seed_psba_metadata(session)

    city_id = payload.city_id if payload else None
    raw_date = payload.date_str if payload else None
    parsed_date = None
    if raw_date:
        try:
            parsed_date = datetime.strptime(raw_date, "%Y-%m-%d").date()
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid date format. Use YYYY-MM-DD.")

    background_tasks.add_task(_run_psba_scrape_background, city_id, parsed_date)

    return PsbaTriggerResponse(
        status="queued",
        message="PSBA Sahulat Bazaar scraper initiated in background.",
        cities_queued=1 if city_id else 31,
        target_date=(parsed_date or get_effective_price_date("psba")).isoformat()
    )


@psba_router.get(
    "/cities",
    response_model=List[PsbaCityOut],
    summary="List supported PSBA Cities",
    description="Returns all Punjab cities and model bazaars tracked under PSBA."
)
async def list_psba_cities(session: AsyncSession = Depends(get_session)):
    await seed_psba_metadata(session)
    cities = await get_all_psba_cities(session)
    return [PsbaCityOut.model_validate(c) for c in cities]


@psba_router.get(
    "/prices/{city_identifier}",
    response_model=PsbaCityPricesResponse,
    summary="Get Sahulat Bazaar Prices for City by ID or Name",
    description="Returns price records for a city grouped into PSBA categories (Vegetables, Fruits, Grains, Meat & Eggs, Pulses)."
)
@psba_router.get(
    "/cities/{city_identifier}/prices",
    response_model=PsbaCityPricesResponse,
    summary="Get Sahulat Bazaar Prices for City by Name or ID"
)
async def get_city_prices(
    city_identifier: str,
    price_date: Optional[str] = Query(None, description="Optional date filter YYYY-MM-DD"),
    category: Optional[str] = Query(None, description="Optional commodity category filter"),
    session: AsyncSession = Depends(get_session)
):
    filter_date = None
    if price_date:
        try:
            filter_date = datetime.strptime(price_date, "%Y-%m-%d").date()
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid date format. Use YYYY-MM-DD.")

    city, effective_date, records = await get_psba_city_prices(session, city_identifier, filter_date)
    if not city:
        raise HTTPException(status_code=404, detail="PSBA City not found.")

    categories_map: Dict[str, List[PsbaPriceRecordOut]] = {
        "Vegetables": [],
        "Fruits": [],
        "Grains": [],
        "Meat & Eggs": [],
        "Pulses": []
    }

    for r in records:
        comm_item_name = r.commodity.name if r.commodity else ""
        cat = classify_commodity(comm_item_name, r.commodity.category if r.commodity else None)
        if cat not in categories_map:
            categories_map[cat] = []

        categories_map[cat].append(
            PsbaPriceRecordOut(
                id=r.id,
                city_id=r.city_id,
                commodity_id=r.commodity_id,
                price=r.price,
                market_price=r.market_price,
                price_date=r.price_date,
                created_at=r.created_at,
                commodity=PsbaCommodityOut.model_validate(r.commodity) if r.commodity else None,
                category=cat
            )
        )

    if category and category.strip().lower() not in ("all", "all items", ""):
        req_cat = category.strip().lower()
        for k in list(categories_map.keys()):
            if k.lower() != req_cat:
                categories_map[k] = []

    is_stale = (effective_date is not None and effective_date < get_effective_price_date("psba"))
    return PsbaCityPricesResponse(
        city_id=city.id,
        city_name=city.name,
        price_date=effective_date,
        is_stale=is_stale,
        freshness_status="HISTORICAL_FALLBACK" if is_stale else "LIVE",
        total_items=len(records),
        categories=categories_map
    )


@psba_router.get(
    "/commodities",
    response_model=List[PsbaCommodityOut],
    summary="List PSBA Commodities",
    description="Returns all commodities tracked by Sahulat Bazaars."
)
async def list_psba_commodities(session: AsyncSession = Depends(get_session)):
    await seed_psba_metadata(session)
    comms = (await session.scalars(select(PsbaCommodity).order_by(PsbaCommodity.name))).all()
    return [PsbaCommodityOut.model_validate(c) for c in comms]


# ==============================================================================
# Unified / Backward Compatible Scraper Endpoints (/api/v1/scraper)
# ==============================================================================

@unified_scraper_router.get(
    "/health",
    response_model=ScraperHealthOut,
    summary="Scraper System Health & Seed Statistics"
)
async def scraper_health(session: AsyncSession = Depends(get_session)):
    await seed_amis_metadata(session)
    await seed_psba_metadata(session)

    amis_d_cnt = await session.scalar(select(func.count(AmisDistrict.id)))
    amis_t_cnt = await session.scalar(select(func.count(AmisTehsil.id)))
    amis_c_cnt = await session.scalar(select(func.count(AmisCommodity.id)))
    psba_city_cnt = await session.scalar(select(func.count(PsbaCity.id)))
    psba_comm_cnt = await session.scalar(select(func.count(PsbaCommodity.id)))

    latest_amis_d = await session.scalar(select(func.max(AmisPriceRecord.price_date)))
    latest_psba_d = await session.scalar(select(func.max(PsbaPriceRecord.price_date)))

    return ScraperHealthOut(
        status="healthy",
        amis_districts_seeded=amis_d_cnt or 0,
        amis_tehsils_seeded=amis_t_cnt or 0,
        amis_commodities_seeded=amis_c_cnt or 0,
        psba_cities_seeded=psba_city_cnt or 0,
        psba_commodities_seeded=psba_comm_cnt or 0,
        latest_amis_price_date=latest_amis_d,
        latest_psba_price_date=latest_psba_d
    )


# Aliases under /api/v1/scraper to satisfy all prompt specification endpoints:
@unified_scraper_router.post("/trigger", response_model=AmisTriggerResponse)
async def unified_trigger(
    payload: Optional[AmisTriggerRequest] = None,
    background_tasks: BackgroundTasks = BackgroundTasks(),
    admin_user: User = Depends(require_admin),
    session: AsyncSession = Depends(get_session)
):
    return await trigger_amis_scraper(payload, background_tasks, admin_user, session)


@unified_scraper_router.get("/districts", response_model=List[AmisDistrictOut])
async def unified_districts(session: AsyncSession = Depends(get_session)):
    return await list_amis_districts(session)


@unified_scraper_router.get(
    "/prices/latest",
    summary="Get Latest Unified Prices (AMIS + PSBA) for Live Table"
)
async def get_latest_unified_prices(
    district: Optional[str] = Query(None, description="Optional district filter"),
    tehsil: Optional[str] = Query(None, description="Optional tehsil / market city filter"),
    source: Optional[str] = Query(None, description="ALL, AMIS, or PSBA"),
    category: Optional[str] = Query(None, description="Optional category filter"),
    session: AsyncSession = Depends(get_session)
):
    target_dist = district or "Lahore"
    items = []

    # 1. AMIS prices
    if not source or source.upper() in ("ALL", "AMIS"):
        d, eff_date, amis_records = await get_amis_district_prices(session, target_dist)
        if d and amis_records:
            filter_tehsil_clean = re.sub(r"[^a-zA-Z0-9]", "", tehsil.lower()) if tehsil else None

            seen_items = set()
            for r in amis_records:
                tehsil_name = r.tehsil.name if r.tehsil else d.name

                if filter_tehsil_clean:
                    r_tehsil_clean = re.sub(r"[^a-zA-Z0-9]", "", tehsil_name.lower())
                    if filter_tehsil_clean != r_tehsil_clean and filter_tehsil_clean not in r_tehsil_clean:
                        continue

                c_name = r.commodity.name if r.commodity else f"Commodity {r.commodity_id}"
                
                # Deduplication key: ensure distinct commodity per tehsil / mandi
                dedup_key = (c_name, tehsil_name)
                if dedup_key in seen_items:
                    continue
                seen_items.add(dedup_key)

                cat_name = classify_commodity(c_name, r.commodity.category if r.commodity else None)
                items.append({
                    "commodity": c_name,
                    "category": cat_name,
                    "source": "AMIS",
                    "district": d.name,
                    "tehsil": tehsil_name,
                    "min_price": r.min_price,
                    "max_price": r.max_price,
                    "modal_price": r.modal_price,
                    "unit": "Kg" if not r.commodity or not r.commodity.unit else r.commodity.unit,
                    "price_date": r.price_date.isoformat() if r.price_date else str(eff_date)
                })

    # 2. PSBA prices
    if not source or source.upper() in ("ALL", "PSBA"):
        include_psba = True
        if tehsil and source and source.upper() != "PSBA":
            clean_teh = re.sub(r"[^a-zA-Z0-9]", "", tehsil.lower())
            clean_dist = re.sub(r"[^a-zA-Z0-9]", "", target_dist.lower())
            if clean_teh != clean_dist:
                include_psba = False

        if include_psba:
            c, psba_date, psba_records = await get_psba_city_prices(session, target_dist)
            if c and psba_records:
                for r in psba_records:
                    c_name = r.commodity.name if r.commodity else f"Commodity {r.commodity_id}"
                    cat_name = classify_commodity(c_name, r.commodity.category if r.commodity else None)
                    items.append({
                        "commodity": c_name,
                        "category": cat_name,
                        "source": "PSBA",
                        "district": c.name,
                        "tehsil": c.name,
                        "min_price": r.price,
                        "max_price": r.market_price or r.price,
                        "modal_price": r.price,
                        "unit": r.commodity.unit if r.commodity and r.commodity.unit else "Kg",
                        "price_date": r.price_date.isoformat() if r.price_date else str(psba_date)
                    })

    if category and category.strip().lower() not in ("all", "all items", ""):
        req_cat = category.strip().lower()
        items = [it for it in items if it.get("category", "").lower() == req_cat]

    active_trade_date = get_effective_price_date("amis")
    is_stale = any(item.get("price_date") and item["price_date"] < active_trade_date.isoformat() for item in items) if items else False
    return {
        "status": "success",
        "count": len(items),
        "is_stale": is_stale,
        "freshness_status": "HISTORICAL_FALLBACK" if is_stale else "LIVE",
        "active_trading_date": active_trade_date.isoformat(),
        "prices": items
    }


@unified_scraper_router.get("/districts/{district_identifier}/prices", response_model=AmisDistrictPricesResponse)
@unified_scraper_router.get("/prices/{district_identifier}", response_model=AmisDistrictPricesResponse)
async def unified_district_prices(
    district_identifier: str,
    price_date: Optional[str] = Query(None),
    tehsil: Optional[str] = Query(None),
    category: Optional[str] = Query(None),
    session: AsyncSession = Depends(get_session)
):
    return await get_district_prices(
        district_identifier=district_identifier,
        price_date=price_date,
        tehsil=tehsil,
        category=category,
        session=session
    )


@unified_scraper_router.get("/tehsils/{tehsil_id}/prices", response_model=AmisTehsilPricesResponse)
async def unified_tehsil_prices(
    tehsil_id: int,
    price_date: Optional[str] = Query(None),
    category: Optional[str] = Query(None),
    session: AsyncSession = Depends(get_session)
):
    return await get_tehsil_prices(
        tehsil_id=tehsil_id,
        price_date=price_date,
        category=category,
        session=session
    )


@unified_scraper_router.get("/commodities", response_model=AmisCommoditiesGroupedResponse)
async def unified_commodities(session: AsyncSession = Depends(get_session)):
    return await list_amis_commodities(session)
