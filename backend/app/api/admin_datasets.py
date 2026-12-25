from __future__ import annotations

import csv
import io

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.api.auth import require_admin
from app.db.session import get_db
from app.models.tables import (
    AgriculturalDataset,
    AuditLog,
    DatasetImport,
    DatasetValidationError,
    User,
)
from app.schemas.dto import AgriculturalDatasetOut, DatasetImportOut, DatasetPreviewOut
from app.services.data_import_service import (
    DATASET_TYPES,
    import_upload,
    preview_upload,
)

router = APIRouter(prefix="/admin/datasets", tags=["admin-datasets"])


def _dataset_out(dataset: AgriculturalDataset) -> AgriculturalDatasetOut:
    return AgriculturalDatasetOut.model_validate(dataset)


@router.get("", response_model=list[AgriculturalDatasetOut])
def list_datasets(
    status: str | None = Query(default=None, max_length=30),
    dataset_type: str | None = Query(default=None, max_length=50),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin),
):
    del current_user
    query = db.query(AgriculturalDataset)
    if status:
        query = query.filter(AgriculturalDataset.status == status.strip().lower())
    if dataset_type:
        query = query.filter(
            AgriculturalDataset.dataset_type == dataset_type.strip().lower()
        )
    return [_dataset_out(row) for row in query.order_by(AgriculturalDataset.dataset_name).all()]


@router.post("/preview", response_model=DatasetPreviewOut)
async def preview_dataset(
    file: UploadFile = File(...),
    dataset_type: str = Form(...),
    current_user: User = Depends(require_admin),
):
    del current_user
    if dataset_type not in DATASET_TYPES:
        raise HTTPException(status_code=422, detail="Unsupported dataset type.")
    content = await file.read()
    try:
        preview = preview_upload(file.filename or "upload", content, dataset_type)
        return DatasetPreviewOut(**preview)
    except (ValueError, UnicodeDecodeError) as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.post("/import")
async def import_dataset(
    file: UploadFile = File(...),
    dataset_name: str = Form(..., min_length=2, max_length=200),
    source_organization: str = Form(..., min_length=2, max_length=200),
    source_url: str | None = Form(default=None, max_length=2048),
    reference_year: int | None = Form(default=None),
    geographic_level: str = Form(..., min_length=1, max_length=50),
    dataset_type: str = Form(...),
    dataset_version: str = Form(..., min_length=1, max_length=80),
    license_information: str | None = Form(default=None, max_length=500),
    description: str | None = Form(default=None),
    methodology: str | None = Form(default=None),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin),
):
    if dataset_type not in DATASET_TYPES:
        raise HTTPException(status_code=422, detail="Unsupported dataset type.")
    content = await file.read()
    try:
        dataset, import_record = import_upload(
            db,
            actor_user_id=current_user.id,
            file_name=file.filename or "upload",
            content=content,
            dataset_name=dataset_name.strip(),
            source_organization=source_organization.strip(),
            source_url=source_url.strip() if source_url else None,
            reference_year=reference_year,
            geographic_level=geographic_level.strip(),
            dataset_type=dataset_type,
            dataset_version=dataset_version.strip(),
            license_information=license_information,
            description=description,
            methodology=methodology,
        )
        db.add(
            AuditLog(
                actor_user_id=current_user.id,
                action="dataset_import",
                details=f"{dataset.dataset_name} v{dataset.dataset_version}",
            )
        )
        db.commit()
        return {
            "dataset": _dataset_out(dataset),
            "import": DatasetImportOut.model_validate(import_record),
        }
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail="Dataset import failed.") from exc


@router.get("/import-history", response_model=list[DatasetImportOut])
def import_history(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin),
):
    del current_user
    rows = (
        db.query(DatasetImport)
        .order_by(DatasetImport.started_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )
    return [DatasetImportOut.model_validate(row) for row in rows]


@router.get("/{dataset_id}")
def dataset_detail(
    dataset_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin),
):
    del current_user
    dataset = db.query(AgriculturalDataset).filter(AgriculturalDataset.id == dataset_id).first()
    if not dataset:
        raise HTTPException(status_code=404, detail="Dataset not found.")
    imports = (
        db.query(DatasetImport)
        .filter(DatasetImport.dataset_id == dataset.id)
        .order_by(DatasetImport.started_at.desc())
        .all()
    )
    errors = (
        db.query(DatasetValidationError)
        .join(DatasetImport, DatasetValidationError.import_id == DatasetImport.id)
        .filter(DatasetImport.dataset_id == dataset.id)
        .order_by(DatasetValidationError.id.desc())
        .limit(100)
        .all()
    )
    return {
        "dataset": _dataset_out(dataset),
        "imports": [DatasetImportOut.model_validate(row) for row in imports],
        "validation_errors": [
            {
                "row_number": row.row_number,
                "column_name": row.column_name,
                "original_value": row.original_value,
                "error_type": row.error_type,
                "message": row.message,
            }
            for row in errors
        ],
    }


@router.patch("/{dataset_id}/deactivate")
def deactivate_dataset(
    dataset_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin),
):
    dataset = db.query(AgriculturalDataset).filter(AgriculturalDataset.id == dataset_id).first()
    if not dataset:
        raise HTTPException(status_code=404, detail="Dataset not found.")
    dataset.active = False
    dataset.status = "deactivated"
    db.add(dataset)
    db.add(
        AuditLog(
            actor_user_id=current_user.id,
            action="dataset_deactivated",
            details=f"{dataset.dataset_name} v{dataset.dataset_version}",
        )
    )
    db.commit()
    db.refresh(dataset)
    return _dataset_out(dataset)


@router.get("/export/metadata")
def export_metadata(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin),
):
    del current_user
    rows = db.query(AgriculturalDataset).order_by(AgriculturalDataset.dataset_name).all()
    output = io.StringIO(newline="")
    writer = csv.writer(output)
    writer.writerow(
        [
            "Dataset",
            "Organization",
            "Source URL",
            "Reference Year",
            "Geographic Level",
            "Type",
            "Version",
            "Import Date",
            "Record Count",
            "Status",
            "Validation",
            "Checksum",
            "License",
            "Active",
        ]
    )
    for row in rows:
        writer.writerow(
            [
                row.dataset_name,
                row.source_organization,
                row.source_url or "",
                row.reference_year or "",
                row.geographic_level,
                row.dataset_type,
                row.dataset_version,
                row.import_date.isoformat() if row.import_date else "",
                row.record_count,
                row.status,
                row.validation_status,
                row.checksum or "",
                row.license_information or "",
                row.active,
            ]
        )
    output.seek(0)
    return StreamingResponse(
        iter([output.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="dataset-metadata.csv"'},
    )
