from __future__ import annotations

import logging
import secrets
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.auth import get_current_user
from app.core.device_auth import (
    device_for_id,
    find_device_by_id,
    hash_device_key,
    normalize_device_id,
)
from app.core.rate_limit import check_rate_limit
from app.db.session import get_db
from app.models.tables import DeviceCommand, IoTDevice, IrrigationEvent, User
from app.schemas.dto import (
    DeviceCommandOut,
    IoTDeviceOut,
    IoTDeviceRegister,
    IoTDeviceRegisterResponse,
    IoTDeviceUpdate,
    PumpControlRequest,
)

router = APIRouter(prefix="/iot", tags=["iot"])
logger = logging.getLogger(__name__)


@router.post("/devices/register", response_model=IoTDeviceRegisterResponse)
def register_device(
    payload: IoTDeviceRegister,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if payload.pump_on_below >= payload.pump_off_above:
        raise HTTPException(
            status_code=422,
            detail="Pump ON threshold must be lower than the OFF threshold.",
        )
    normalized_device_id = normalize_device_id(payload.device_id)
    existing = find_device_by_id(db, normalized_device_id)
    if existing:
        raise HTTPException(
            status_code=409,
            detail="Device ID is already registered to an account.",
        )

    api_key = secrets.token_urlsafe(32)
    device = IoTDevice(
        owner_user_id=current_user.id,
        device_id=normalized_device_id,
        api_key_hash=hash_device_key(api_key),
        name=payload.name,
        auto_irrigation=payload.auto_irrigation,
        pump_on_below=payload.pump_on_below,
        pump_off_above=payload.pump_off_above,
        max_runtime_seconds=payload.max_runtime_seconds,
    )
    db.add(device)
    db.commit()
    db.refresh(device)
    return IoTDeviceRegisterResponse(
        device=IoTDeviceOut.model_validate(device),
        api_key=api_key,
        warning="Store this API key securely. It cannot be retrieved again.",
    )


@router.get("/devices", response_model=list[IoTDeviceOut])
def list_devices(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    rows = (
        db.query(IoTDevice)
        .filter(IoTDevice.owner_user_id == current_user.id)
        .order_by(IoTDevice.registered_at.desc())
        .all()
    )
    return rows


@router.patch("/devices/{device_id}", response_model=IoTDeviceOut)
def update_device(
    device_id: str,
    payload: IoTDeviceUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    device = find_device_by_id(db, device_id)
    if device and device.owner_user_id != current_user.id:
        device = None
    if not device:
        raise HTTPException(
            status_code=404,
            detail="Device is not registered to this account.",
        )

    updates = payload.model_dump(exclude_unset=True)
    pump_on = updates.get("pump_on_below", device.pump_on_below)
    pump_off = updates.get("pump_off_above", device.pump_off_above)
    if pump_on >= pump_off:
        raise HTTPException(
            status_code=422,
            detail="Pump ON threshold must be lower than the OFF threshold.",
        )

    for field, value in updates.items():
        setattr(device, field, value)
    db.add(device)
    db.commit()
    db.refresh(device)
    return device


@router.post("/pump-control", response_model=DeviceCommandOut)
def pump_control(
    payload: PumpControlRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    check_rate_limit(f"pump:{current_user.id}", limit=20, window_seconds=60)
    device = find_device_by_id(db, payload.device_id)
    if device and device.owner_user_id != current_user.id:
        device = None
    if not device:
        raise HTTPException(
            status_code=404,
            detail="Device is not registered to this account.",
        )
    if device.status != "registered":
        raise HTTPException(status_code=409, detail="Device is not active.")

    duration = payload.duration_seconds
    if payload.command == "ON" and duration == 0:
        duration = min(60, device.max_runtime_seconds)
    if payload.command in {"ON", "OFF"}:
        duration = min(duration, device.max_runtime_seconds)
    if payload.command == "STOP":
        duration = 0

    command = DeviceCommand(
        device_id=device.device_id,
        command=payload.command,
        duration_seconds=duration,
        reason=(
            f"Manual pump control: {payload.reason}"
            if payload.reason
            else "Manual pump control"
        ),
        status="pending",
    )
    db.add(command)
    db.commit()
    db.refresh(command)
    logger.info(
        "Created pump command id=%s device_id=%s command=%s duration=%s",
        command.id,
        command.device_id,
        command.command,
        command.duration_seconds,
    )
    return command


@router.get("/commands/status/{command_id}", response_model=DeviceCommandOut)
def command_status(
    command_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    command = db.query(DeviceCommand).filter(DeviceCommand.id == command_id).first()
    if not command:
        raise HTTPException(status_code=404, detail="Command not found.")

    owned = (
        db.query(IoTDevice)
        .filter(
            IoTDevice.owner_user_id == current_user.id,
            IoTDevice.device_id == command.device_id,
        )
        .first()
    )
    if not owned:
        raise HTTPException(status_code=404, detail="Command not found.")
    return command


@router.get("/commands/{device_id}", response_model=DeviceCommandOut | None)
def pending_command(
    device_id: str,
    db: Session = Depends(get_db),
):
    logger.info("Command polling device_id=%s", device_id)
    device = device_for_id(db, device_id)
    command = (
        db.query(DeviceCommand)
        .filter(
            DeviceCommand.device_id == device.device_id,
            DeviceCommand.status == "pending",
        )
        .order_by(DeviceCommand.created_at.asc())
        .first()
    )
    if command:
        command.status = "delivered"
        command.delivered_at = datetime.now(timezone.utc)
        device.last_seen_at = datetime.now(timezone.utc)
        db.add(command)
        db.add(device)
        db.commit()
        db.refresh(command)
        logger.info(
            "Delivered command id=%s device_id=%s",
            command.id,
            command.device_id,
        )
    else:
        logger.info("No pending command for device_id=%s", device.device_id)
    return command


@router.post("/commands/{command_id}/ack")
def acknowledge_command(
    command_id: int,
    device_id: str,
    status: str,
    db: Session = Depends(get_db),
):
    logger.info(
        "Command acknowledgment id=%s device_id=%s status=%s",
        command_id,
        device_id,
        status,
    )
    device = device_for_id(db, device_id)
    command = (
        db.query(DeviceCommand)
        .filter(
            DeviceCommand.id == command_id,
            DeviceCommand.device_id == device.device_id,
        )
        .first()
    )
    if not command:
        raise HTTPException(status_code=404, detail="Command not found.")
    if status not in {"completed", "failed", "stopped"}:
        raise HTTPException(status_code=422, detail="Invalid command status.")
    command.status = status
    command.completed_at = datetime.now(timezone.utc)
    db.add(command)
    db.add(
        IrrigationEvent(
            device_id=device.device_id,
            event_type=command.command,
            reason=command.reason,
            duration_seconds=command.duration_seconds,
            status=status,
            ended_at=datetime.now(timezone.utc),
        )
    )
    db.commit()
    logger.info(
        "Acknowledged command id=%s device_id=%s status=%s",
        command.id,
        command.device_id,
        command.status,
    )
    return {"command_id": command.id, "status": command.status}
