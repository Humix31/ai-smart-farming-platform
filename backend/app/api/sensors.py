import logging
import math
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, Header, HTTPException, Query
from fastapi.security import HTTPAuthorizationCredentials
from sqlalchemy.orm import Session

from app.api.auth import get_current_user, security
from app.core.device_auth import device_for_key
from app.core.rate_limit import check_rate_limit
from app.db.session import get_db
from app.models.tables import DeviceCommand, IoTDevice, SensorCalibration, SensorData, User
from app.schemas.dto import SensorCalibrationIn, SensorCalibrationOut, SensorIn, SensorOut

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/sensors", tags=["sensors"])

MANUAL_OVERRIDE_SECONDS = 300


def _default_calibration(db: Session) -> SensorCalibration:
    calibration = db.query(SensorCalibration).order_by(SensorCalibration.id.asc()).first()
    if calibration:
        return calibration
    calibration = SensorCalibration(dry_value=3500, wet_value=1200, pump_on_below=35, pump_off_above=65)
    db.add(calibration)
    db.commit()
    db.refresh(calibration)
    return calibration


@router.post("", response_model=SensorOut)
def ingest_sensor(
    payload: SensorIn,
    x_device_key: str | None = Header(default=None),
    db: Session = Depends(get_db),
):
    """
    Ingest sensor data from ESP32 field hardware.
    """
    try:
        device = None
        device_id = payload.device_id.strip() if payload.device_id else None
        user_id = None

        if x_device_key:
            if not device_id:
                raise HTTPException(status_code=422, detail="device_id is required.")
            device = device_for_key(db, device_id, x_device_key)
            device_id = device.device_id
            user_id = device.owner_user_id
            check_rate_limit(f"sensor:{device.device_id}", limit=12, window_seconds=60)
        elif device_id:
            linked_device = (
                db.query(IoTDevice)
                .filter(IoTDevice.device_id == device_id)
                .first()
            )
            if linked_device:
                user_id = linked_device.owner_user_id
            else:
                linked_user = (
                    db.query(User).filter(User.device_id == device_id).first()
                )
                user_id = linked_user.id if linked_user else None

        pump_status = payload.pump_status.upper().strip()
        # esp32_status is optional — default to "online" if not supplied by firmware
        raw_status = payload.esp32_status or "online"
        esp32_status = raw_status.lower().strip()

        if not math.isfinite(payload.temperature) or not (0 <= payload.temperature <= 60):
            raise HTTPException(status_code=400, detail="Temperature out of range (0-60 C)")
        if not math.isfinite(payload.humidity) or not (0 <= payload.humidity <= 100):
            raise HTTPException(status_code=400, detail="Humidity must be 0-100%")
        if not math.isfinite(payload.soil_moisture) or not (0 <= payload.soil_moisture <= 100):
            raise HTTPException(status_code=400, detail="Soil moisture must be 0-100%")
        if payload.soil_raw is not None and (
            not math.isfinite(payload.soil_raw) or payload.soil_raw < 0
        ):
            raise HTTPException(status_code=400, detail="soil_raw cannot be negative")
        # soil_ph is optional — only validate if provided and non-zero
        if payload.soil_ph is not None and payload.soil_ph != 0.0:
            if not (0 <= payload.soil_ph <= 14):
                raise HTTPException(status_code=400, detail="Soil pH must be 0-14")
        # rainfall is optional — only validate if provided
        if payload.rainfall is not None and (
            not math.isfinite(payload.rainfall) or payload.rainfall < 0
        ):
            raise HTTPException(status_code=400, detail="Rainfall cannot be negative")
        if pump_status not in {"ON", "OFF"}:
            raise HTTPException(status_code=400, detail="pump_status must be ON or OFF")
        if esp32_status not in {"online", "offline"}:
            esp32_status = "online"  # gracefully accept unknown values

        row = SensorData(
            **payload.model_dump(
                exclude={"pump_status", "esp32_status", "device_id"}
            ),
            device_id=device_id,
            user_id=user_id,
            pump_status=pump_status,
            esp32_status=esp32_status,
        )
        db.add(row)
        if device:
            device.last_seen_at = datetime.now(timezone.utc)
            db.add(device)
        db.commit()
        db.refresh(row)

        if device and device.auto_irrigation:
            manual_override = (
                db.query(DeviceCommand)
                .filter(
                    DeviceCommand.device_id == device.device_id,
                    DeviceCommand.status == "completed",
                    DeviceCommand.reason.like("Manual pump control%"),
                )
                .order_by(DeviceCommand.completed_at.desc())
                .first()
            )
            manual_override_active = False
            if manual_override and manual_override.completed_at:
                completed_at = manual_override.completed_at
                if completed_at.tzinfo is None:
                    completed_at = completed_at.replace(tzinfo=timezone.utc)
                manual_override_active = (
                    datetime.now(timezone.utc) - completed_at
                    < timedelta(seconds=MANUAL_OVERRIDE_SECONDS)
                )

            active_command = (
                db.query(DeviceCommand)
                .filter(
                    DeviceCommand.device_id == device.device_id,
                    DeviceCommand.status.in_(["pending", "delivered"]),
                )
                .first()
            )
            command = None
            if (
                not active_command
                and not manual_override_active
                and pump_status == "OFF"
                and payload.soil_moisture < device.pump_on_below
            ):
                command = DeviceCommand(
                    device_id=device.device_id,
                    command="ON",
                    duration_seconds=min(60, device.max_runtime_seconds),
                    reason="Automatic irrigation: soil moisture below threshold",
                    status="pending",
                )
            elif (
                not active_command
                and not manual_override_active
                and pump_status == "ON"
                and payload.soil_moisture >= device.pump_off_above
            ):
                command = DeviceCommand(
                    device_id=device.device_id,
                    command="OFF",
                    duration_seconds=0,
                    reason="Automatic irrigation: soil moisture reached threshold",
                    status="pending",
                )
            if command:
                db.add(command)
                db.commit()

        logger.info("Sensor data recorded: pump %s, ESP32 %s", pump_status, esp32_status)
        return row

    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        logger.exception("Error ingesting sensor data")
        raise HTTPException(status_code=500, detail=f"Failed to ingest sensor data: {str(e)}")


@router.get("/latest", response_model=SensorOut | None)
def latest_sensor(
    db: Session = Depends(get_db),
    credentials: HTTPAuthorizationCredentials | None = Depends(security),
    device_id: str | None = Query(default=None),
):
    try:
        query = db.query(SensorData)
        if device_id:
            query = query.filter(SensorData.device_id == device_id.strip())
        if credentials:
            current_user = get_current_user(credentials, db)
            query = query.filter(SensorData.user_id == current_user.id)
        return query.order_by(SensorData.timestamp.desc()).first()
    except Exception:
        logger.exception("Error fetching latest sensor data")
        raise HTTPException(status_code=500, detail="Failed to fetch latest sensor data")


@router.get("/history", response_model=list[SensorOut])
def sensor_history(
    db: Session = Depends(get_db),
    credentials: HTTPAuthorizationCredentials | None = Depends(security),
    device_id: str | None = Query(default=None),
):
    try:
        query = db.query(SensorData)
        if device_id:
            query = query.filter(SensorData.device_id == device_id.strip())
        if credentials:
            current_user = get_current_user(credentials, db)
            query = query.filter(SensorData.user_id == current_user.id)
        return query.order_by(SensorData.timestamp.desc()).limit(50).all()
    except Exception:
        logger.exception("Error fetching sensor history")
        raise HTTPException(status_code=500, detail="Failed to fetch sensor history")


@router.get("/calibration", response_model=SensorCalibrationOut)
def get_calibration(db: Session = Depends(get_db)):
    try:
        return _default_calibration(db)
    except Exception:
        logger.exception("Error fetching sensor calibration")
        raise HTTPException(status_code=500, detail="Failed to fetch sensor calibration")


@router.post("/calibration", response_model=SensorCalibrationOut)
def save_calibration(payload: SensorCalibrationIn, db: Session = Depends(get_db)):
    try:
        if payload.dry_value == payload.wet_value:
            raise HTTPException(status_code=400, detail="Dry and wet calibration values must be different")
        if payload.pump_on_below >= payload.pump_off_above:
            raise HTTPException(status_code=400, detail="Pump ON threshold must be lower than Pump OFF threshold")

        calibration = _default_calibration(db)
        calibration.dry_value = payload.dry_value
        calibration.wet_value = payload.wet_value
        calibration.pump_on_below = payload.pump_on_below
        calibration.pump_off_above = payload.pump_off_above
        db.add(calibration)
        db.commit()
        db.refresh(calibration)
        return calibration
    except HTTPException:
        raise
    except Exception:
        db.rollback()
        logger.exception("Error saving sensor calibration")
        raise HTTPException(status_code=500, detail="Failed to save sensor calibration")
