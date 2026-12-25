from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.api.auth import get_current_user
from app.db.session import get_db
from app.models.tables import (
    CommunityComment,
    CommunityPost,
    CommunityReport,
    Notification,
    User,
)

router = APIRouter(prefix="/community", tags=["community"])


class PostCreate(BaseModel):
    district: str | None = Field(default=None, max_length=120)
    taluk: str | None = Field(default=None, max_length=120)
    village: str | None = Field(default=None, max_length=160)
    crop: str | None = Field(default=None, max_length=120)
    title: str = Field(min_length=3, max_length=200)
    content: str = Field(min_length=3, max_length=5000)


class CommentCreate(BaseModel):
    content: str = Field(min_length=2, max_length=2000)


class ReportCreate(BaseModel):
    target_type: str = Field(pattern="^(post|comment)$")
    target_id: int = Field(gt=0)
    reason: str = Field(min_length=3, max_length=500)


@router.get("/posts")
def posts(
    district: str | None = Query(default=None, max_length=120),
    crop: str | None = Query(default=None, max_length=120),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=25, ge=1, le=100),
    db: Session = Depends(get_db),
):
    query = db.query(CommunityPost).filter(CommunityPost.status == "published")
    if district:
        query = query.filter(func.lower(CommunityPost.district) == district.strip().lower())
    if crop:
        query = query.filter(func.lower(CommunityPost.crop) == crop.strip().lower())
    total = query.count()
    rows = (
        query.order_by(CommunityPost.created_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )
    return {
        "items": [
            {
                "id": row.id,
                "user_id": row.user_id,
                "district": row.district,
                "taluk": row.taluk,
                "village": row.village,
                "crop": row.crop,
                "title": row.title,
                "content": row.content,
                "created_at": row.created_at,
            }
            for row in rows
        ],
        "total": total,
        "page": page,
        "page_size": page_size,
    }


@router.post("/posts")
def create_post(
    payload: PostCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    row = CommunityPost(
        user_id=current_user.id,
        district=payload.district,
        taluk=payload.taluk,
        village=payload.village,
        crop=payload.crop,
        title=payload.title.strip(),
        content=payload.content.strip(),
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return {"id": row.id, "title": row.title, "created_at": row.created_at}


@router.get("/posts/{post_id}/comments")
def comments(post_id: int, db: Session = Depends(get_db)):
    post = db.query(CommunityPost).filter(CommunityPost.id == post_id).first()
    if not post:
        raise HTTPException(status_code=404, detail="Post not found.")
    rows = (
        db.query(CommunityComment)
        .filter(
            CommunityComment.post_id == post_id,
            CommunityComment.status == "published",
        )
        .order_by(CommunityComment.created_at.asc())
        .all()
    )
    return [
        {
            "id": row.id,
            "user_id": row.user_id,
            "content": row.content,
            "created_at": row.created_at,
        }
        for row in rows
    ]


@router.post("/posts/{post_id}/comments")
def create_comment(
    post_id: int,
    payload: CommentCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    post = db.query(CommunityPost).filter(CommunityPost.id == post_id).first()
    if not post:
        raise HTTPException(status_code=404, detail="Post not found.")
    row = CommunityComment(
        post_id=post_id,
        user_id=current_user.id,
        content=payload.content.strip(),
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return {"id": row.id, "created_at": row.created_at}


@router.post("/report")
def report_content(
    payload: ReportCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    row = CommunityReport(
        reporter_user_id=current_user.id,
        target_type=payload.target_type,
        target_id=payload.target_id,
        reason=payload.reason.strip(),
    )
    db.add(row)
    db.commit()
    return {"status": "reported"}


@router.get("/notifications")
def notifications(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    rows = (
        db.query(Notification)
        .filter(Notification.user_id == current_user.id)
        .order_by(Notification.created_at.desc())
        .limit(100)
        .all()
    )
    return [
        {
            "id": row.id,
            "type": row.type,
            "title": row.title,
            "message": row.message,
            "data_json": row.data_json,
            "is_read": row.is_read,
            "created_at": row.created_at,
        }
        for row in rows
    ]


@router.post("/notifications/{notification_id}/read")
def mark_notification_read(
    notification_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    row = (
        db.query(Notification)
        .filter(
            Notification.id == notification_id,
            Notification.user_id == current_user.id,
        )
        .first()
    )
    if not row:
        raise HTTPException(status_code=404, detail="Notification not found.")
    row.is_read = True
    db.add(row)
    db.commit()
    return {"status": "read"}
