"""JWT + password hashing, and the requireAuth-equivalent FastAPI dependency."""
from datetime import datetime, timedelta, timezone

import bcrypt
import jwt
from fastapi import Header, HTTPException

from . import config


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def verify_password(password: str, password_hash: str) -> bool:
    return bcrypt.checkpw(password.encode("utf-8"), password_hash.encode("utf-8"))


def sign_token(user_id: int) -> str:
    expires_at = datetime.now(timezone.utc) + timedelta(days=config.auth.jwt_expires_days)
    return jwt.encode({"sub": str(user_id), "exp": expires_at}, config.auth.jwt_secret, algorithm="HS256")


def get_current_user_id(authorization: str = Header(default="")) -> int:
    """FastAPI dependency mirroring the Node connector's requireAuth middleware."""
    if not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Missing bearer token")
    token = authorization[len("Bearer "):]
    try:
        payload = jwt.decode(token, config.auth.jwt_secret, algorithms=["HS256"])
        return int(payload["sub"])
    except jwt.PyJWTError:
        raise HTTPException(status_code=401, detail="Invalid or expired token")
