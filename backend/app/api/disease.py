from __future__ import annotations

import hashlib
import io
import logging

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from PIL import Image, UnidentifiedImageError
from sqlalchemy.orm import Session

from app.api.auth import get_current_user
from app.db.session import get_db
from app.models.tables import DiseasePrediction, User
from app.schemas.dto import DiseaseModelStatus, DiseasePredictionOut
from app.services.disease_service import model_status, predict_image

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/disease", tags=["disease"])

MAX_IMAGE_BYTES = 10 * 1024 * 1024
ALLOWED_TYPES = {"image/jpeg", "image/png", "image/webp"}


def _validate_image(content: bytes) -> Image.Image:
    if len(content) > MAX_IMAGE_BYTES:
        raise HTTPException(status_code=413, detail="Image exceeds the 10 MB limit.")
    try:
        image = Image.open(io.BytesIO(content))
        image.verify()
        image = Image.open(io.BytesIO(content))
        width, height = image.size
        if width < 64 or height < 64:
            raise HTTPException(status_code=422, detail="Image is too small.")
        if width > 8000 or height > 8000:
            raise HTTPException(status_code=422, detail="Image dimensions are too large.")
        return image
    except UnidentifiedImageError as exc:
        raise HTTPException(status_code=422, detail="Upload is not a valid image.") from exc


@router.get("/status", response_model=DiseaseModelStatus)
def disease_status():
    return DiseaseModelStatus(**model_status())


@router.post("/predict", response_model=DiseasePredictionOut)
async def predict_disease(
    file: UploadFile = File(...),
    crop: str = Form(..., min_length=1, max_length=120),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if file.content_type not in ALLOWED_TYPES:
        raise HTTPException(
            status_code=415,
            detail="Use JPEG, PNG, or WEBP images.",
        )
    content = await file.read()
    image = _validate_image(content)
    try:
        result = predict_image(image, crop.strip())
    except FileNotFoundError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except Exception as exc:
        logger.exception("Disease inference failed")
        raise HTTPException(status_code=500, detail="Disease inference failed.") from exc

    row = DiseasePrediction(
        user_id=current_user.id,
        crop=result["crop"],
        disease_name=result["disease_name"],
        confidence=result["confidence"],
        status=result["status"],
        severity=result["severity"],
        symptoms=result["symptoms"],
        causes=result["causes"],
        treatment=result["treatment"],
        prevention=result["prevention"],
        model_name=result["model_name"],
        model_version=result["model_version"],
        image_hash=hashlib.sha256(content).hexdigest(),
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return row


@router.get("/history", response_model=list[DiseasePredictionOut])
def disease_history(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    rows = (
        db.query(DiseasePrediction)
        .filter(DiseasePrediction.user_id == current_user.id)
        .order_by(DiseasePrediction.created_at.desc())
        .limit(50)
        .all()
    )
    return rows
