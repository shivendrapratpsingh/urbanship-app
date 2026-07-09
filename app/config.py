"""Loads all settings from .env — same shape as the original Node connector's config.js."""
import os
from dotenv import load_dotenv

load_dotenv()


def _warn_if_missing(name: str) -> str:
    value = os.environ.get(name, "")
    if not value:
        print(f"[config] Warning: {name} is not set. Fill it in .env before going live.")
    return value


class AuthConfig:
    jwt_secret = _warn_if_missing("JWT_SECRET") or "dev-only-insecure-secret-change-me"
    jwt_expires_days = int(os.environ.get("JWT_EXPIRES_DAYS", "30"))


class AmazonConfig:
    client_id = os.environ.get("AMAZON_LWA_CLIENT_ID", "")
    client_secret = os.environ.get("AMAZON_LWA_CLIENT_SECRET", "")
    refresh_token = os.environ.get("AMAZON_REFRESH_TOKEN", "")
    token_url = os.environ.get("AMAZON_LWA_TOKEN_URL", "https://api.amazon.com/auth/o2/token")
    base_url = os.environ.get("AMAZON_SHIPPING_API_BASE_URL", "")
    business_id = os.environ.get("AMAZON_SHIPPING_BUSINESS_ID") or None


class ServerConfig:
    port = int(os.environ.get("PORT", "8000"))


class TrackingConfig:
    sync_interval_minutes = int(os.environ.get("TRACKING_SYNC_INTERVAL_MINUTES", "5"))


DB_PATH = os.environ.get("DB_PATH", os.path.join(os.path.dirname(__file__), "..", "urbanship.db"))

auth = AuthConfig()
amazon = AmazonConfig()
server = ServerConfig()
tracking = TrackingConfig()
