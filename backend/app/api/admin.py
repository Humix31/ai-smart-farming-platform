import csv
import io
import json
import logging
from datetime import date, datetime, timedelta, timezone
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import StreamingResponse
from sqlalchemy import func, or_
from sqlalchemy.orm import Session

from app.api.auth import require_admin
from app.core.roles import normalize_role
from app.db.session import get_db
from app.models.tables import (
    AuditLog,
    OAuthAccount,
    Prediction,
    SensorData,
    User,
    UserActivity,
)
from app.schemas.dto import AdminAnalytics, AdminUserOut, AdminUserPage, AdminUserUpdate

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/admin", tags=["admin"])

ROLE_VALUES = {"farmer", "officer", "researcher", "admin"}
STATUS_VALUES = {"active", "suspended"}


def _oauth_provider(db: Session, user_id: int) -> str | None:
    account = (
        db.query(OAuthAccount)
        .filter(OAuthAccount.user_id == user_id)
        .order_by(OAuthAccount.created_at.asc())
        .first()
    )
    return account.provider if account else None


def _admin_user_out(db: Session, user: User) -> AdminUserOut:
    provider = _oauth_provider(db, user.id)
    return AdminUserOut(
        id=user.id,
        name=user.name,
        email=user.email,
        phone=user.phone,
        profile_picture=user.profile_picture,
        login_type="google" if provider else "password",
        oauth_provider=provider,
        created_at=user.created_at,
        last_login_at=user.last_login_at,
        last_activity_at=user.last_activity_at,
        role=normalize_role(user.role),
        state=user.state or "Tamil Nadu",
        district=user.district,
        taluk=user.taluk,
        village=user.village,
        language=user.language or "en",
        account_status=(user.account_status or "active").lower(),
        device_id=user.device_id,
    )


def _apply_filters(
    query,
    *,
    search: str | None,
    district: str | None,
    taluk: str | None,
    village: str | None,
    role: str | None,
    account_status: str | None,
    from_date: date | None,
    to_date: date | None,
):
    if search:
        term = f"%{search.strip()}%"
        query = query.filter(
            or_(
                User.name.ilike(term),
                User.email.ilike(term),
                User.phone.ilike(term),
            )
        )
    if district:
        query = query.filter(func.lower(User.district) == district.strip().lower())
    if taluk:
        query = query.filter(func.lower(User.taluk) == taluk.strip().lower())
    if village:
        query = query.filter(func.lower(User.village) == village.strip().lower())
    if role:
        normalized = normalize_role(role)
        if normalized not in ROLE_VALUES:
            raise HTTPException(status_code=422, detail="Invalid role filter.")
        if normalized == "researcher":
            query = query.filter(
                or_(
                    func.lower(User.role) == "researcher",
                    func.lower(User.role) == "student",
                )
            )
        else:
            query = query.filter(func.lower(User.role) == normalized)
    if account_status:
        normalized_status = account_status.strip().lower()
        if normalized_status not in STATUS_VALUES:
            raise HTTPException(status_code=422, detail="Invalid account status filter.")
        query = query.filter(func.lower(User.account_status) == normalized_status)
    if from_date:
        query = query.filter(User.created_at >= datetime.combine(from_date, datetime.min.time()))
    if to_date:
        query = query.filter(
            User.created_at
            < datetime.combine(to_date + timedelta(days=1), datetime.min.time())
        )
    return query


@router.get("/analytics", response_model=AdminAnalytics)
def admin_analytics(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin),
):
    del current_user
    now = datetime.now(timezone.utc)
    active_cutoff = now - timedelta(minutes=15)
    new_cutoff = now - timedelta(days=30)

    total_users = db.query(func.count(User.id)).scalar() or 0
    active_users = (
        db.query(func.count(User.id))
        .filter(func.lower(User.account_status) == "active")
        .scalar()
        or 0
    )
    suspended_users = (
        db.query(func.count(User.id))
        .filter(func.lower(User.account_status) == "suspended")
        .scalar()
        or 0
    )
    newly_registered = (
        db.query(func.count(User.id))
        .filter(User.created_at >= new_cutoff)
        .scalar()
        or 0
    )
    recently_active = (
        db.query(func.count(User.id))
        .filter(User.last_activity_at >= active_cutoff)
        .scalar()
        or 0
    )

    role_counts = {role: 0 for role in ("farmer", "officer", "researcher", "admin")}
    for raw_role, count in db.query(User.role, func.count(User.id)).group_by(User.role):
        role_counts[normalize_role(raw_role)] = role_counts.get(
            normalize_role(raw_role), 0
        ) + count

    status_counts = {"active": active_users, "suspended": suspended_users}
    google_user_ids = {
        row[0]
        for row in db.query(OAuthAccount.user_id).distinct().all()
    }
    login_type_counts = {
        "google": len(google_user_ids),
        "password": max(total_users - len(google_user_ids), 0),
    }

    district_counts = [
        {"district": district, "count": count}
        for district, count in (
            db.query(User.district, func.count(User.id))
            .filter(User.district.is_not(None), User.district != "")
            .group_by(User.district)
            .order_by(func.count(User.id).desc())
            .limit(12)
            .all()
        )
    ]

    village_counts = [
        {"district": district, "village": village, "count": count}
        for district, village, count in (
            db.query(User.district, User.village, func.count(User.id))
            .filter(User.village.is_not(None), User.village != "")
            .group_by(User.district, User.village)
            .order_by(func.count(User.id).desc())
            .limit(12)
            .all()
        )
    ]

    registration_dates = [
        created_at
        for (created_at,) in db.query(User.created_at).order_by(User.created_at.asc()).all()
    ]
    monthly_counts: dict[str, int] = {}
    for created_at in registration_dates:
        if created_at:
            monthly_counts[created_at.strftime("%Y-%m")] = (
                monthly_counts.get(created_at.strftime("%Y-%m"), 0) + 1
            )
    registration_trends = [
        {"month": month, "count": count}
        for month, count in sorted(monthly_counts.items())
    ]

    return AdminAnalytics(
        total_users=total_users,
        active_users=active_users,
        suspended_users=suspended_users,
        newly_registered_30_days=newly_registered,
        recently_active_15_minutes=recently_active,
        role_counts=role_counts,
        account_status_counts=status_counts,
        login_type_counts=login_type_counts,
        district_counts=district_counts,
        village_counts=village_counts,
        registration_trends=registration_trends,
    )


@router.get("/users", response_model=AdminUserPage)
def list_admin_users(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=25, ge=1, le=100),
    search: str | None = Query(default=None, max_length=120),
    district: str | None = Query(default=None, max_length=120),
    taluk: str | None = Query(default=None, max_length=120),
    village: str | None = Query(default=None, max_length=160),
    role: str | None = Query(default=None, max_length=30),
    account_status: str | None = Query(default=None, max_length=20),
    from_date: date | None = Query(default=None),
    to_date: date | None = Query(default=None),
    sort_by: Literal["created_at", "last_activity_at", "name", "email"] = "created_at",
    sort_direction: Literal["asc", "desc"] = "desc",
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin),
):
    del current_user
    if from_date and to_date and from_date > to_date:
        raise HTTPException(status_code=422, detail="from_date cannot be after to_date.")

    query = _apply_filters(
        db.query(User),
        search=search,
        district=district,
        taluk=taluk,
        village=village,
        role=role,
        account_status=account_status,
        from_date=from_date,
        to_date=to_date,
    )
    total = query.order_by(None).count()
    sort_column = getattr(User, sort_by)
    query = query.order_by(
        sort_column.asc() if sort_direction == "asc" else sort_column.desc()
    )
    items = query.offset((page - 1) * page_size).limit(page_size).all()

    return AdminUserPage(
        items=[_admin_user_out(db, user) for user in items],
        total=total,
        page=page,
        page_size=page_size,
        pages=(total + page_size - 1) // page_size,
    )


@router.get("/users/export")
def export_admin_users(
    search: str | None = Query(default=None, max_length=120),
    district: str | None = Query(default=None, max_length=120),
    taluk: str | None = Query(default=None, max_length=120),
    village: str | None = Query(default=None, max_length=160),
    role: str | None = Query(default=None, max_length=30),
    account_status: str | None = Query(default=None, max_length=20),
    from_date: date | None = Query(default=None),
    to_date: date | None = Query(default=None),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin),
):
    del current_user
    query = _apply_filters(
        db.query(User),
        search=search,
        district=district,
        taluk=taluk,
        village=village,
        role=role,
        account_status=account_status,
        from_date=from_date,
        to_date=to_date,
    )
    users = query.order_by(User.created_at.desc()).all()

    output = io.StringIO(newline="")
    writer = csv.writer(output)
    writer.writerow(
        [
            "ID",
            "Name",
            "Email",
            "Phone",
            "Login Type",
            "Role",
            "Status",
            "State",
            "District",
            "Taluk",
            "Village",
            "Language",
            "Created At",
            "Last Login",
            "Last Activity",
        ]
    )
    for user in users:
        item = _admin_user_out(db, user)
        writer.writerow(
            [
                item.id,
                item.name,
                item.email,
                item.phone or "",
                item.login_type,
                item.role,
                item.account_status,
                item.state,
                item.district or "",
                item.taluk or "",
                item.village or "",
                item.language,
                item.created_at.isoformat(),
                item.last_login_at.isoformat() if item.last_login_at else "",
                item.last_activity_at.isoformat() if item.last_activity_at else "",
            ]
        )

    output.seek(0)
    return StreamingResponse(
        iter([output.getvalue()]),
        media_type="text/csv",
        headers={
            "Content-Disposition": 'attachment; filename="your-farm-ai-users.csv"',
        },
    )


@router.get("/users/{user_id}")
def get_admin_user(
    user_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin),
):
    del current_user
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found.")

    oauth_accounts = (
        db.query(OAuthAccount)
        .filter(OAuthAccount.user_id == user.id)
        .order_by(OAuthAccount.created_at.desc())
        .all()
    )
    predictions = (
        db.query(Prediction)
        .filter(Prediction.user_email == user.email)
        .order_by(Prediction.date.desc())
        .limit(25)
        .all()
    )

    sensor_query = db.query(SensorData).filter(SensorData.user_id == user.id)
    if user.device_id:
        sensor_query = db.query(SensorData).filter(
            or_(SensorData.user_id == user.id, SensorData.device_id == user.device_id)
        )
    sensors = sensor_query.order_by(SensorData.timestamp.desc()).limit(50).all()

    activities = (
        db.query(UserActivity)
        .filter(UserActivity.user_id == user.id)
        .order_by(UserActivity.occurred_at.desc())
        .limit(50)
        .all()
    )
    audit_logs = (
        db.query(AuditLog)
        .filter(AuditLog.target_user_id == user.id)
        .order_by(AuditLog.created_at.desc())
        .limit(50)
        .all()
    )

    return {
        "user": _admin_user_out(db, user),
        "oauth_accounts": [
            {
                "provider": account.provider,
                "email": account.email,
                "created_at": account.created_at,
                "updated_at": account.updated_at,
            }
            for account in oauth_accounts
        ],
        "prediction_history": [
            {
                "id": row.id,
                "district": row.district,
                "taluk": row.taluk,
                "village": row.village,
                "crop": row.crop,
                "season": row.season,
                "area": row.area,
                "prediction": row.prediction,
                "date": row.date,
            }
            for row in predictions
        ],
        "sensor_history": [
            {
                "id": row.id,
                "temperature": row.temperature,
                "humidity": row.humidity,
                "soil_moisture": row.soil_moisture,
                "soil_ph": row.soil_ph,
                "rainfall": row.rainfall,
                "nitrogen": row.nitrogen,
                "phosphorus": row.phosphorus,
                "potassium": row.potassium,
                "pump_status": row.pump_status,
                "device_id": row.device_id,
                "timestamp": row.timestamp,
            }
            for row in sensors
        ],
        "activities": [
            {
                "id": row.id,
                "event_type": row.event_type,
                "details": row.details,
                "occurred_at": row.occurred_at,
            }
            for row in activities
        ],
        "audit_logs": [
            {
                "id": row.id,
                "actor_user_id": row.actor_user_id,
                "action": row.action,
                "details": row.details,
                "created_at": row.created_at,
            }
            for row in audit_logs
        ],
    }


@router.patch("/users/{user_id}", response_model=AdminUserOut)
def update_admin_user(
    user_id: int,
    payload: AdminUserUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin),
):
    if not payload.model_fields_set:
        raise HTTPException(status_code=400, detail="No fields were provided.")

    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found.")

    changes: dict[str, object] = {}
    for field in payload.model_fields_set:
        value = getattr(payload, field)
        if value is None and field in {
            "name",
            "state",
            "language",
            "role",
            "account_status",
        }:
            raise HTTPException(
                status_code=422,
                detail=f"{field} cannot be null.",
            )
        if field == "role":
            value = normalize_role(value)
            if value not in ROLE_VALUES:
                raise HTTPException(status_code=422, detail="Invalid role.")
        if field == "account_status":
            value = str(value).strip().lower()
            if value not in STATUS_VALUES:
                raise HTTPException(status_code=422, detail="Invalid account status.")

        if field == "device_id" and value:
            duplicate = (
                db.query(User)
                .filter(User.device_id == value, User.id != user.id)
                .first()
            )
            if duplicate:
                raise HTTPException(
                    status_code=409,
                    detail="This device ID is assigned to another user.",
                )

        if value is not None and isinstance(value, str):
            value = value.strip()
        if getattr(user, field) != value:
            changes[field] = value
            setattr(user, field, value)

    if not changes:
        return _admin_user_out(db, user)

    if user.id == current_user.id:
        if "role" in changes and changes["role"] != "admin":
            raise HTTPException(status_code=400, detail="You cannot remove your own admin role.")
        if "account_status" in changes and changes["account_status"] != "active":
            raise HTTPException(status_code=400, detail="You cannot suspend your own account.")

    db.add(user)
    db.add(
        AuditLog(
            actor_user_id=current_user.id,
            target_user_id=user.id,
            action="user_updated",
            details=json.dumps(changes, default=str),
        )
    )
    db.add(
        UserActivity(
            user_id=user.id,
            event_type="admin_update",
            details=f"Updated by admin {current_user.email}",
        )
    )
    db.commit()
    db.refresh(user)
    return _admin_user_out(db, user)
