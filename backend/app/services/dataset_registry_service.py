from __future__ import annotations

import json
from pathlib import Path

from sqlalchemy.orm import Session

from app.models.tables import AgriculturalDataset

REGISTRY_PATH = Path(__file__).resolve().parents[1] / "data" / "dataset_registry.json"


def ensure_dataset_registry(db: Session) -> int:
    if not REGISTRY_PATH.exists():
        return 0

    entries = json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))
    inserted = 0
    for entry in entries:
        existing = (
            db.query(AgriculturalDataset)
            .filter(
                AgriculturalDataset.dataset_name == entry["dataset_name"],
                AgriculturalDataset.dataset_version == entry["dataset_version"],
            )
            .first()
        )
        if existing:
            continue
        db.add(
            AgriculturalDataset(
                dataset_name=entry["dataset_name"],
                source_organization=entry["source_organization"],
                source_url=entry["source_url"],
                reference_year=entry.get("reference_year"),
                geographic_level=entry["geographic_level"],
                dataset_type=entry["dataset_type"],
                dataset_version=entry["dataset_version"],
                record_count=0,
                status="identified",
                validation_status="not_validated",
                file_format=entry.get("file_format"),
                update_frequency=entry.get("update_frequency"),
                license_information=entry.get("license_information"),
                description=entry.get("description"),
                methodology=entry.get("methodology"),
                is_verified=False,
                active=entry.get("active", True),
            )
        )
        inserted += 1
    db.commit()
    return inserted
