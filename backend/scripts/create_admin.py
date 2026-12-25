"""Securely provision the first administrator or promote an existing account."""

from __future__ import annotations

import argparse
import getpass
import sys
from pathlib import Path

from email_validator import validate_email

BACKEND_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_DIR))

from app.core.security import hash_password
from app.db.session import SessionLocal
from app.models.tables import User


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Create or promote an administrator account."
    )
    parser.add_argument("--email", required=True, help="Administrator email")
    parser.add_argument("--name", help="Name for a new administrator")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    try:
        email = validate_email(args.email, check_deliverability=False).normalized.lower()
    except Exception as exc:
        print(f"Invalid email: {exc}", file=sys.stderr)
        return 2

    db = SessionLocal()
    try:
        user = db.query(User).filter(User.email == email).first()
        if user:
            user.role = "admin"
            user.account_status = "active"
            db.add(user)
            db.commit()
            print(f"Promoted existing account to admin: {email}")
            return 0

        name = (args.name or "").strip()
        if len(name) < 2:
            print("Use --name for a new administrator account.", file=sys.stderr)
            return 2

        password = getpass.getpass("Administrator password: ")
        confirm = getpass.getpass("Confirm administrator password: ")
        if password != confirm:
            print("Passwords do not match.", file=sys.stderr)
            return 2
        if len(password) < 12:
            print("Administrator password must be at least 12 characters.", file=sys.stderr)
            return 2

        db.add(
            User(
                name=name,
                email=email,
                role="admin",
                account_status="active",
                state="Tamil Nadu",
                language="en",
                hashed_password=hash_password(password),
            )
        )
        db.commit()
        print(f"Created administrator account: {email}")
        return 0
    except Exception as exc:
        db.rollback()
        print(f"Administrator provisioning failed: {exc}", file=sys.stderr)
        return 1
    finally:
        db.close()


if __name__ == "__main__":
    raise SystemExit(main())
