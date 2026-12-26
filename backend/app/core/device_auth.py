import hashlib

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.models.tables import IoTDevice


def hash_device_key(api_key: str) -> str:
    return hashlib.sha256(api_key.encode("utf-8")).hexdigest()


def device_for_id(db: Session, device_id: str) -> IoTDevice:
    device = db.query(IoTDevice).filter(IoTDevice.device_id == device_id).first()
    if not device:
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

    device = db.query(IoTDevice).filter(IoTDevice.device_id == device_id).first()
    if not device or device.api_key_hash != hash_device_key(x_device_key):
        raise HTTPException(status_code=401, detail="Invalid device API key.")
    if device.status != "registered":
        raise HTTPException(status_code=409, detail="Device is not active.")
    return device
