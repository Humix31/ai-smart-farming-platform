from datetime import datetime, timezone

from sqlalchemy import (
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    phone: Mapped[str | None] = mapped_column(String(30), nullable=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    district: Mapped[str | None] = mapped_column(String(120), nullable=True)
    taluk: Mapped[str | None] = mapped_column(String(120), nullable=True)
    village: Mapped[str | None] = mapped_column(String(160), nullable=True)
    state: Mapped[str] = mapped_column(String(120), default="Tamil Nadu")
    language: Mapped[str] = mapped_column(String(20), default="en")
    role: Mapped[str] = mapped_column(String(30), default="farmer", index=True)
    account_status: Mapped[str] = mapped_column(String(20), default="active", index=True)
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)
    profile_picture: Mapped[str | None] = mapped_column(String(2048), nullable=True)
    device_id: Mapped[str | None] = mapped_column(String(50), nullable=True, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc), index=True)
    last_login_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    last_activity_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True, index=True)


class OAuthAccount(Base):
    __tablename__ = "oauth_accounts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    provider: Mapped[str] = mapped_column(String(30), nullable=False)
    provider_user_id: Mapped[str] = mapped_column(String(255), nullable=False)
    email: Mapped[str] = mapped_column(String(255), nullable=False)
    name: Mapped[str | None] = mapped_column(String(120), nullable=True)
    profile_picture: Mapped[str | None] = mapped_column(String(2048), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=lambda: datetime.now(timezone.utc),
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )

    __table_args__ = (
        UniqueConstraint(
            "provider",
            "provider_user_id",
            name="uq_oauth_provider_user",
        ),
    )


class UserActivity(Base):
    __tablename__ = "user_activity"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    event_type: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    details: Mapped[str | None] = mapped_column(Text, nullable=True)
    occurred_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=lambda: datetime.now(timezone.utc),
        index=True,
    )


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    actor_user_id: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    target_user_id: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    action: Mapped[str] = mapped_column(String(80), nullable=False, index=True)
    details: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=lambda: datetime.now(timezone.utc),
        index=True,
    )


class AgriculturalDataset(Base):
    __tablename__ = "agricultural_datasets"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    dataset_name: Mapped[str] = mapped_column(String(200), nullable=False)
    source_organization: Mapped[str] = mapped_column(String(200), nullable=False)
    source_url: Mapped[str | None] = mapped_column(String(2048), nullable=True)
    reference_year: Mapped[int | None] = mapped_column(Integer, nullable=True)
    geographic_level: Mapped[str] = mapped_column(String(50), nullable=False)
    dataset_type: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    dataset_version: Mapped[str] = mapped_column(String(80), nullable=False)
    import_date: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    record_count: Mapped[int] = mapped_column(Integer, default=0)
    status: Mapped[str] = mapped_column(String(30), default="identified", index=True)
    validation_status: Mapped[str] = mapped_column(String(30), default="not_validated")
    checksum: Mapped[str | None] = mapped_column(String(64), nullable=True)
    license_information: Mapped[str | None] = mapped_column(String(500), nullable=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    file_format: Mapped[str | None] = mapped_column(String(30), nullable=True)
    update_frequency: Mapped[str | None] = mapped_column(String(100), nullable=True)
    methodology: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_verified: Mapped[bool] = mapped_column(Boolean, default=False)
    active: Mapped[bool] = mapped_column(Boolean, default=True, index=True)
    last_update: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=lambda: datetime.now(timezone.utc),
    )

    imports: Mapped[list["DatasetImport"]] = relationship(
        "DatasetImport",
        back_populates="dataset",
    )
    census_villages: Mapped[list["CensusVillage"]] = relationship(
        "CensusVillage",
        back_populates="dataset",
    )
    statistics: Mapped[list["AgriculturalStatistic"]] = relationship(
        "AgriculturalStatistic",
        back_populates="dataset",
    )
    soil_records: Mapped[list["RegionalSoilData"]] = relationship(
        "RegionalSoilData",
        back_populates="dataset",
    )
    crop_records: Mapped[list["CropStatistic"]] = relationship(
        "CropStatistic",
        back_populates="dataset",
    )

    __table_args__ = (
        UniqueConstraint(
            "dataset_name",
            "dataset_version",
            name="uq_agricultural_dataset_version",
        ),
    )


class DatasetImport(Base):
    __tablename__ = "dataset_imports"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    dataset_id: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("agricultural_datasets.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    actor_user_id: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    file_name: Mapped[str] = mapped_column(String(255), nullable=False)
    checksum: Mapped[str] = mapped_column(String(64), nullable=False)
    import_type: Mapped[str] = mapped_column(String(30), nullable=False)
    status: Mapped[str] = mapped_column(String(30), nullable=False, index=True)
    record_count: Mapped[int] = mapped_column(Integer, default=0)
    accepted_count: Mapped[int] = mapped_column(Integer, default=0)
    rejected_count: Mapped[int] = mapped_column(Integer, default=0)
    validation_summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    started_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=lambda: datetime.now(timezone.utc),
    )
    completed_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    dataset: Mapped[AgriculturalDataset | None] = relationship(
        "AgriculturalDataset",
        back_populates="imports",
    )
    validation_errors: Mapped[list["DatasetValidationError"]] = relationship(
        "DatasetValidationError",
        back_populates="import_record",
    )


class DatasetValidationError(Base):
    __tablename__ = "dataset_validation_errors"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    import_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("dataset_imports.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    row_number: Mapped[int] = mapped_column(Integer, nullable=False)
    column_name: Mapped[str | None] = mapped_column(String(120), nullable=True)
    original_value: Mapped[str | None] = mapped_column(Text, nullable=True)
    error_type: Mapped[str] = mapped_column(String(80), nullable=False)
    message: Mapped[str] = mapped_column(Text, nullable=False)

    import_record: Mapped[DatasetImport] = relationship(
        "DatasetImport",
        back_populates="validation_errors",
    )


class Location(Base):
    __tablename__ = "locations"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    state: Mapped[str] = mapped_column(String(120), default="Tamil Nadu")
    district: Mapped[str] = mapped_column(String(120), index=True)
    taluk: Mapped[str | None] = mapped_column(String(120), nullable=True, index=True)
    village: Mapped[str | None] = mapped_column(String(160), nullable=True, index=True)
    postal_code: Mapped[str | None] = mapped_column(String(20), nullable=True)
    district_code: Mapped[str | None] = mapped_column(String(50), nullable=True)
    taluk_code: Mapped[str | None] = mapped_column(String(50), nullable=True)
    village_code: Mapped[str | None] = mapped_column(String(50), nullable=True)
    source: Mapped[str] = mapped_column(String(200), nullable=False)
    reference_year: Mapped[int | None] = mapped_column(Integer, nullable=True)
    validation_status: Mapped[str] = mapped_column(String(30), default="not_validated")
    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=lambda: datetime.now(timezone.utc),
    )

    __table_args__ = (
        UniqueConstraint(
            "state",
            "district",
            "taluk",
            "village",
            "village_code",
            name="uq_location_hierarchy",
        ),
    )


class CensusVillage(Base):
    __tablename__ = "census_villages"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    dataset_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("agricultural_datasets.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    district: Mapped[str] = mapped_column(String(120), index=True)
    taluk: Mapped[str | None] = mapped_column(String(120), nullable=True, index=True)
    village: Mapped[str] = mapped_column(String(160), index=True)
    census_village_code: Mapped[str | None] = mapped_column(String(50), nullable=True)
    households: Mapped[int | None] = mapped_column(Integer, nullable=True)
    total_population: Mapped[int | None] = mapped_column(Integer, nullable=True)
    male_population: Mapped[int | None] = mapped_column(Integer, nullable=True)
    female_population: Mapped[int | None] = mapped_column(Integer, nullable=True)
    literacy: Mapped[int | None] = mapped_column(Integer, nullable=True)
    total_workers: Mapped[int | None] = mapped_column(Integer, nullable=True)
    main_workers: Mapped[int | None] = mapped_column(Integer, nullable=True)
    marginal_workers: Mapped[int | None] = mapped_column(Integer, nullable=True)
    main_cultivators: Mapped[int | None] = mapped_column(Integer, nullable=True)
    agricultural_labourers: Mapped[int | None] = mapped_column(Integer, nullable=True)
    rural_urban: Mapped[str | None] = mapped_column(String(20), nullable=True)
    reference_year: Mapped[int] = mapped_column(Integer, nullable=False)
    source_column_mapping: Mapped[str | None] = mapped_column(Text, nullable=True)
    validation_status: Mapped[str] = mapped_column(String(30), default="validated")

    dataset: Mapped[AgriculturalDataset] = relationship(
        "AgriculturalDataset",
        back_populates="census_villages",
    )

    __table_args__ = (
        UniqueConstraint(
            "dataset_id",
            "census_village_code",
            "district",
            "taluk",
            "village",
            name="uq_census_village_record",
        ),
    )


class AgriculturalStatistic(Base):
    __tablename__ = "agricultural_statistics"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    dataset_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("agricultural_datasets.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    district: Mapped[str] = mapped_column(String(120), index=True)
    taluk: Mapped[str | None] = mapped_column(String(120), nullable=True, index=True)
    village: Mapped[str | None] = mapped_column(String(160), nullable=True, index=True)
    crop: Mapped[str | None] = mapped_column(String(120), nullable=True, index=True)
    season: Mapped[str | None] = mapped_column(String(80), nullable=True)
    variable_name: Mapped[str] = mapped_column(String(120), nullable=False)
    normalized_variable_name: Mapped[str] = mapped_column(String(120), nullable=False)
    value: Mapped[float] = mapped_column(Float, nullable=False)
    unit: Mapped[str] = mapped_column(String(80), nullable=False)
    value_type: Mapped[str] = mapped_column(String(30), default="observed")
    source_column: Mapped[str | None] = mapped_column(String(120), nullable=True)
    transformation_method: Mapped[str | None] = mapped_column(Text, nullable=True)
    reference_year: Mapped[int | None] = mapped_column(Integer, nullable=True)
    validation_status: Mapped[str] = mapped_column(String(30), default="validated")

    dataset: Mapped[AgriculturalDataset] = relationship(
        "AgriculturalDataset",
        back_populates="statistics",
    )

    __table_args__ = (
        Index("idx_agricultural_stat_geo", "district", "taluk", "village"),
        Index("idx_agricultural_stat_variable", "normalized_variable_name", "reference_year"),
    )


class RegionalSoilData(Base):
    __tablename__ = "regional_soil_data"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    dataset_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("agricultural_datasets.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    district: Mapped[str] = mapped_column(String(120), index=True)
    taluk: Mapped[str | None] = mapped_column(String(120), nullable=True, index=True)
    village: Mapped[str | None] = mapped_column(String(160), nullable=True, index=True)
    soil_type: Mapped[str | None] = mapped_column(String(120), nullable=True)
    soil_ph: Mapped[float | None] = mapped_column(Float, nullable=True)
    electrical_conductivity: Mapped[float | None] = mapped_column(Float, nullable=True)
    organic_carbon: Mapped[float | None] = mapped_column(Float, nullable=True)
    nitrogen: Mapped[float | None] = mapped_column(Float, nullable=True)
    phosphorus: Mapped[float | None] = mapped_column(Float, nullable=True)
    potassium: Mapped[float | None] = mapped_column(Float, nullable=True)
    soil_texture: Mapped[str | None] = mapped_column(String(120), nullable=True)
    drainage: Mapped[str | None] = mapped_column(String(120), nullable=True)
    irrigation_available: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    measurement_type: Mapped[str] = mapped_column(String(30), default="regional_average")
    reference_year: Mapped[int | None] = mapped_column(Integer, nullable=True)
    geographic_resolution: Mapped[str] = mapped_column(String(50), default="district")
    validation_status: Mapped[str] = mapped_column(String(30), default="validated")

    dataset: Mapped[AgriculturalDataset] = relationship(
        "AgriculturalDataset",
        back_populates="soil_records",
    )


class CropStatistic(Base):
    __tablename__ = "crop_statistics"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    dataset_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("agricultural_datasets.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    district: Mapped[str] = mapped_column(String(120), index=True)
    taluk: Mapped[str | None] = mapped_column(String(120), nullable=True, index=True)
    village: Mapped[str | None] = mapped_column(String(160), nullable=True, index=True)
    crop: Mapped[str] = mapped_column(String(120), index=True)
    season: Mapped[str | None] = mapped_column(String(80), nullable=True)
    area: Mapped[float | None] = mapped_column(Float, nullable=True)
    production: Mapped[float | None] = mapped_column(Float, nullable=True)
    yield_value: Mapped[float | None] = mapped_column(Float, nullable=True)
    unit: Mapped[str | None] = mapped_column(String(80), nullable=True)
    irrigation_available: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    reference_year: Mapped[int | None] = mapped_column(Integer, nullable=True)
    validation_status: Mapped[str] = mapped_column(String(30), default="validated")

    dataset: Mapped[AgriculturalDataset] = relationship(
        "AgriculturalDataset",
        back_populates="crop_records",
    )

    __table_args__ = (
        Index("idx_crop_stat_geo_crop", "district", "taluk", "village", "crop"),
    )


class CropRecommendation(Base):
    __tablename__ = "crop_recommendations"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    district: Mapped[str] = mapped_column(String(120), index=True)
    taluk: Mapped[str | None] = mapped_column(String(120), nullable=True)
    village: Mapped[str | None] = mapped_column(String(160), nullable=True)
    crop: Mapped[str | None] = mapped_column(String(120), nullable=True)
    season: Mapped[str | None] = mapped_column(String(80), nullable=True)
    soil_ph: Mapped[float | None] = mapped_column(Float, nullable=True)
    nitrogen: Mapped[float | None] = mapped_column(Float, nullable=True)
    phosphorus: Mapped[float | None] = mapped_column(Float, nullable=True)
    potassium: Mapped[float | None] = mapped_column(Float, nullable=True)
    soil_moisture: Mapped[float | None] = mapped_column(Float, nullable=True)
    temperature: Mapped[float | None] = mapped_column(Float, nullable=True)
    humidity: Mapped[float | None] = mapped_column(Float, nullable=True)
    rainfall: Mapped[float | None] = mapped_column(Float, nullable=True)
    irrigation_available: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    engine_type: Mapped[str] = mapped_column(String(50), default="rule_based")
    data_status: Mapped[str] = mapped_column(String(50), default="insufficient")
    recommendation_json: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=lambda: datetime.now(timezone.utc),
        index=True,
    )


class DiseasePrediction(Base):
    __tablename__ = "disease_predictions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    crop: Mapped[str] = mapped_column(String(120), nullable=False)
    disease_name: Mapped[str] = mapped_column(String(200), nullable=False)
    confidence: Mapped[float] = mapped_column(Float, nullable=False)
    status: Mapped[str] = mapped_column(String(30), nullable=False)
    severity: Mapped[str | None] = mapped_column(String(30), nullable=True)
    symptoms: Mapped[str | None] = mapped_column(Text, nullable=True)
    causes: Mapped[str | None] = mapped_column(Text, nullable=True)
    treatment: Mapped[str | None] = mapped_column(Text, nullable=True)
    prevention: Mapped[str | None] = mapped_column(Text, nullable=True)
    model_name: Mapped[str] = mapped_column(String(120), nullable=False)
    model_version: Mapped[str] = mapped_column(String(80), nullable=False)
    image_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=lambda: datetime.now(timezone.utc),
        index=True,
    )


class IoTDevice(Base):
    __tablename__ = "iot_devices"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    owner_user_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    device_id: Mapped[str] = mapped_column(String(50), unique=True, index=True)
    api_key_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    name: Mapped[str | None] = mapped_column(String(120), nullable=True)
    status: Mapped[str] = mapped_column(String(30), default="registered", index=True)
    auto_irrigation: Mapped[bool] = mapped_column(Boolean, default=False)
    pump_on_below: Mapped[float] = mapped_column(Float, default=35)
    pump_off_above: Mapped[float] = mapped_column(Float, default=65)
    max_runtime_seconds: Mapped[int] = mapped_column(Integer, default=600)
    registered_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=lambda: datetime.now(timezone.utc),
    )
    last_seen_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)


class DeviceCommand(Base):
    __tablename__ = "device_commands"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    device_id: Mapped[str] = mapped_column(String(50), index=True)
    command: Mapped[str] = mapped_column(String(30), nullable=False)
    duration_seconds: Mapped[int] = mapped_column(Integer, default=0)
    reason: Mapped[str | None] = mapped_column(String(255), nullable=True)
    status: Mapped[str] = mapped_column(String(30), default="pending", index=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=lambda: datetime.now(timezone.utc),
        index=True,
    )
    delivered_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)


class IrrigationEvent(Base):
    __tablename__ = "irrigation_events"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    device_id: Mapped[str] = mapped_column(String(50), index=True)
    event_type: Mapped[str] = mapped_column(String(30), nullable=False)
    reason: Mapped[str | None] = mapped_column(String(255), nullable=True)
    duration_seconds: Mapped[int | None] = mapped_column(Integer, nullable=True)
    sensor_moisture: Mapped[float | None] = mapped_column(Float, nullable=True)
    status: Mapped[str] = mapped_column(String(30), default="recorded")
    started_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=lambda: datetime.now(timezone.utc),
        index=True,
    )
    ended_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)


class MarketPrice(Base):
    __tablename__ = "market_prices"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    dataset_id: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("agricultural_datasets.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    market_name: Mapped[str] = mapped_column(String(160), nullable=False, index=True)
    district: Mapped[str] = mapped_column(String(120), nullable=False, index=True)
    crop: Mapped[str] = mapped_column(String(120), nullable=False, index=True)
    price: Mapped[float] = mapped_column(Float, nullable=False)
    unit: Mapped[str] = mapped_column(String(80), nullable=False)
    price_date: Mapped[datetime] = mapped_column(DateTime, nullable=False, index=True)
    source_organization: Mapped[str] = mapped_column(String(200), nullable=False)
    source_url: Mapped[str | None] = mapped_column(String(2048), nullable=True)
    reference_year: Mapped[int | None] = mapped_column(Integer, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=lambda: datetime.now(timezone.utc),
    )


class CommunityPost(Base):
    __tablename__ = "community_posts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    district: Mapped[str | None] = mapped_column(String(120), nullable=True, index=True)
    taluk: Mapped[str | None] = mapped_column(String(120), nullable=True)
    village: Mapped[str | None] = mapped_column(String(160), nullable=True)
    crop: Mapped[str | None] = mapped_column(String(120), nullable=True, index=True)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(String(30), default="published", index=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=lambda: datetime.now(timezone.utc),
        index=True,
    )
    updated_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)


class CommunityComment(Base):
    __tablename__ = "community_comments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    post_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("community_posts.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    user_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    content: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(String(30), default="published", index=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=lambda: datetime.now(timezone.utc),
        index=True,
    )


class CommunityReport(Base):
    __tablename__ = "community_reports"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    reporter_user_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    target_type: Mapped[str] = mapped_column(String(30), nullable=False)
    target_id: Mapped[int] = mapped_column(Integer, nullable=False)
    reason: Mapped[str] = mapped_column(String(500), nullable=False)
    status: Mapped[str] = mapped_column(String(30), default="open", index=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=lambda: datetime.now(timezone.utc),
        index=True,
    )


class Notification(Base):
    __tablename__ = "notifications"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    type: Mapped[str] = mapped_column(String(50), nullable=False)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    data_json: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_read: Mapped[bool] = mapped_column(Boolean, default=False, index=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=lambda: datetime.now(timezone.utc),
        index=True,
    )


class Prediction(Base):
    __tablename__ = "predictions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_email: Mapped[str | None] = mapped_column(String(255), nullable=True, index=True)
    district: Mapped[str] = mapped_column(String(120), index=True)
    taluk: Mapped[str | None] = mapped_column(String(120), nullable=True, index=True)
    village: Mapped[str | None] = mapped_column(String(160), nullable=True, index=True)
    crop: Mapped[str] = mapped_column(String(120), index=True)
    season: Mapped[str] = mapped_column(String(80), index=True)
    area: Mapped[float] = mapped_column(Float)
    rainfall: Mapped[float] = mapped_column(Float)
    normal_rainfall: Mapped[float] = mapped_column(Float, default=0)
    deviation: Mapped[float] = mapped_column(Float, default=0)
    prediction: Mapped[float] = mapped_column(Float)
    recommendation: Mapped[str] = mapped_column(Text)
    date: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc), index=True)

    __table_args__ = (
        Index("idx_district_crop_date", "district", "crop", "date"),
        Index("idx_date_desc", "date"),
    )


class SensorData(Base):
    __tablename__ = "sensor_data"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    temperature: Mapped[float] = mapped_column(Float)
    humidity: Mapped[float] = mapped_column(Float)
    soil_moisture: Mapped[float] = mapped_column(Float)
    soil_raw: Mapped[float | None] = mapped_column(Float, nullable=True)
    soil_ph: Mapped[float] = mapped_column(Float)
    rainfall: Mapped[float] = mapped_column(Float)
    nitrogen: Mapped[float | None] = mapped_column(Float, nullable=True)
    phosphorus: Mapped[float | None] = mapped_column(Float, nullable=True)
    potassium: Mapped[float | None] = mapped_column(Float, nullable=True)
    device_id: Mapped[str | None] = mapped_column(String(50), nullable=True)
    pump_status: Mapped[str] = mapped_column(String(20), default="OFF")
    esp32_status: Mapped[str] = mapped_column(String(30), default="online")
    timestamp: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc), index=True)

    __table_args__ = (
        Index("idx_timestamp_desc", "timestamp"),
    )


class SensorCalibration(Base):
    __tablename__ = "sensor_calibration"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    dry_value: Mapped[float] = mapped_column(Float, default=3500)
    wet_value: Mapped[float] = mapped_column(Float, default=1200)
    pump_on_below: Mapped[float] = mapped_column(Float, default=35)
    pump_off_above: Mapped[float] = mapped_column(Float, default=65)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc), index=True)


class Weather(Base):
    __tablename__ = "weather"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    district: Mapped[str] = mapped_column(String(120), index=True)
    temperature: Mapped[float] = mapped_column(Float)
    humidity: Mapped[float] = mapped_column(Float)
    wind: Mapped[float] = mapped_column(Float)
    rainfall: Mapped[float] = mapped_column(Float)
    forecast: Mapped[str] = mapped_column(Text)
    fetched_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc), index=True)

    __table_args__ = (
        Index("idx_district_fetched", "district", "fetched_at"),
    )
