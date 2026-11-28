"""

Pydantic v2 schemas for AMIS and PSBA Scraper & API Engine.

Strict request/response validation, serialization, and clean response nesting.

"""



from datetime import datetime, date

from typing import Optional, List, Dict, Any

from pydantic import BaseModel, ConfigDict, Field





# ==============================================================================

# AMIS Schemas (amis.pk)

# ==============================================================================



class AmisTehsilBase(BaseModel):

    id: int

    name: str

    commodity_id_param: int

    is_district_headquarter: bool

    source_url: Optional[str] = None



    model_config = ConfigDict(from_attributes=True)





class AmisTehsilOut(AmisTehsilBase):

    district_id: int

    created_at: datetime





class AmisDistrictOut(BaseModel):

    id: int

    name: str

    created_at: datetime

    tehsil_count: int = 0

    tehsils: List[AmisTehsilOut] = Field(default_factory=list)



    model_config = ConfigDict(from_attributes=True)





class AmisCommodityOut(BaseModel):

    id: int

    name: str

    category: Optional[str] = None

    unit: str

    created_at: datetime



    model_config = ConfigDict(from_attributes=True)





class AmisCommoditiesGroupedResponse(BaseModel):

    total_count: int

    categories: Dict[str, List[AmisCommodityOut]]





class AmisPriceRecordOut(BaseModel):

    id: int

    district_id: int

    tehsil_id: Optional[int] = None

    commodity_id: int

    min_price: Optional[float] = None

    max_price: Optional[float] = None

    modal_price: Optional[float] = None

    price_date: date

    is_inherited: bool = False

    inheritance_source: Optional[str] = None

    created_at: datetime



    # Nested related info (populated eagerly without N+1)

    commodity: Optional[AmisCommodityOut] = None

    tehsil_name: Optional[str] = None

    district_name: Optional[str] = None
    category: Optional[str] = None



    model_config = ConfigDict(from_attributes=True)





class AmisDistrictPricesResponse(BaseModel):

    district_id: int

    district_name: str

    price_date: Optional[date] = None

    is_stale: bool = False

    freshness_status: str = "LIVE"

    total_records: int

    direct_records: int

    inherited_records: int

    prices: List[AmisPriceRecordOut]

    tehsils: List[AmisTehsilOut] = Field(default_factory=list)





class AmisTehsilPricesResponse(BaseModel):

    tehsil_id: int

    tehsil_name: str

    district_id: int

    district_name: str

    is_district_headquarter: bool

    price_date: Optional[date] = None

    is_stale: bool = False

    freshness_status: str = "LIVE"

    total_records: int

    direct_records: int

    inherited_records: int

    prices: List[AmisPriceRecordOut]





class AmisTriggerRequest(BaseModel):

    district_id: Optional[int] = Field(None, description="Optional single district ID to scrape. If omitted, scrapes all 36.")

    date_str: Optional[str] = Field(None, description="Target date in YYYY-MM-DD. Defaults to today.")





class AmisTriggerResponse(BaseModel):

    status: str

    message: str

    districts_queued: int

    target_date: str

    triggered_at: datetime = Field(default_factory=datetime.utcnow)





# ==============================================================================

# PSBA Schemas (Sahulat Bazaar)

# ==============================================================================



class PsbaCityOut(BaseModel):

    id: int

    name: str

    psba_district_id: Optional[str] = None

    created_at: datetime



    model_config = ConfigDict(from_attributes=True)





class PsbaCommodityOut(BaseModel):

    id: int

    name: str

    category: Optional[str] = None

    unit: str

    image_url: Optional[str] = None

    created_at: datetime



    model_config = ConfigDict(from_attributes=True)





class PsbaPriceRecordOut(BaseModel):

    id: int

    city_id: int

    commodity_id: int

    price: Optional[float] = None  # Sahulat Bazaar subsidized price

    market_price: Optional[float] = None  # Open market price

    price_date: date

    created_at: datetime

    commodity: Optional[PsbaCommodityOut] = None
    category: Optional[str] = None



    model_config = ConfigDict(from_attributes=True)





class PsbaCityPricesResponse(BaseModel):

    city_id: int

    city_name: str

    price_date: Optional[date] = None

    is_stale: bool = False

    freshness_status: str = "LIVE"

    total_items: int

    categories: Dict[str, List[PsbaPriceRecordOut]]





class PsbaTriggerRequest(BaseModel):

    city_id: Optional[int] = Field(None, description="Optional specific city ID to scrape.")

    date_str: Optional[str] = Field(None, description="Target date in YYYY-MM-DD. Defaults to today.")





class PsbaTriggerResponse(BaseModel):

    status: str

    message: str

    cities_queued: int

    target_date: str

    triggered_at: datetime = Field(default_factory=datetime.utcnow)





# ==============================================================================

# Overall Scrape Status & Health

# ==============================================================================



class ScraperHealthOut(BaseModel):

    status: str

    amis_districts_seeded: int

    amis_tehsils_seeded: int

    amis_commodities_seeded: int

    psba_cities_seeded: int

    psba_commodities_seeded: int

    latest_amis_price_date: Optional[date] = None

    latest_psba_price_date: Optional[date] = None

