"""JWT + password hashing, and the requireAuth-equivalent FastAPI dependency."""
from datetime import datetime, timedelta, timezone

import bcrypt
import jwt
from fastapi import Header, HTTPException

from . import adapters, config


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def verify_password(password: str, password_hash: str) -> bool:
    return bcrypt.checkpw(password.encode("utf-8"), password_hash.encode("utf-8"))


def sign_token(user_id: int) -> str:
    expires_at = datetime.now(timezone.utc) + timedelta(days=config.auth.jwt_expires_days)
    return jwt.encode({"sub": str(user_id), "exp": expires_at}, config.auth.jwt_secret, algorithm="HS256")


def get_current_user_id(authorization: str = Header(default="")) -> int:
    """FastAPI dependency mirroring the Node connector's requireAuth middleware.
    Also confirms the user still exists — a token can be cryptographically
    valid but reference a user that was since deleted (e.g. a dev DB reset),
    which should look like "please log in again", not a raw 500 error the
    first time it hits a query with a foreign key on user_id."""
    if not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Missing bearer token")
    token = authorization[len("Bearer "):]
    try:
        payload = jwt.decode(token, config.auth.jwt_secret, algorithms=["HS256"])
        user_id = int(payload["sub"])
    except jwt.PyJWTError:
        raise HTTPException(status_code=401, detail="Invalid or expired token")

    if not adapters.find_user_by_id(user_id):
        raise HTTPException(status_code=401, detail="Your session is no longer valid — please log in again")
    return user_id
