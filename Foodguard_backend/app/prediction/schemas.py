from enum import Enum
from typing import Optional, List, Any
from pydantic import BaseModel, Field


class FreshnessLevel(str, Enum):
    FRESH = "fresh"
    SEMI_FRESH = "semi_fresh"
    ROTTEN = "rotten"


class Nutrients(BaseModel):
    protein_g: float = Field(..., description="Protein in grams per 100g")
    carbohydrates_g: float = Field(..., description="Carbohydrates in grams per 100g")
    fat_g: float = Field(..., description="Fats in grams per 100g")
    fiber_g: Optional[float] = Field(default=0.0, description="Dietary fiber in grams")
    vitamins_and_minerals: List[str] = Field(
        default_factory=list,
        description="Key micronutrients (e.g., Vitamin C, Potassium, Iron)",
    )


class HealthConditionAdvice(BaseModel):
    condition_mentioned: Optional[str] = Field(
        default=None,
        description="The illness or condition specified by the user",
    )
    safe_to_consume: bool = Field(..., description="Whether it is safe for this condition")
    recommended_portion: str = Field(
        ...,
        description="Recommended intake limit or serving size (e.g., '100g to 150g per day')",
    )
    reasoning: str = Field(
        ...,
        description="Clinical or nutritional explanation for the advice",
    )


class FoodAnalysisResponse(BaseModel):
    """
    Vision AI Structured Output model strictly parsed by OpenAI gpt-4o-mini.
    """
    is_food: bool = Field(
        ...,
        description="True if the image contains food, drinks, or ingredients. False if it is a non-food object (gadgets, car, book, clothes, etc.).",
    )
    message: Optional[str] = Field(
        default=None,
        description="Warning/error message when is_food is false (e.g., 'This is not a food item. Please upload a valid food image.')",
    )
    food_name: Optional[str] = Field(
        default=None,
        description="Identified canonical food item name (e.g., 'Chicken Thighs', 'Tomato', 'Apple', 'Basmati Rice')",
    )
    freshness: Optional[FreshnessLevel] = Field(
        default=None,
        description="Freshness evaluation: fresh, semi_fresh, or rotten (null if not food)",
    )
    freshness_explanation: Optional[str] = Field(
        default=None,
        description="Visual indicators observed (null if not food)",
    )
    estimated_calories_per_100g: Optional[int] = Field(
        default=None,
        description="Approximate calorie count per 100g (null if not food)",
    )
    nutrients: Optional[Nutrients] = Field(
        default=None,
        description="Nutritional breakdown (null if not food)",
    )
    best_for: List[str] = Field(
        default_factory=list,
        description="Target body parts or health benefits (empty if not food)",
    )
    disease_advice: Optional[HealthConditionAdvice] = Field(
        default=None,
        description="Advice if a user specified a health condition (null if not food)",
    )
    warnings_and_tips: List[str] = Field(
        default_factory=list,
        description="Actionable dietary advice or consumption limits (empty if not food)",
    )


class LocationSummary(BaseModel):
    district: str
    tehsil: str


class PsbaPriceSummary(BaseModel):
    price: Optional[float] = None
    market_price: Optional[float] = None
    unit: str = "Kg"
    recorded_date: Optional[str] = None
    coverage_level: Optional[str] = None


class AmisPriceSummary(BaseModel):
    min_price: Optional[float] = None
    max_price: Optional[float] = None
    modal_price: Optional[float] = None
    unit: str = "Kg"
    recorded_date: Optional[str] = None
    # Stage 3 Price Normalization & Source Transparency:
    normalized_price_per_kg: Optional[float] = None
    normalized_min_price_per_kg: Optional[float] = None
    normalized_max_price_per_kg: Optional[float] = None
    original_price: Optional[float] = None
    original_unit: Optional[str] = None
    is_normalized: bool = False
    coverage_level: Optional[str] = None


class MarketPriceSummary(BaseModel):
    location: LocationSummary
    psba_price: Optional[PsbaPriceSummary] = None
    amis_price: Optional[AmisPriceSummary] = None
    price_verdict: str = "Fair Market Rate"


class CompositeFoodAnalysisResponse(BaseModel):
    """
    Composite SaaS Response Schema combining OpenAI clinical food analysis
    with real-time scraped Punjab market prices and wallet meter.
    """
    is_food: bool
    message: Optional[str] = None
    food_name: Optional[str] = None
    freshness: Optional[FreshnessLevel] = None
    freshness_explanation: Optional[str] = None
    estimated_calories_per_100g: Optional[int] = None
    nutrients: Optional[Nutrients] = None
    best_for: List[str] = Field(default_factory=list)
    disease_advice: Optional[HealthConditionAdvice] = None
    warnings_and_tips: List[str] = Field(default_factory=list)
    market_price: Optional[MarketPriceSummary] = None
    credits_left: int = 5