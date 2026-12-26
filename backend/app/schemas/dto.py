from datetime import datetime
from typing import Literal

from pydantic import BaseModel, EmailStr, Field


class UserCreate(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    phone: str | None = None
    district: str | None = None
    taluk: str | None = None
    email: EmailStr
    password: str = Field(min_length=6)
    language: str = "en"
    role: Literal["farmer", "officer", "researcher", "student"] = "farmer"


class UserLogin(BaseModel):
    email: EmailStr
    password: str
    role: Literal["farmer", "officer", "researcher", "student", "admin"] | None = None


class UserOut(BaseModel):
    id: int
    name: str
    email: EmailStr
    role: str
    district: str | None = None
    taluk: str | None = None
    village: str | None = None
    state: str = "Tamil Nadu"
    phone: str | None = None
    language: str = "en"
    account_status: str = "active"
    profile_picture: str | None = None
    last_login_at: datetime | None = None
    last_activity_at: datetime | None = None
    device_id: str | None = None
    created_at: datetime

    class Config:
        from_attributes = True


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    id: int
    email: EmailStr
    role: str
    name: str
    district: str | None = None
    taluk: str | None = None
    profile_picture: str | None = None


class GoogleCredential(BaseModel):
    credential: str = Field(min_length=1)


class ProfileUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=120)
    phone: str | None = Field(default=None, max_length=30)
    district: str | None = Field(default=None, max_length=120)
    taluk: str | None = Field(default=None, max_length=120)
    village: str | None = Field(default=None, max_length=160)
    language: str | None = Field(default=None, max_length=20)
    profile_picture: str | None = Field(default=None, max_length=2048)


class PasswordResetRequest(BaseModel):
    email: EmailStr


class PasswordResetConfirm(BaseModel):
    token: str = Field(min_length=1)
    password: str = Field(min_length=8)


class AgriculturalDatasetOut(BaseModel):
    id: int
    dataset_name: str
    source_organization: str
    source_url: str | None = None
    reference_year: int | None = None
    geographic_level: str
    dataset_type: str
    dataset_version: str
    import_date: datetime | None = None
    record_count: int
    status: str
    validation_status: str
    checksum: str | None = None
    license_information: str | None = None
    description: str | None = None
    file_format: str | None = None
    update_frequency: str | None = None
    methodology: str | None = None
    is_verified: bool
    active: bool
    last_update: datetime | None = None

    class Config:
        from_attributes = True


class DatasetImportOut(BaseModel):
    id: int
    dataset_id: int | None = None
    file_name: str
    checksum: str
    import_type: str
    status: str
    record_count: int
    accepted_count: int
    rejected_count: int
    validation_summary: str | None = None
    error_message: str | None = None
    started_at: datetime
    completed_at: datetime | None = None

    class Config:
        from_attributes = True


class DatasetPreviewOut(BaseModel):
    file_name: str
    checksum: str
    dataset_type: str
    columns: list[str]
    normalized_columns: list[str]
    preview_rows: list[dict[str, object]]
    record_count: int
    duplicate_rows: int
    rejected_rows: int
    errors: list[dict[str, object]]
    required_columns: list[str]
    missing_required_columns: list[str]


class CensusVillageOut(BaseModel):
    district: str
    taluk: str | None = None
    village: str
    census_village_code: str | None = None
    households: int | None = None
    total_population: int | None = None
    male_population: int | None = None
    female_population: int | None = None
    literacy: int | None = None
    total_workers: int | None = None
    main_workers: int | None = None
    marginal_workers: int | None = None
    main_cultivators: int | None = None
    agricultural_labourers: int | None = None
    rural_urban: str | None = None
    reference_year: int
    source: str
    source_url: str | None = None


class AgriculturalStatisticOut(BaseModel):
    district: str
    taluk: str | None = None
    village: str | None = None
    crop: str | None = None
    season: str | None = None
    variable_name: str
    normalized_variable_name: str
    value: float
    unit: str
    value_type: str
    reference_year: int | None = None
    source: str
    source_url: str | None = None
    dataset_version: str


class CropStatisticOut(BaseModel):
    district: str
    taluk: str | None = None
    village: str | None = None
    crop: str
    season: str | None = None
    area: float | None = None
    production: float | None = None
    yield_value: float | None = None
    unit: str | None = None
    irrigation_available: bool | None = None
    reference_year: int | None = None
    source: str
    source_url: str | None = None
    dataset_version: str


class RegionalSoilOut(BaseModel):
    district: str
    taluk: str | None = None
    village: str | None = None
    soil_type: str | None = None
    soil_ph: float | None = None
    electrical_conductivity: float | None = None
    organic_carbon: float | None = None
    nitrogen: float | None = None
    phosphorus: float | None = None
    potassium: float | None = None
    soil_texture: str | None = None
    drainage: str | None = None
    irrigation_available: bool | None = None
    measurement_type: str
    reference_year: int | None = None
    geographic_resolution: str
    source: str
    source_url: str | None = None
    dataset_version: str


class CropRecommendationRequest(BaseModel):
    district: str = Field(min_length=1, max_length=120)
    taluk: str | None = Field(default=None, max_length=120)
    village: str | None = Field(default=None, max_length=160)
    crop: str | None = Field(default=None, max_length=120)
    season: str | None = Field(default=None, max_length=80)
    soil_ph: float | None = Field(default=None, ge=0, le=14)
    nitrogen: float | None = Field(default=None, ge=0)
    phosphorus: float | None = Field(default=None, ge=0)
    potassium: float | None = Field(default=None, ge=0)
    soil_moisture: float | None = Field(default=None, ge=0, le=100)
    temperature: float | None = Field(default=None, ge=-20, le=60)
    humidity: float | None = Field(default=None, ge=0, le=100)
    rainfall: float | None = Field(default=None, ge=0)
    irrigation_available: bool | None = None


class CropRecommendationResponse(BaseModel):
    status: str
    engine_type: str
    data_status: str
    district: str
    taluk: str | None = None
    village: str | None = None
    recommendations: list[dict[str, object]]
    sources: list[dict[str, object]]
    disclaimer: str


class DiseasePredictionOut(BaseModel):
    id: int
    crop: str
    disease_name: str
    confidence: float
    status: str
    severity: str | None = None
    symptoms: str | None = None
    causes: str | None = None
    treatment: str | None = None
    prevention: str | None = None
    model_name: str
    model_version: str
    created_at: datetime

    class Config:
        from_attributes = True


class DiseaseModelStatus(BaseModel):
    model_configured: bool
    model_path_configured: bool
    labels_path_configured: bool
    model_version: str
    status: str
    message: str


class AdvisoryRequest(BaseModel):
    district: str = Field(min_length=1, max_length=120)
    taluk: str | None = Field(default=None, max_length=120)
    village: str | None = Field(default=None, max_length=160)
    crop: str = Field(min_length=1, max_length=120)
    season: str | None = Field(default=None, max_length=80)
    growth_stage: str | None = Field(default=None, max_length=80)
    soil_ph: float | None = Field(default=None, ge=0, le=14)
    nitrogen: float | None = Field(default=None, ge=0)
    phosphorus: float | None = Field(default=None, ge=0)
    potassium: float | None = Field(default=None, ge=0)
    soil_moisture: float | None = Field(default=None, ge=0, le=100)
    temperature: float | None = Field(default=None, ge=-20, le=60)
    humidity: float | None = Field(default=None, ge=0, le=100)
    rainfall: float | None = Field(default=None, ge=0)
    irrigation_available: bool | None = None


class AdvisoryResponse(BaseModel):
    engine_type: str
    data_status: str
    district: str
    crop: str
    recommendations: list[dict[str, object]]
    alerts: list[dict[str, object]]
    sources: list[dict[str, object]]
    disclaimer: str


class IoTDeviceRegister(BaseModel):
    device_id: str = Field(min_length=2, max_length=50)
    name: str | None = Field(default=None, max_length=120)
    auto_irrigation: bool = False
    pump_on_below: float = Field(default=35, ge=0, le=100)
    pump_off_above: float = Field(default=65, ge=0, le=100)
    max_runtime_seconds: int = Field(default=600, ge=1, le=3600)


class IoTDeviceOut(BaseModel):
    id: int
    device_id: str
    name: str | None = None
    status: str
    auto_irrigation: bool
    pump_on_below: float
    pump_off_above: float
    max_runtime_seconds: int
    registered_at: datetime
    last_seen_at: datetime | None = None

    class Config:
        from_attributes = True


class IoTDeviceRegisterResponse(BaseModel):
    device: IoTDeviceOut
    api_key: str
    warning: str


class IoTDeviceUpdate(BaseModel):
    name: str | None = Field(default=None, max_length=120)
    auto_irrigation: bool | None = None
    pump_on_below: float | None = Field(default=None, ge=0, le=100)
    pump_off_above: float | None = Field(default=None, ge=0, le=100)
    max_runtime_seconds: int | None = Field(default=None, ge=1, le=3600)


class PumpControlRequest(BaseModel):
    device_id: str = Field(min_length=2, max_length=50)
    command: Literal["ON", "OFF", "STOP"]
    duration_seconds: int = Field(default=0, ge=0, le=3600)
    reason: str | None = Field(default=None, max_length=255)


class DeviceCommandOut(BaseModel):
    id: int
    device_id: str
    command: str
    duration_seconds: int
    reason: str | None = None
    status: str
    created_at: datetime
    delivered_at: datetime | None = None
    completed_at: datetime | None = None

    class Config:
        from_attributes = True


class AdminUserUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=120)
    phone: str | None = Field(default=None, max_length=30)
    state: str | None = Field(default=None, max_length=120)
    district: str | None = Field(default=None, max_length=120)
    taluk: str | None = Field(default=None, max_length=120)
    village: str | None = Field(default=None, max_length=160)
    language: str | None = Field(default=None, max_length=20)
    role: Literal["farmer", "officer", "researcher", "admin"] | None = None
    account_status: Literal["active", "suspended"] | None = None
    device_id: str | None = Field(default=None, max_length=50)


class AdminUserOut(BaseModel):
    id: int
    name: str
    email: EmailStr
    phone: str | None = None
    profile_picture: str | None = None
    login_type: str
    oauth_provider: str | None = None
    created_at: datetime
    last_login_at: datetime | None = None
    last_activity_at: datetime | None = None
    role: str
    state: str
    district: str | None = None
    taluk: str | None = None
    village: str | None = None
    language: str
    account_status: str
    device_id: str | None = None


class AdminUserPage(BaseModel):
    items: list[AdminUserOut]
    total: int
    page: int
    page_size: int
    pages: int


class AdminAnalytics(BaseModel):
    total_users: int
    active_users: int
    suspended_users: int
    newly_registered_30_days: int
    recently_active_15_minutes: int
    role_counts: dict[str, int]
    account_status_counts: dict[str, int]
    login_type_counts: dict[str, int]
    district_counts: list[dict[str, int | str]]
    village_counts: list[dict[str, int | str]]
    registration_trends: list[dict[str, int | str]]


class PredictionRequest(BaseModel):
    district: str
    taluk: str | None = None
    village: str | None = None
    crop: str
    season: str
    area: float = Field(gt=0)
    actual_rainfall: float = Field(ge=0)
    normal_rainfall: float = Field(ge=0)
    deviation: float


class Recommendation(BaseModel):
    fertilizer: str
    irrigation: str
    sowing_period: str
    harvest_period: str
    alert: str


class PredictionResponse(BaseModel):
    predicted_yield: float
    unit: str = "tons/hectare"
    recommendation: Recommendation
    model_status: str
    location_note: str
    location: dict[str, str | None]


class SensorIn(BaseModel):
    temperature: float
    humidity: float
    soil_moisture: float
    soil_raw: float | None = None
    soil_ph: float | None = 0.0
    rainfall: float | None = 0.0
    nitrogen: float | None = None
    phosphorus: float | None = None
    potassium: float | None = None
    device_id: str | None = None
    pump_status: str = "OFF"
    esp32_status: str | None = "online"


class SensorOut(SensorIn):
    id: int
    timestamp: datetime

    class Config:
        from_attributes = True


class SensorCalibrationIn(BaseModel):
    dry_value: float = Field(ge=0)
    wet_value: float = Field(ge=0)
    pump_on_below: float = Field(ge=0, le=100)
    pump_off_above: float = Field(ge=0, le=100)


class SensorCalibrationOut(SensorCalibrationIn):
    id: int
    updated_at: datetime

    class Config:
        from_attributes = True


class WeatherOut(BaseModel):
    district: str
    temperature: float
    humidity: float
    wind_speed: float | None = None
    wind: float | None = None
    rainfall: float
    condition: str | None = None
    alert: str | None = None
    location_used: str | None = None
    location_level: str | None = None
    location_note: str | None = None
    latitude: float | None = None
    longitude: float | None = None
    last_updated: str | None = None
    forecast: list[dict]
    source: str | None = None
    message: str | None = None
    error_reason: str | None = None
