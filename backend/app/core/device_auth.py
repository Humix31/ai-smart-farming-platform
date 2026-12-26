import hashlib
import logging

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.models.tables import IoTDevice

logger = logging.getLogger(__name__)


def hash_device_key(api_key: str) -> str:
    return hashlib.sha256(api_key.encode("utf-8")).hexdigest()


def normalize_device_id(device_id: str) -> str:
    return device_id.strip().upper().replace("-", "_")


def find_device_by_id(db: Session, device_id: str) -> IoTDevice | None:
    normalized = normalize_device_id(device_id)
    exact = db.query(IoTDevice).filter(IoTDevice.device_id == device_id.strip()).first()
    if exact:
        return exact

    for candidate in db.query(IoTDevice).all():
        if normalize_device_id(candidate.device_id) == normalized:
            logger.info(
                "Resolved device ID %s to registered device %s",
                device_id,
                candidate.device_id,
            )
            return candidate
    return None


def device_for_id(db: Session, device_id: str) -> IoTDevice:
    device = find_device_by_id(db, device_id)
    if not device:
        logger.warning("Device lookup failed for device_id=%s", device_id)
        raise HTTPException(
            status_code=404,
            detail="Device ID is not registered.",
        )
    if device.status != "registered":
        raise HTTPException(status_code=409, detail="Device is not active.")
    return device


def device_for_key(
    db: Session,
    device_id: str,
    x_device_key: str | None,
) -> IoTDevice:
    if not x_device_key:
        raise HTTPException(status_code=401, detail="Device API key is required.")

    device = find_device_by_id(db, device_id)
    if not device or device.api_key_hash != hash_device_key(x_device_key):
        raise HTTPException(status_code=401, detail="Invalid device API key.")
    if device.status != "registered":
        raise HTTPException(status_code=409, detail="Device is not active.")
    return device
