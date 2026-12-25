from datetime import datetime
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, or_
from sqlalchemy.orm import Session

from app.api.auth import get_current_user
from app.db.session import get_db
from app.models.tables import (
    AgriculturalDataset,
    AgriculturalStatistic,
    CensusVillage,
    CropRecommendation,
    CropStatistic,
    Location,
    RegionalSoilData,
    User,
)
from app.schemas.dto import (
    AgriculturalStatisticOut,
    CensusVillageOut,
    CropRecommendationRequest,
    CropRecommendationResponse,
    CropStatisticOut,
    RegionalSoilOut,
)

router = APIRouter(prefix="/agriculture", tags=["agriculture"])


def _source(dataset: AgriculturalDataset) -> dict[str, object]:
    return {
        "dataset_name": dataset.dataset_name,
        "source_organization": dataset.source_organization,
        "source_url": dataset.source_url,
        "reference_year": dataset.reference_year,
        "dataset_version": dataset.dataset_version,
        "status": dataset.status,
        "validation_status": dataset.validation_status,
    }


@router.get("/datasets")
def datasets(
    dataset_type: str | None = Query(default=None, max_length=50),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=100),
    db: Session = Depends(get_db),
):
    query = db.query(AgriculturalDataset).filter(AgriculturalDataset.active.is_(True))
    if dataset_type:
        query = query.filter(
            AgriculturalDataset.dataset_type == dataset_type.strip().lower()
        )
    total = query.count()
    items = (
        query.order_by(AgriculturalDataset.dataset_name.asc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )
    return {
        "items": [_source(item) for item in items],
        "total": total,
        "page": page,
        "page_size": page_size,
    }


@router.get("/districts")
def districts(db: Session = Depends(get_db)):
    district_sets = [
        row[0]
        for row in db.query(Location.district)
        .filter(Location.district.is_not(None))
        .distinct()
        .all()
    ]
    district_sets.extend(
        row[0]
        for row in db.query(CensusVillage.district)
        .filter(CensusVillage.district.is_not(None))
        .distinct()
        .all()
    )
    district_sets.extend(
        row[0]
        for row in db.query(CropStatistic.district)
        .filter(CropStatistic.district.is_not(None))
        .distinct()
        .all()
    )
    return {"districts": sorted(set(district_sets), key=str.casefold)}


@router.get("/taluks")
def taluks(
    district: str = Query(..., min_length=1, max_length=120),
    db: Session = Depends(get_db),
):
    values = (
        db.query(Location.taluk)
        .filter(
            func.lower(Location.district) == district.strip().lower(),
            Location.taluk.is_not(None),
        )
        .distinct()
        .all()
    )
    return {"taluks": sorted({row[0] for row in values if row[0]}, key=str.casefold)}


@router.get("/villages")
def villages(
    district: str = Query(..., min_length=1, max_length=120),
    taluk: str | None = Query(default=None, max_length=120),
    db: Session = Depends(get_db),
):
    query = db.query(Location).filter(
        func.lower(Location.district) == district.strip().lower()
    )
    if taluk:
        query = query.filter(func.lower(Location.taluk) == taluk.strip().lower())
    rows = query.order_by(Location.village.asc()).limit(500).all()
    return {
        "villages": [
            {
                "village": row.village,
                "taluk": row.taluk,
                "village_code": row.village_code,
                "postal_code": row.postal_code,
                "source": row.source,
                "reference_year": row.reference_year,
            }
            for row in rows
        ]
    }


@router.get("/villages/{village_code}")
def village_by_code(village_code: str, db: Session = Depends(get_db)):
    location = (
        db.query(Location)
        .filter(Location.village_code == village_code.strip())
        .first()
    )
    if not location:
        raise HTTPException(status_code=404, detail="Village code not found.")
    census = (
        db.query(CensusVillage)
        .filter(CensusVillage.census_village_code == village_code.strip())
        .order_by(CensusVillage.reference_year.desc())
        .first()
    )
    return {
        "location": {
            "state": location.state,
            "district": location.district,
            "taluk": location.taluk,
            "village": location.village,
            "postal_code": location.postal_code,
            "district_code": location.district_code,
            "taluk_code": location.taluk_code,
            "village_code": location.village_code,
            "source": location.source,
            "reference_year": location.reference_year,
        },
        "census": (
            {
                "households": census.households,
                "total_population": census.total_population,
                "male_population": census.male_population,
                "female_population": census.female_population,
                "literacy": census.literacy,
                "total_workers": census.total_workers,
                "main_workers": census.main_workers,
                "marginal_workers": census.marginal_workers,
                "main_cultivators": census.main_cultivators,
                "agricultural_labourers": census.agricultural_labourers,
                "rural_urban": census.rural_urban,
                "reference_year": census.reference_year,
                "historical_label": "Census 2011 historical data",
            }
            if census
            else None
        ),
    }


@router.get("/districts/{district}")
def district_summary(district: str, db: Session = Depends(get_db)):
    district_name = district.strip()
    if not district_name:
        raise HTTPException(status_code=422, detail="District is required.")

    census_rows = (
        db.query(CensusVillage)
        .filter(func.lower(CensusVillage.district) == district_name.lower())
        .all()
    )
    crop_rows = (
        db.query(CropStatistic)
        .filter(func.lower(CropStatistic.district) == district_name.lower())
        .all()
    )
    soil_rows = (
        db.query(RegionalSoilData)
        .filter(func.lower(RegionalSoilData.district) == district_name.lower())
        .all()
    )
    return {
        "district": district_name,
        "census": {
            "record_count": len(census_rows),
            "reference_years": sorted({row.reference_year for row in census_rows}),
            "total_population": sum(row.total_population or 0 for row in census_rows),
            "households": sum(row.households or 0 for row in census_rows),
            "label": "Historical Census of India data",
        },
        "crop_statistics": [
            {
                "crop": row.crop,
                "season": row.season,
                "area": row.area,
                "production": row.production,
                "yield": row.yield_value,
                "reference_year": row.reference_year,
            }
            for row in crop_rows[:100]
        ],
        "soil_regions": [
            {
                "taluk": row.taluk,
                "village": row.village,
                "soil_type": row.soil_type,
                "soil_ph": row.soil_ph,
                "measurement_type": row.measurement_type,
                "geographic_resolution": row.geographic_resolution,
                "reference_year": row.reference_year,
            }
            for row in soil_rows[:100]
        ],
    }


@router.get("/regional-statistics")
def regional_statistics(
    district: str = Query(..., min_length=1, max_length=120),
    taluk: str | None = Query(default=None, max_length=120),
    village: str | None = Query(default=None, max_length=160),
    variable: str | None = Query(default=None, max_length=120),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=100, ge=1, le=500),
    db: Session = Depends(get_db),
):
    query = db.query(AgriculturalStatistic).join(
        AgriculturalDataset,
        AgriculturalStatistic.dataset_id == AgriculturalDataset.id,
    ).filter(
        AgriculturalDataset.active.is_(True),
        func.lower(AgriculturalStatistic.district) == district.strip().lower(),
    )
    if taluk:
        query = query.filter(func.lower(AgriculturalStatistic.taluk) == taluk.strip().lower())
    if village:
        query = query.filter(func.lower(AgriculturalStatistic.village) == village.strip().lower())
    if variable:
        query = query.filter(
            func.lower(AgriculturalStatistic.normalized_variable_name)
            == variable.strip().lower().replace(" ", "_")
        )
    total = query.count()
    rows = (
        query.order_by(
            AgriculturalStatistic.reference_year.desc(),
            AgriculturalStatistic.normalized_variable_name.asc(),
        )
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )
    return {
        "items": [
            AgriculturalStatisticOut(
                district=row.district,
                taluk=row.taluk,
                village=row.village,
                crop=row.crop,
                season=row.season,
                variable_name=row.variable_name,
                normalized_variable_name=row.normalized_variable_name,
                value=row.value,
                unit=row.unit,
                value_type=row.value_type,
                reference_year=row.reference_year,
                source=row.dataset.source_organization,
                source_url=row.dataset.source_url,
                dataset_version=row.dataset.dataset_version,
            ).model_dump()
            for row in rows
        ],
        "total": total,
        "page": page,
        "page_size": page_size,
    }


@router.get("/crops")
def crops(
    district: str | None = Query(default=None, max_length=120),
    crop: str | None = Query(default=None, max_length=120),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=100, ge=1, le=500),
    db: Session = Depends(get_db),
):
    query = db.query(CropStatistic).join(
        AgriculturalDataset,
        CropStatistic.dataset_id == AgriculturalDataset.id,
    ).filter(AgriculturalDataset.active.is_(True))
    if district:
        query = query.filter(func.lower(CropStatistic.district) == district.strip().lower())
    if crop:
        query = query.filter(func.lower(CropStatistic.crop) == crop.strip().lower())
    total = query.count()
    rows = (
        query.order_by(CropStatistic.reference_year.desc(), CropStatistic.crop.asc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )
    return {
        "items": [
            CropStatisticOut(
                district=row.district,
                taluk=row.taluk,
                village=row.village,
                crop=row.crop,
                season=row.season,
                area=row.area,
                production=row.production,
                yield_value=row.yield_value,
                unit=row.unit,
                irrigation_available=row.irrigation_available,
                reference_year=row.reference_year,
                source=row.dataset.source_organization,
                source_url=row.dataset.source_url,
                dataset_version=row.dataset.dataset_version,
            ).model_dump()
            for row in rows
        ],
        "total": total,
        "page": page,
        "page_size": page_size,
    }


@router.get("/crops/{crop}")
def crop_detail(crop: str, db: Session = Depends(get_db)):
    rows = (
        db.query(CropStatistic)
        .join(AgriculturalDataset, CropStatistic.dataset_id == AgriculturalDataset.id)
        .filter(
            AgriculturalDataset.active.is_(True),
            func.lower(CropStatistic.crop) == crop.strip().lower(),
        )
        .order_by(CropStatistic.reference_year.desc())
        .limit(200)
        .all()
    )
    if not rows:
        raise HTTPException(status_code=404, detail="No official crop statistics found.")
    return {
        "crop": crop,
        "records": [
            CropStatisticOut(
                district=row.district,
                taluk=row.taluk,
                village=row.village,
                crop=row.crop,
                season=row.season,
                area=row.area,
                production=row.production,
                yield_value=row.yield_value,
                unit=row.unit,
                irrigation_available=row.irrigation_available,
                reference_year=row.reference_year,
                source=row.dataset.source_organization,
                source_url=row.dataset.source_url,
                dataset_version=row.dataset.dataset_version,
            ).model_dump()
            for row in rows
        ],
    }


@router.get("/soil-regions")
def soil_regions(
    district: str = Query(..., min_length=1, max_length=120),
    taluk: str | None = Query(default=None, max_length=120),
    village: str | None = Query(default=None, max_length=160),
    db: Session = Depends(get_db),
):
    query = db.query(RegionalSoilData).join(
        AgriculturalDataset,
        RegionalSoilData.dataset_id == AgriculturalDataset.id,
    ).filter(
        AgriculturalDataset.active.is_(True),
        func.lower(RegionalSoilData.district) == district.strip().lower(),
    )
    if taluk:
        query = query.filter(func.lower(RegionalSoilData.taluk) == taluk.strip().lower())
    if village:
        query = query.filter(func.lower(RegionalSoilData.village) == village.strip().lower())
    rows = query.limit(500).all()
    return {
        "items": [
            RegionalSoilOut(
                district=row.district,
                taluk=row.taluk,
                village=row.village,
                soil_type=row.soil_type,
                soil_ph=row.soil_ph,
                electrical_conductivity=row.electrical_conductivity,
                organic_carbon=row.organic_carbon,
                nitrogen=row.nitrogen,
                phosphorus=row.phosphorus,
                potassium=row.potassium,
                soil_texture=row.soil_texture,
                drainage=row.drainage,
                irrigation_available=row.irrigation_available,
                measurement_type=row.measurement_type,
                reference_year=row.reference_year,
                geographic_resolution=row.geographic_resolution,
                source=row.dataset.source_organization,
                source_url=row.dataset.source_url,
                dataset_version=row.dataset.dataset_version,
            ).model_dump()
            for row in rows
        ],
        "disclaimer": (
            "Regional soil values are not a substitute for a field soil test."
        ),
    }


@router.post("/recommendations", response_model=CropRecommendationResponse)
def crop_recommendations(
    payload: CropRecommendationRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    district = payload.district.strip()
    crop_query = db.query(CropStatistic).join(
        AgriculturalDataset,
        CropStatistic.dataset_id == AgriculturalDataset.id,
    ).filter(
        AgriculturalDataset.active.is_(True),
        func.lower(CropStatistic.district) == district.lower(),
    )
    if payload.taluk:
        crop_query = crop_query.filter(
            func.lower(CropStatistic.taluk) == payload.taluk.strip().lower()
        )
    if payload.village:
        crop_query = crop_query.filter(
            func.lower(CropStatistic.village) == payload.village.strip().lower()
        )
    if payload.crop:
        crop_query = crop_query.filter(
            func.lower(CropStatistic.crop) == payload.crop.strip().lower()
        )
    crop_rows = crop_query.order_by(CropStatistic.reference_year.desc()).limit(100).all()

    soil_query = db.query(RegionalSoilData).join(
        AgriculturalDataset,
        RegionalSoilData.dataset_id == AgriculturalDataset.id,
    ).filter(
        AgriculturalDataset.active.is_(True),
        func.lower(RegionalSoilData.district) == district.lower(),
    )
    if payload.taluk:
        soil_query = soil_query.filter(
            func.lower(RegionalSoilData.taluk) == payload.taluk.strip().lower()
        )
    if payload.village:
        soil_query = soil_query.filter(
            func.lower(RegionalSoilData.village) == payload.village.strip().lower()
        )
    soil_rows = soil_query.limit(100).all()

    recommendations: list[dict[str, object]] = []
    sources: list[dict[str, object]] = []
    for row in crop_rows:
        recommendations.append(
            {
                "crop": row.crop,
                "season": row.season,
                "area": row.area,
                "production": row.production,
                "yield": row.yield_value,
                "reference_year": row.reference_year,
                "basis": "Historical regional crop statistic",
                "confidence": "regional_historical",
            }
        )
        sources.append(_source(row.dataset))
    for row in soil_rows:
        sources.append(_source(row.dataset))

    if not crop_rows:
        status = "insufficient_data"
        data_status = "no_historical_crop_data"
        recommendations = []
    else:
        status = "data_available"
        data_status = "observed_regional_data"

    response = CropRecommendationResponse(
        status=status,
        engine_type="rule_based",
        data_status=data_status,
        district=district,
        taluk=payload.taluk,
        village=payload.village,
        recommendations=recommendations,
        sources=[dict(item) for item in {tuple(item.items()) for item in sources}],
        disclaimer=(
            "These are preliminary rule-based suggestions based only on imported "
            "regional records. Field verification and a soil test are required."
        ),
    )
    db.add(
        CropRecommendation(
            user_id=current_user.id,
            district=district,
            taluk=payload.taluk,
            village=payload.village,
            crop=payload.crop,
            season=payload.season,
            soil_ph=payload.soil_ph,
            nitrogen=payload.nitrogen,
            phosphorus=payload.phosphorus,
            potassium=payload.potassium,
            soil_moisture=payload.soil_moisture,
            temperature=payload.temperature,
            humidity=payload.humidity,
            rainfall=payload.rainfall,
            irrigation_available=payload.irrigation_available,
            engine_type="rule_based",
            data_status=data_status,
            recommendation_json=response.model_dump_json(),
        )
    )
    db.commit()
    return response
