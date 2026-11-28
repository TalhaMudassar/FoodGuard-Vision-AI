import hashlib
import logging
from typing import Optional, List, Dict
from fastapi import APIRouter, File, Form, UploadFile, Depends, HTTPException, status
from sqlalchemy import select, desc

from app.db.config import SessionDep
from app.account.deps import get_current_user
from app.account.models import User
from app.credits.models import UserWallet
from app.credits.services import verify_and_deduct_credit, refund_credit
from app.prediction.deps import get_current_user_with_credit
from app.prediction.models import PredictionHistory
from app.prediction.schemas import (
    CompositeFoodAnalysisResponse,
    MarketPriceSummary,
)
from app.prediction.services import (
    analyze_food_image,
    match_commodity_price,
)
from app.prediction.constants import PUNJAB_GEOGRAPHIC_MATRIX
from app.prediction.utils import read_and_validate_image_upload

logger = logging.getLogger("foodguard.prediction.routers")

router = APIRouter(prefix="/api/v1", tags=["Food Quality & Price Prediction"])


@router.get("/geo/districts", response_model=Dict[str, List[str]])
async def get_punjab_districts_and_tehsils():
    """
    Returns the canonical Punjab geographical hierarchy of 36 Districts
    and their corresponding Tehsils/Sub-cities.
    """
    return PUNJAB_GEOGRAPHIC_MATRIX


@router.post("/analyze-food", response_model=CompositeFoodAnalysisResponse)
async def analyze_food_endpoint(
    session: SessionDep,
    image: UploadFile = File(..., description="Photo of fruits, vegetables, grains, meat, or packaged food"),
    health_condition: Optional[str] = Form(
        None,
        description="Optional health condition (e.g., 'Type 2 Diabetes', 'Kidney Stones', 'Uric Acid')",
    ),
    district: Optional[str] = Form(
        None,
        description="Optional Punjab District override (defaults to user profile)",
    ),
    tehsil: Optional[str] = Form(
        None,
        description="Optional Punjab Tehsil override (defaults to user profile)",
    ),
    user: User = Depends(get_current_user),
):
    """
    Credit-metered AI prediction gateway (Stage 3):
    1. Authenticates user session.
    2. Validates image payload structure and size BEFORE deducting any credits.
    3. Atomically checks balance and deducts 1 credit using row-level locking.
    4. Runs gpt-4o-mini structured clinical and nutritional analysis.
    5. Optionally queries local AMIS & PSBA market prices (non-fatal enrichment).
    6. Automatically refunds deducted credit if upstream prediction fails.
    7. Logs prediction history and returns composite response.
    """
    # Resolve target Punjab location safely (handling direct function calls where Form defaults exist)
    district_str = district if isinstance(district, str) else (getattr(user, "selected_district", None) or "Lahore")
    tehsil_str = tehsil if isinstance(tehsil, str) else (getattr(user, "selected_tehsil", None) or "Lahore")
    target_district = (district_str or "Lahore").strip()
    target_tehsil = (tehsil_str or "Lahore").strip()
    health_cond_str = health_condition if isinstance(health_condition, str) else None

    # Step 1: Securely stream, enforce 10MB chunked ceiling, and validate image structure BEFORE deduction
    raw_bytes, base64_image_url = await read_and_validate_image_upload(image)
    image_hash = hashlib.sha256(raw_bytes).hexdigest()

    # Step 2: Atomic Credit Deduction (Row-locked, daily-first)
    wallet = await verify_and_deduct_credit(user.id, session)
    deducted_type = getattr(wallet, "last_deducted_type", "DAILY")
    credit_deducted = True
    refund_issued = False

    try:
        # Step 3: Execute GPT-4o-mini Clinical Analysis
        analysis = await analyze_food_image(
            image_data_url=base64_image_url,
            health_condition=health_cond_str,
        )

        # Step 4: Optional price enrichment (non-fatal: failure here never aborts valid food prediction)
        market_price: Optional[MarketPriceSummary] = None
        if analysis.is_food and analysis.food_name:
            try:
                market_price = await match_commodity_price(
                    food_name=analysis.food_name,
                    district=target_district,
                    tehsil=target_tehsil,
                    session=session,
                )
            except Exception as price_err:
                logger.warning(f"[PREDICTION] Non-fatal price lookup failure: {price_err}")
                market_price = None

        # Step 5: Persist prediction log to database
        history_record = PredictionHistory(
            user_id=user.id,
            image_hash=image_hash,
            food_name=analysis.food_name,
            is_food=analysis.is_food,
            freshness=analysis.freshness.value if analysis.freshness else None,
            calories_per_100g=analysis.estimated_calories_per_100g,
            raw_analysis_json=analysis.model_dump(),
            matched_price_json=market_price.model_dump() if market_price else None,
        )
        session.add(history_record)
        await session.commit()

    except Exception as exc:
        # Step 6: Atomic Credit Refund if prediction failed after committed deduction
        if credit_deducted and not refund_issued:
            refund_issued = True
            try:
                await session.rollback()
            except Exception:
                pass

            try:
                refunded_wallet = await refund_credit(
                    user_id=user.id,
                    db=session,
                    credit_type=deducted_type,
                    reason="PREDICTION_REFUND",
                )
                logger.info(
                    f"[PREDICTION REFUND] Refunded 1 {deducted_type} credit to user {user.id}. "
                    f"New total: {refunded_wallet.credits_remaining}."
                )
            except Exception as refund_err:
                logger.critical(
                    f"[PREDICTION REFUND FAILED] Failed to process credit refund for user {user.id}: {refund_err}",
                    exc_info=True
                )
                raise HTTPException(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    detail="Prediction failed and credit refund could not be processed. Please contact support.",
                )

        if isinstance(exc, HTTPException):
            raise exc
        logger.error(f"[PREDICTION] Unexpected error during prediction: {exc}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to analyze food image. A credit has been refunded to your account.",
        )

    return CompositeFoodAnalysisResponse(
        is_food=analysis.is_food,
        message=analysis.message,
        food_name=analysis.food_name,
        freshness=analysis.freshness,
        freshness_explanation=analysis.freshness_explanation,
        estimated_calories_per_100g=analysis.estimated_calories_per_100g,
        nutrients=analysis.nutrients,
        best_for=analysis.best_for,
        disease_advice=analysis.disease_advice,
        warnings_and_tips=analysis.warnings_and_tips,
        market_price=market_price,
        credits_left=wallet.credits_remaining,
    )


@router.get("/history")
async def get_my_prediction_history(
    session: SessionDep,
    user: User = Depends(get_current_user),
    limit: int = 20,
):
    """
    Returns recent food scan and freshness logs for authenticated user.
    """
    stmt = (
        select(PredictionHistory)
        .where(PredictionHistory.user_id == user.id)
        .order_by(desc(PredictionHistory.created_at))
        .limit(limit)
    )
    records = (await session.scalars(stmt)).all()
    return [
        {
            "id": r.id,
            "food_name": r.food_name,
            "is_food": r.is_food,
            "freshness": r.freshness,
            "calories_per_100g": r.calories_per_100g,
            "created_at": r.created_at,
            "matched_price": r.matched_price_json,
        }
        for r in records
    ]