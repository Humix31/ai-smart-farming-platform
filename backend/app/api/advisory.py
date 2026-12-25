from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.api.auth import get_current_user
from app.db.session import get_db
from app.models.tables import (
    AgriculturalDataset,
    CropRecommendation,
    CropStatistic,
    DiseasePrediction,
    RegionalSoilData,
    SensorData,
    User,
)
from app.schemas.dto import AdvisoryRequest, AdvisoryResponse
from app.services.weather_service import fetch_weather

router = APIRouter(prefix="/advisory", tags=["advisory"])


@router.post("/recommendations", response_model=AdvisoryResponse)
async def advisory_recommendations(
    payload: AdvisoryRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    sensor = (
        db.query(SensorData)
        .filter(
            SensorData.user_id == current_user.id
            if current_user.id
            else SensorData.device_id == current_user.device_id
        )
        .order_by(SensorData.timestamp.desc())
        .first()
    )
    soil_moisture = payload.soil_moisture
    temperature = payload.temperature
    humidity = payload.humidity
    rainfall = payload.rainfall
    if sensor:
        soil_moisture = soil_moisture if soil_moisture is not None else sensor.soil_moisture
        temperature = temperature if temperature is not None else sensor.temperature
        humidity = humidity if humidity is not None else sensor.humidity
        rainfall = rainfall if rainfall is not None else sensor.rainfall

    weather = await fetch_weather(payload.district, payload.taluk, payload.village)
    if weather.get("source") == "openweathermap":
        temperature = temperature if temperature is not None else weather.get("temperature")
        humidity = humidity if humidity is not None else weather.get("humidity")
        rainfall = rainfall if rainfall is not None else weather.get("rainfall")

    recommendations: list[dict[str, object]] = []
    alerts: list[dict[str, object]] = []
    sources: list[dict[str, object]] = []

    if soil_moisture is not None and soil_moisture < 35:
        recommendations.append(
            {
                "type": "irrigation",
                "priority": "high",
                "message": "Soil moisture is below 35%. Verify the sensor and irrigate only if field conditions confirm dryness.",
            }
        )
    if rainfall is not None and rainfall > 20:
        alerts.append(
            {
                "type": "heavy_rain",
                "severity": "high",
                "message": "Heavy rainfall is reported. Check drainage before irrigation.",
            }
        )
    if humidity is not None and humidity > 80:
        alerts.append(
            {
                "type": "fungal_risk",
                "severity": "medium",
                "message": "High humidity may increase fungal disease risk. Inspect leaves and improve airflow.",
            }
        )
    if temperature is not None and temperature > 38:
        alerts.append(
            {
                "type": "heat_stress",
                "severity": "medium",
                "message": "High temperature may increase heat stress. Verify field conditions and irrigation availability.",
            }
        )
    if payload.soil_ph is not None and not 5.5 <= payload.soil_ph <= 7.5:
        recommendations.append(
            {
                "type": "soil_test",
                "priority": "medium",
                "message": "The entered soil pH is outside the common range for many crops. Confirm with a laboratory soil test.",
            }
        )

    crop_rows = (
        db.query(CropStatistic)
        .join(AgriculturalDataset, CropStatistic.dataset_id == AgriculturalDataset.id)
        .filter(
            AgriculturalDataset.active.is_(True),
            func.lower(CropStatistic.district) == payload.district.strip().lower(),
            func.lower(CropStatistic.crop) == payload.crop.strip().lower(),
        )
        .order_by(CropStatistic.reference_year.desc())
        .limit(20)
        .all()
    )
    for row in crop_rows:
        recommendations.append(
            {
                "type": "regional_history",
                "priority": "informational",
                "message": f"Historical regional record found for {row.crop} in {row.reference_year or 'an unspecified year'}.",
                "area": row.area,
                "production": row.production,
                "yield": row.yield_value,
            }
        )
        sources.append(
            {
                "source_organization": row.dataset.source_organization,
                "source_url": row.dataset.source_url,
                "reference_year": row.reference_year,
                "dataset_version": row.dataset.dataset_version,
            }
        )

    soil_rows = (
        db.query(RegionalSoilData)
        .join(AgriculturalDataset, RegionalSoilData.dataset_id == AgriculturalDataset.id)
        .filter(
            AgriculturalDataset.active.is_(True),
            func.lower(RegionalSoilData.district) == payload.district.strip().lower(),
        )
        .limit(20)
        .all()
    )
    for row in soil_rows:
        sources.append(
            {
                "source_organization": row.dataset.source_organization,
                "source_url": row.dataset.source_url,
                "reference_year": row.reference_year,
                "dataset_version": row.dataset.dataset_version,
            }
        )

    recent_disease = (
        db.query(DiseasePrediction)
        .filter(DiseasePrediction.user_id == current_user.id)
        .order_by(DiseasePrediction.created_at.desc())
        .first()
    )
    if recent_disease:
        alerts.append(
            {
                "type": "disease_history",
                "severity": "medium",
                "message": f"Previous detection: {recent_disease.disease_name}. Inspect the crop before applying treatment.",
            }
        )

    data_status = "rules_only"
    if sensor:
        data_status = "sensor_and_rules"
    if weather.get("source") == "openweathermap":
        data_status += "_live_weather"
    elif weather.get("source") == "demo":
        data_status += "_demo_weather"
    if crop_rows:
        data_status += "_historical_crop_data"

    response = AdvisoryResponse(
        engine_type="transparent_rules",
        data_status=data_status,
        district=payload.district,
        crop=payload.crop,
        recommendations=recommendations,
        alerts=alerts,
        sources=sources,
        disclaimer=(
            "This is a transparent rule-based advisory, not a scientific guarantee. "
            "Verify field conditions and consult a qualified agricultural officer."
        ),
    )
    db.add(
        CropRecommendation(
            user_id=current_user.id,
            district=payload.district,
            taluk=payload.taluk,
            village=payload.village,
            crop=payload.crop,
            season=payload.season,
            soil_ph=payload.soil_ph,
            nitrogen=payload.nitrogen,
            phosphorus=payload.phosphorus,
            potassium=payload.potassium,
            soil_moisture=soil_moisture,
            temperature=temperature,
            humidity=humidity,
            rainfall=rainfall,
            irrigation_available=payload.irrigation_available,
            engine_type="transparent_rules",
            data_status=data_status,
            recommendation_json=response.model_dump_json(),
        )
    )
    db.commit()
    return response
