import logging
import secrets
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from google.auth.exceptions import GoogleAuthError
from google.auth.transport.requests import Request
from google.oauth2 import id_token
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.roles import is_admin_role, normalize_role
from app.core.security import (
    create_access_token,
    create_password_reset_token,
    decode_access_token,
    decode_password_reset_token,
    hash_password,
    verify_password,
)
from app.db.session import get_db
from app.models.tables import OAuthAccount, User, UserActivity
from app.schemas.dto import (
    GoogleCredential,
    PasswordResetConfirm,
    PasswordResetRequest,
    ProfileUpdate,
    TokenResponse,
    UserCreate,
    UserLogin,
    UserOut,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/auth", tags=["auth"])
security = HTTPBearer(auto_error=False)


def token_response(user: User) -> TokenResponse:
    role = normalize_role(user.role)
    token = create_access_token(user.email, role)
    return TokenResponse(
        access_token=token,
        id=user.id,
        email=user.email,
        role=role,
        name=user.name,
        district=user.district,
        taluk=user.taluk,
        profile_picture=user.profile_picture,
    )

def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(security),
    db: Session = Depends(get_db),
) -> User:
    if credentials is None:
        raise HTTPException(status_code=401, detail="Authentication required.")
    try:
        claims = decode_access_token(credentials.credentials)
    except ValueError:
        raise HTTPException(status_code=401, detail="Invalid or expired login. Please login again.")
    email = str(claims.get("sub") or "").lower().strip()
    user = db.query(User).filter(User.email == email).first() if email else None
    if not user:
        raise HTTPException(
            status_code=401,
            detail="Your sign-in session is no longer valid. Please sign in again.",
        )
    if (user.account_status or "active").lower() != "active":
        raise HTTPException(status_code=403, detail="This account is suspended.")

    user.last_activity_at = datetime.now(timezone.utc)
    db.add(user)
    db.commit()
    return user


def require_admin(current_user: User = Depends(get_current_user)) -> User:
    if not is_admin_role(current_user.role):
        raise HTTPException(status_code=403, detail="Administrator access required.")
    return current_user


def record_user_activity(
    db: Session,
    user: User,
    event_type: str,
    details: str | None = None,
) -> None:
    db.add(
        UserActivity(
            user_id=user.id,
            event_type=event_type,
            details=details,
        )
    )


@router.post("/register", response_model=TokenResponse)
def register(payload: UserCreate, db: Session = Depends(get_db)):
    """
    Register a new user (farmer, officer, or admin).
    """
    try:
        name = payload.name.strip()
        email = payload.email.lower().strip()
        role = normalize_role(payload.role)
        phone = payload.phone.strip() if payload.phone and payload.phone.strip() else None

        if len(name) < 2:
            raise HTTPException(status_code=400, detail="Name is required")

        if len(payload.password.strip()) < 6:
            raise HTTPException(status_code=400, detail="Password must be at least 6 characters")

        if role not in {"farmer", "officer", "researcher"}:
            raise HTTPException(status_code=400, detail="Role is required")

        existing = db.query(User).filter(User.email == email).first()
        if existing:
            logger.warning("Registration attempt with existing email: %s", email)
            raise HTTPException(status_code=409, detail="Email already registered")

        user = User(
            name=name,
            phone=phone,
            email=email,
            district=(payload.district.strip() if payload.district and payload.district.strip() else None),
            taluk=(payload.taluk.strip() if payload.taluk and payload.taluk.strip() else None),
            state="Tamil Nadu",
            language=payload.language,
            role=role,
            hashed_password=hash_password(payload.password),
        )
        db.add(user)
        db.flush()
        record_user_activity(db, user, "registered", "Email/password registration")
        db.commit()
        db.refresh(user)

        logger.info("New user registered: %s (%s)", user.email, user.role)

        return token_response(user)

    except HTTPException:
        raise
    except IntegrityError as e:
        db.rollback()
        message = str(e.orig).lower() if getattr(e, "orig", None) else str(e).lower()
        if "users.email" in message or "email" in message:
            raise HTTPException(status_code=409, detail="Email already registered")
        logger.exception("Registration integrity error")
        raise HTTPException(status_code=400, detail="Registration details could not be saved. Please check the form and try again.")
    except Exception as e:
        db.rollback()
        logger.exception("Registration error")
        raise HTTPException(status_code=500, detail=f"Registration failed: {str(e)}")


@router.post("/login", response_model=TokenResponse)
def login(payload: UserLogin, db: Session = Depends(get_db)):
    """
    Login with email, password, and optional selected role.
    """
    try:
        email = payload.email.lower().strip()
        user = db.query(User).filter(User.email == email).first()

        if not user:
            logger.warning("Login attempt for missing account: %s", email)
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Account not found. Please register first.")

        if (user.account_status or "active").lower() != "active":
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="This account is suspended.",
            )

        if not verify_password(payload.password, user.hashed_password):
            logger.warning("Incorrect password for %s", email)
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Incorrect password.")

        stored_role = normalize_role(user.role)
        requested_role = normalize_role(payload.role)
        if requested_role and stored_role != requested_role:
            logger.warning("Role mismatch during login for %s", email)
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Selected role does not match this account.")

        user.last_login_at = datetime.now(timezone.utc)
        user.last_activity_at = datetime.now(timezone.utc)
        db.add(user)
        record_user_activity(db, user, "login", "Email/password login")
        db.commit()

        logger.info("User logged in: %s (%s)", user.email, user.role)

        return token_response(user)

    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        logger.exception("Login error")
        raise HTTPException(status_code=500, detail=f"Login failed: {str(e)}")


@router.post("/google", response_model=TokenResponse)
def google_login(payload: GoogleCredential, db: Session = Depends(get_db)):
    """
    Verify a Google Identity Services ID token and issue an application JWT.
    """
    settings = get_settings()
    client_id = settings.google_client_id.strip()
    if not client_id:
        logger.error("Google login requested but GOOGLE_CLIENT_ID is not configured")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Google login is not configured on this server.",
        )

    try:
        id_info = id_token.verify_oauth2_token(
            payload.credential,
            Request(),
            audience=client_id,
        )
    except (ValueError, GoogleAuthError) as exc:
        logger.warning("Invalid Google ID token: %s", exc)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Google login could not be verified.",
        ) from exc

    email_verified = id_info.get("email_verified")
    if email_verified is not True and str(email_verified).lower() != "true":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Google account email is not verified.",
        )

    provider_user_id = str(id_info.get("sub") or "").strip()
    email = str(id_info.get("email") or "").lower().strip()
    name = str(id_info.get("name") or "").strip()
    profile_picture = str(id_info.get("picture") or "").strip() or None

    if not provider_user_id or not email:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Google account did not provide a verified subject and email.",
        )

    try:
        oauth_account = (
            db.query(OAuthAccount)
            .filter(
                OAuthAccount.provider == "google",
                OAuthAccount.provider_user_id == provider_user_id,
            )
            .first()
        )

        if oauth_account:
            user = db.query(User).filter(User.id == oauth_account.user_id).first()
            if not user:
                logger.error("Google OAuth account %s has no linked user", provider_user_id)
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Google account linkage is invalid. Please contact support.",
                )
        else:
            user = db.query(User).filter(User.email == email).first()
            if not user:
                user = User(
                    name=name or email.split("@", 1)[0],
                    email=email,
                    role="farmer",
                    language="en",
                    hashed_password=hash_password(secrets.token_urlsafe(32)),
                    profile_picture=profile_picture,
                )
                db.add(user)
                db.flush()

            oauth_account = OAuthAccount(
                user_id=user.id,
                provider="google",
                provider_user_id=provider_user_id,
                email=email,
                name=name or None,
                profile_picture=profile_picture,
            )
            db.add(oauth_account)

        if (user.account_status or "active").lower() != "active":
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="This account is suspended.",
            )

        oauth_account.email = email
        oauth_account.name = name or None
        oauth_account.profile_picture = profile_picture
        user.profile_picture = profile_picture or user.profile_picture
        user.last_login_at = datetime.now(timezone.utc)
        user.last_activity_at = datetime.now(timezone.utc)
        record_user_activity(db, user, "google_login", "Google OAuth login")
        db.commit()
        db.refresh(user)

        logger.info("Google login completed for %s", user.email)
        return token_response(user)

    except HTTPException:
        db.rollback()
        raise
    except IntegrityError as exc:
        db.rollback()
        logger.warning("Google account linkage conflict for %s", email)
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Google account is already linked to another account.",
        ) from exc
    except Exception:
        db.rollback()
        logger.exception("Google login failed for %s", email)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Google login failed. Please try again.",
        )

@router.get("/me", response_model=UserOut)
def me(current_user: User = Depends(get_current_user)):
    current_user.state = current_user.state or "Tamil Nadu"
    user_out = UserOut.model_validate(current_user)
    return user_out.model_copy(
        update={
            "role": normalize_role(current_user.role),
            "state": current_user.state or "Tamil Nadu",
        }
    )


@router.patch("/me", response_model=UserOut)
def update_profile(
    payload: ProfileUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if not payload.model_fields_set:
        raise HTTPException(status_code=400, detail="No profile fields were provided.")
    for field in payload.model_fields_set:
        value = getattr(payload, field)
        if isinstance(value, str):
            value = value.strip()
        setattr(current_user, field, value)
    current_user.last_activity_at = datetime.now(timezone.utc)
    db.add(current_user)
    db.commit()
    db.refresh(current_user)
    return current_user


@router.post("/password-reset/request")
def password_reset_request(
    payload: PasswordResetRequest,
    db: Session = Depends(get_db),
):
    email = payload.email.lower().strip()
    user = db.query(User).filter(User.email == email).first()
    response = {
        "message": "If the account exists, a password reset token was generated."
    }
    if not user:
        return response
    token = create_password_reset_token(user.email)
    record_user_activity(db, user, "password_reset_requested")
    db.commit()
    settings = get_settings()
    if settings.environment.lower() == "development":
        response["development_token"] = token
    return response


@router.post("/password-reset/confirm")
def password_reset_confirm(
    payload: PasswordResetConfirm,
    db: Session = Depends(get_db),
):
    try:
        claims = decode_password_reset_token(payload.token)
    except ValueError as exc:
        raise HTTPException(status_code=401, detail=str(exc)) from exc
    email = str(claims.get("sub") or "").lower().strip()
    user = db.query(User).filter(User.email == email).first()
    if not user:
        raise HTTPException(status_code=404, detail="Account not found.")
    user.hashed_password = hash_password(payload.password)
    user.last_activity_at = datetime.now(timezone.utc)
    db.add(user)
    record_user_activity(db, user, "password_reset_completed")
    db.commit()
    return {"message": "Password updated successfully."}

@router.get("/users", response_model=list[UserOut])
def list_users(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin),
):
    """
    List registered users for the admin panel without exposing password hashes.
    """
    try:
        users = db.query(User).order_by(User.created_at.desc()).all()
        output = []
        for user in users:
            user.state = user.state or "Tamil Nadu"
            output.append(
                UserOut.model_validate(user).model_copy(
                    update={"role": normalize_role(user.role)}
                )
            )
        return output
    except Exception:
        logger.exception("Error fetching registered users")
        raise HTTPException(status_code=500, detail="Failed to fetch registered users")
