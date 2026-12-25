from fastapi import APIRouter, Depends, Query
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.tables import MarketPrice

router = APIRouter(prefix="/market", tags=["market"])


@router.get("/prices")
def market_prices(
    district: str | None = Query(default=None, max_length=120),
    crop: str | None = Query(default=None, max_length=120),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=100, ge=1, le=500),
    db: Session = Depends(get_db),
):
    query = db.query(MarketPrice)
    if district:
        query = query.filter(func.lower(MarketPrice.district) == district.strip().lower())
    if crop:
        query = query.filter(func.lower(MarketPrice.crop) == crop.strip().lower())
    total = query.count()
    rows = (
        query.order_by(MarketPrice.price_date.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )
    return {
        "items": [
            {
                "id": row.id,
                "market_name": row.market_name,
                "district": row.district,
                "crop": row.crop,
                "price": row.price,
                "unit": row.unit,
                "price_date": row.price_date,
                "source_organization": row.source_organization,
                "source_url": row.source_url,
                "reference_year": row.reference_year,
            }
            for row in rows
        ],
        "total": total,
        "page": page,
        "page_size": page_size,
        "disclaimer": "Only imported source-backed market prices are shown.",
    }
