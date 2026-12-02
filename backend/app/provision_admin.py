"""Provision an administrator locally with access to the SOC database."""
import argparse
from getpass import getpass

from pydantic import ValidationError
from sqlalchemy.exc import IntegrityError

from app.database.db import Base, SessionLocal, engine
from app.models.user import User
from app.schemas.auth import RegisterRequest
from app.security.security import hash_password


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("username")
    parser.add_argument("email")
    parser.add_argument("full_name")
    args = parser.parse_args()
    password = getpass("New password: ")
    if password != getpass("Confirm password: "):
        parser.error("passwords do not match")
    try:
        account = RegisterRequest(password=password, **vars(args))
    except ValidationError:
        parser.error("invalid account details or password outside the 15-character to 72-byte limit")

    Base.metadata.create_all(bind=engine, tables=[User.__table__])
    with SessionLocal() as db:
        db.add(User(
            username=account.username,
            email=account.email,
            full_name=account.full_name,
            password_hash=hash_password(account.password),
            role="Administrator",
            is_superuser=True,
        ))
        try:
            db.commit()
        except IntegrityError:
            parser.error("username or email is already in use")
    print("Administrator created.")


if __name__ == "__main__":
    main()
