from __future__ import annotations

import csv
import hashlib
import io
import json
import re
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from openpyxl import load_workbook
from sqlalchemy.orm import Session

from app.models.tables import (
    AgriculturalDataset,
    AgriculturalStatistic,
    CensusVillage,
    CropStatistic,
    DatasetImport,
    DatasetValidationError,
    Location,
    RegionalSoilData,
)

MAX_FILE_BYTES = 20 * 1024 * 1024
MAX_PREVIEW_ROWS = 10
MAX_STORED_ERRORS = 100

DATASET_TYPES = {"census", "agriculture", "soil", "crop", "location"}

REQUIRED_COLUMNS = {
    "census": {"district", "village"},
    "agriculture": {"district", "variable", "value", "unit"},
    "soil": {"district"},
    "crop": {"district", "crop"},
    "location": {"district", "village"},
}

COLUMN_ALIASES = {
    "district": ["district", "district_name", "districtname"],
    "taluk": ["taluk", "subdistrict", "subdistrict_name", "tehsil", "block"],
    "village": ["village", "village_name", "town", "town_name"],
    "census_village_code": ["census_village_code", "village_code", "lgd_code"],
    "households": ["households", "number_of_households", "total_households"],
    "total_population": ["total_population", "population", "persons"],
    "male_population": ["male_population", "male", "males"],
    "female_population": ["female_population", "female", "females"],
    "literacy": ["literacy", "literate_population", "literates"],
    "total_workers": ["total_workers", "workers"],
    "main_workers": ["main_workers"],
    "marginal_workers": ["marginal_workers"],
    "main_cultivators": ["main_cultivators", "cultivators"],
    "agricultural_labourers": ["agricultural_labourers", "agricultural_laborers"],
    "rural_urban": ["rural_urban", "classification"],
    "variable": ["variable", "variable_name", "indicator", "statistic"],
    "value": ["value", "statistic_value", "measurement"],
    "unit": ["unit", "measurement_unit"],
    "crop": ["crop", "crop_name", "commodity"],
    "season": ["season", "crop_season"],
    "area": ["area", "cultivated_area", "area_hectares"],
    "production": ["production", "production_tonnes", "output"],
    "yield": ["yield", "yield_value", "yield_tonnes_per_hectare"],
    "irrigation_available": ["irrigation_available", "irrigated", "irrigation"],
    "soil_type": ["soil_type", "soil_class"],
    "soil_ph": ["soil_ph", "ph", "p_h"],
    "electrical_conductivity": ["electrical_conductivity", "ec"],
    "organic_carbon": ["organic_carbon", "oc"],
    "nitrogen": ["nitrogen", "n"],
    "phosphorus": ["phosphorus", "p"],
    "potassium": ["potassium", "k"],
    "soil_texture": ["soil_texture", "texture"],
    "drainage": ["drainage", "soil_drainage"],
    "postal_code": ["postal_code", "pincode", "pin_code"],
    "district_code": ["district_code", "district_lgd_code"],
    "taluk_code": ["taluk_code", "subdistrict_code", "block_code"],
    "village_code": ["village_code", "lgd_village_code", "village_lgd_code"],
}


def normalize_column(value: Any) -> str:
    return re.sub(r"[^a-z0-9]+", "_", str(value or "").strip().lower()).strip("_")


def normalize_text(value: Any) -> str:
    return " ".join(str(value or "").strip().split())


def parse_numeric(value: Any) -> float | None:
    if value is None or str(value).strip() == "":
        return None
    try:
        cleaned = str(value).strip().replace(",", "")
        return float(cleaned)
    except (TypeError, ValueError):
        return None


def parse_integer(value: Any) -> int | None:
    number = parse_numeric(value)
    return int(number) if number is not None and number.is_integer() else None


def parse_bool(value: Any) -> bool | None:
    if value is None or str(value).strip() == "":
        return None
    normalized = str(value).strip().lower()
    if normalized in {"true", "1", "yes", "y", "available", "irrigated"}:
        return True
    if normalized in {"false", "0", "no", "n", "unavailable", "rainfed"}:
        return False
    return None


def _find_supported_zip_member(archive: zipfile.ZipFile) -> tuple[str, bytes]:
    for member in archive.infolist():
        name = member.filename
        if member.is_dir():
            continue
        suffix = Path(name).suffix.lower()
        if suffix in {".csv", ".xlsx"}:
            if member.file_size > MAX_FILE_BYTES:
                raise ValueError("ZIP member exceeds the 20 MB size limit.")
            return name, archive.read(member)
    raise ValueError("ZIP does not contain a supported CSV or XLSX file.")


def parse_upload(file_name: str, content: bytes) -> tuple[list[str], list[dict[str, Any]]]:
    if len(content) > MAX_FILE_BYTES:
        raise ValueError("Upload exceeds the 20 MB size limit.")

    suffix = Path(file_name).suffix.lower()
    if suffix == ".csv":
        text = content.decode("utf-8-sig")
        reader = csv.DictReader(io.StringIO(text))
        rows = [dict(row) for row in reader]
        return list(reader.fieldnames or []), rows

    if suffix == ".xlsx":
        workbook = load_workbook(io.BytesIO(content), read_only=True, data_only=True)
        sheet = workbook.active
        rows_iter = sheet.iter_rows(values_only=True)
        headers = [str(value or "") for value in next(rows_iter, [])]
        rows = []
        for values in rows_iter:
            row = {
                headers[index]: values[index] if index < len(values) else None
                for index in range(len(headers))
            }
            rows.append(row)
        workbook.close()
        return headers, rows

    if suffix == ".zip":
        with zipfile.ZipFile(io.BytesIO(content)) as archive:
            member_name, member_content = _find_supported_zip_member(archive)
        return parse_upload(member_name, member_content)

    raise ValueError("Only CSV, XLSX, and ZIP uploads are supported.")


def _canonical_column(column: str) -> str:
    normalized = normalize_column(column)
    for canonical, aliases in COLUMN_ALIASES.items():
        if normalized in aliases:
            return canonical
    return normalized


def _row_key(dataset_type: str, row: dict[str, Any]) -> tuple[str, ...]:
    canonical = {_canonical_column(key): value for key, value in row.items()}
    if dataset_type == "census":
        fields = ["district", "taluk", "village", "census_village_code"]
    elif dataset_type == "location":
        fields = ["district", "taluk", "village", "village_code"]
    elif dataset_type == "crop":
        fields = ["district", "taluk", "village", "crop", "season"]
    elif dataset_type == "soil":
        fields = ["district", "taluk", "village", "soil_type", "soil_ph"]
    else:
        fields = ["district", "taluk", "village", "crop", "season", "variable", "unit"]
    return tuple(normalize_text(canonical.get(field)).casefold() for field in fields)


def _validation_errors(
    dataset_type: str,
    rows: list[dict[str, Any]],
) -> tuple[list[dict[str, Any]], int, int]:
    errors: list[dict[str, Any]] = []
    seen: set[tuple[str, ...]] = set()
    duplicate_rows = 0
    rejected_rows = 0

    for row_number, row in enumerate(rows, start=2):
        canonical = {_canonical_column(key): value for key, value in row.items()}
        row_errors: list[str] = []

        if not normalize_text(canonical.get("district")):
            row_errors.append("district is required")

        if dataset_type == "census" and not normalize_text(canonical.get("village")):
            row_errors.append("village is required")
        elif dataset_type == "location" and not normalize_text(canonical.get("village")):
            row_errors.append("village is required")
        elif dataset_type == "crop" and not normalize_text(canonical.get("crop")):
            row_errors.append("crop is required")
        elif dataset_type == "agriculture":
            if not normalize_text(canonical.get("variable")):
                row_errors.append("variable is required")
            if parse_numeric(canonical.get("value")) is None:
                row_errors.append("value must be numeric")
            if not normalize_text(canonical.get("unit")):
                row_errors.append("unit is required")
        elif dataset_type == "soil":
            soil_fields = [
                canonical.get("soil_type"),
                canonical.get("soil_ph"),
                canonical.get("nitrogen"),
                canonical.get("phosphorus"),
                canonical.get("potassium"),
            ]
            if not any(normalize_text(value) for value in soil_fields):
                row_errors.append("at least one soil value is required")

        key = _row_key(dataset_type, row)
        if key in seen:
            duplicate_rows += 1
            row_errors.append("duplicate row")
        seen.add(key)

        if row_errors:
            rejected_rows += 1
            errors.extend(
                {
                    "row_number": row_number,
                    "column_name": None,
                    "original_value": None,
                    "error_type": "validation",
                    "message": message,
                }
                for message in row_errors
            )

    return errors, duplicate_rows, rejected_rows


def preview_upload(
    file_name: str,
    content: bytes,
    dataset_type: str,
) -> dict[str, Any]:
    if dataset_type not in DATASET_TYPES:
        raise ValueError("Unsupported dataset type.")
    columns, rows = parse_upload(file_name, content)
    normalized = [_canonical_column(column) for column in columns]
    errors, duplicate_rows, rejected_rows = _validation_errors(dataset_type, rows)
    required = sorted(REQUIRED_COLUMNS[dataset_type])
    missing = sorted(set(required) - set(normalized))
    return {
        "file_name": Path(file_name).name,
        "checksum": hashlib.sha256(content).hexdigest(),
        "dataset_type": dataset_type,
        "columns": columns,
        "normalized_columns": normalized,
        "preview_rows": rows[:MAX_PREVIEW_ROWS],
        "record_count": len(rows),
        "duplicate_rows": duplicate_rows,
        "rejected_rows": rejected_rows,
        "errors": errors[:MAX_STORED_ERRORS],
        "required_columns": required,
        "missing_required_columns": missing,
    }


def _dataset_record(
    db: Session,
    *,
    dataset_name: str,
    source_organization: str,
    source_url: str | None,
    reference_year: int | None,
    geographic_level: str,
    dataset_type: str,
    dataset_version: str,
    checksum: str,
    record_count: int,
    validation_status: str,
    file_format: str,
    license_information: str | None,
    description: str | None,
    methodology: str | None,
) -> AgriculturalDataset:
    existing = (
        db.query(AgriculturalDataset)
        .filter(
            AgriculturalDataset.dataset_name == dataset_name,
            AgriculturalDataset.dataset_version == dataset_version,
        )
        .first()
    )
    if existing:
        if existing.checksum == checksum:
            raise ValueError("This exact dataset version and checksum already exist.")
        if existing.is_verified:
            raise ValueError(
                "A verified dataset cannot be overwritten. Use a new dataset version."
            )
        existing.checksum = checksum
        existing.record_count = record_count
        existing.status = "imported"
        existing.validation_status = validation_status
        existing.import_date = datetime.now(timezone.utc)
        existing.last_update = datetime.now(timezone.utc)
        existing.file_format = file_format
        existing.license_information = license_information
        existing.description = description
        existing.methodology = methodology
        existing.active = True
        return existing

    dataset = AgriculturalDataset(
        dataset_name=dataset_name,
        source_organization=source_organization,
        source_url=source_url,
        reference_year=reference_year,
        geographic_level=geographic_level,
        dataset_type=dataset_type,
        dataset_version=dataset_version,
        import_date=datetime.now(timezone.utc),
        record_count=record_count,
        status="imported",
        validation_status=validation_status,
        checksum=checksum,
        file_format=file_format,
        license_information=license_information,
        description=description,
        methodology=methodology,
        is_verified=False,
        active=True,
        last_update=datetime.now(timezone.utc),
    )
    db.add(dataset)
    db.flush()
    return dataset


def _to_census(row: dict[str, Any], dataset_id: int, reference_year: int) -> CensusVillage:
    value = {_canonical_column(key): item for key, item in row.items()}
    return CensusVillage(
        dataset_id=dataset_id,
        district=normalize_text(value.get("district")),
        taluk=normalize_text(value.get("taluk")) or None,
        village=normalize_text(value.get("village")),
        census_village_code=normalize_text(value.get("census_village_code")) or None,
        households=parse_integer(value.get("households")),
        total_population=parse_integer(value.get("total_population")),
        male_population=parse_integer(value.get("male_population")),
        female_population=parse_integer(value.get("female_population")),
        literacy=parse_integer(value.get("literacy")),
        total_workers=parse_integer(value.get("total_workers")),
        main_workers=parse_integer(value.get("main_workers")),
        marginal_workers=parse_integer(value.get("marginal_workers")),
        main_cultivators=parse_integer(value.get("main_cultivators")),
        agricultural_labourers=parse_integer(value.get("agricultural_labourers")),
        rural_urban=normalize_text(value.get("rural_urban")) or None,
        reference_year=reference_year,
        source_column_mapping=json.dumps(
            {key: _canonical_column(key) for key in row},
            ensure_ascii=False,
        ),
    )


def _to_agricultural_statistic(
    row: dict[str, Any],
    dataset_id: int,
    reference_year: int | None,
) -> AgriculturalStatistic:
    value = {_canonical_column(key): item for key, item in row.items()}
    variable = normalize_text(value.get("variable"))
    return AgriculturalStatistic(
        dataset_id=dataset_id,
        district=normalize_text(value.get("district")),
        taluk=normalize_text(value.get("taluk")) or None,
        village=normalize_text(value.get("village")) or None,
        crop=normalize_text(value.get("crop")) or None,
        season=normalize_text(value.get("season")) or None,
        variable_name=variable,
        normalized_variable_name=normalize_column(variable),
        value=float(parse_numeric(value.get("value"))),
        unit=normalize_text(value.get("unit")),
        value_type=normalize_text(value.get("value_type")) or "observed",
        source_column=next(
            (key for key in row if _canonical_column(key) == "value"),
            None,
        ),
        transformation_method="Numeric conversion and normalized geographic fields",
        reference_year=reference_year,
    )


def _to_soil(row: dict[str, Any], dataset_id: int, reference_year: int | None) -> RegionalSoilData:
    value = {_canonical_column(key): item for key, item in row.items()}
    return RegionalSoilData(
        dataset_id=dataset_id,
        district=normalize_text(value.get("district")),
        taluk=normalize_text(value.get("taluk")) or None,
        village=normalize_text(value.get("village")) or None,
        soil_type=normalize_text(value.get("soil_type")) or None,
        soil_ph=parse_numeric(value.get("soil_ph")),
        electrical_conductivity=parse_numeric(value.get("electrical_conductivity")),
        organic_carbon=parse_numeric(value.get("organic_carbon")),
        nitrogen=parse_numeric(value.get("nitrogen")),
        phosphorus=parse_numeric(value.get("phosphorus")),
        potassium=parse_numeric(value.get("potassium")),
        soil_texture=normalize_text(value.get("soil_texture")) or None,
        drainage=normalize_text(value.get("drainage")) or None,
        irrigation_available=parse_bool(value.get("irrigation_available")),
        measurement_type=normalize_text(value.get("measurement_type")) or "regional_average",
        reference_year=reference_year,
        geographic_resolution=normalize_text(value.get("geographic_resolution")) or "district",
    )


def _to_crop(row: dict[str, Any], dataset_id: int, reference_year: int | None) -> CropStatistic:
    value = {_canonical_column(key): item for key, item in row.items()}
    return CropStatistic(
        dataset_id=dataset_id,
        district=normalize_text(value.get("district")),
        taluk=normalize_text(value.get("taluk")) or None,
        village=normalize_text(value.get("village")) or None,
        crop=normalize_text(value.get("crop")),
        season=normalize_text(value.get("season")) or None,
        area=parse_numeric(value.get("area")),
        production=parse_numeric(value.get("production")),
        yield_value=parse_numeric(value.get("yield")),
        unit=normalize_text(value.get("unit")) or None,
        irrigation_available=parse_bool(value.get("irrigation_available")),
        reference_year=reference_year,
    )


def _to_location(row: dict[str, Any], reference_year: int | None) -> Location:
    value = {_canonical_column(key): item for key, item in row.items()}
    return Location(
        state="Tamil Nadu",
        district=normalize_text(value.get("district")),
        taluk=normalize_text(value.get("taluk")) or None,
        village=normalize_text(value.get("village")),
        postal_code=normalize_text(value.get("postal_code")) or None,
        district_code=normalize_text(value.get("district_code")) or None,
        taluk_code=normalize_text(value.get("taluk_code")) or None,
        village_code=normalize_text(value.get("village_code")) or None,
        source="Official dataset import",
        reference_year=reference_year,
    )


def import_upload(
    db: Session,
    *,
    actor_user_id: int | None,
    file_name: str,
    content: bytes,
    dataset_name: str,
    source_organization: str,
    source_url: str | None,
    reference_year: int | None,
    geographic_level: str,
    dataset_type: str,
    dataset_version: str,
    license_information: str | None,
    description: str | None,
    methodology: str | None,
) -> tuple[AgriculturalDataset, DatasetImport]:
    preview = preview_upload(file_name, content, dataset_type)
    checksum = preview["checksum"]
    import_record = DatasetImport(
        actor_user_id=actor_user_id,
        file_name=Path(file_name).name,
        checksum=checksum,
        import_type="import",
        status="running",
        record_count=preview["record_count"],
        accepted_count=0,
        rejected_count=preview["rejected_rows"],
        validation_summary=json.dumps(
            {
                "missing_required_columns": preview["missing_required_columns"],
                "duplicate_rows": preview["duplicate_rows"],
                "rejected_rows": preview["rejected_rows"],
            }
        ),
    )
    db.add(import_record)
    db.flush()

    try:
        if preview["missing_required_columns"]:
            raise ValueError(
                "Missing required columns: "
                + ", ".join(preview["missing_required_columns"])
            )
        if preview["rejected_rows"] == preview["record_count"] and preview["record_count"]:
            raise ValueError("All rows failed validation.")

        columns, rows = parse_upload(file_name, content)
        del columns
        valid_rows = []
        errors, _, _ = _validation_errors(dataset_type, rows)
        invalid_row_numbers = {
            error["row_number"] for error in errors if error["row_number"]
        }
        for row_number, row in enumerate(rows, start=2):
            if row_number not in invalid_row_numbers:
                valid_rows.append(row)

        validation_status = "validated" if not errors else "partially_validated"
        dataset = _dataset_record(
            db,
            dataset_name=dataset_name,
            source_organization=source_organization,
            source_url=source_url,
            reference_year=reference_year,
            geographic_level=geographic_level,
            dataset_type=dataset_type,
            dataset_version=dataset_version,
            checksum=checksum,
            record_count=len(valid_rows),
            validation_status=validation_status,
            file_format=Path(file_name).suffix.lower().lstrip("."),
            license_information=license_information,
            description=description,
            methodology=methodology,
        )
        import_record.dataset_id = dataset.id

        for row in valid_rows:
            if dataset_type == "census":
                db.add(_to_census(row, dataset.id, reference_year or 2011))
            elif dataset_type == "agriculture":
                db.add(_to_agricultural_statistic(row, dataset.id, reference_year))
            elif dataset_type == "soil":
                db.add(_to_soil(row, dataset.id, reference_year))
            elif dataset_type == "crop":
                db.add(_to_crop(row, dataset.id, reference_year))
            elif dataset_type == "location":
                db.add(_to_location(row, reference_year))

        for error in errors[:MAX_STORED_ERRORS]:
            db.add(
                DatasetValidationError(
                    import_id=import_record.id,
                    row_number=error["row_number"],
                    column_name=error["column_name"],
                    original_value=error["original_value"],
                    error_type=error["error_type"],
                    message=error["message"],
                )
            )

        import_record.accepted_count = len(valid_rows)
        import_record.rejected_count = preview["record_count"] - len(valid_rows)
        import_record.status = "completed"
        import_record.completed_at = datetime.now(timezone.utc)
        db.commit()
        db.refresh(dataset)
        db.refresh(import_record)
        return dataset, import_record
    except Exception as exc:
        db.rollback()
        import_record.status = "failed"
        import_record.error_message = str(exc)
        import_record.completed_at = datetime.now(timezone.utc)
        db.add(import_record)
        db.commit()
        raise
