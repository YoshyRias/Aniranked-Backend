import hashlib
import hmac
import os
import pathlib
import secrets

from dotenv import dotenv_values
from fastapi.security import OAuth2PasswordBearer, APIKeyHeader

# Secrets are read from real environment variables first (production / CI / PyCharm
# run config). The .env file is only a local-development fallback and is never committed.
_env_file = dotenv_values(pathlib.Path(__file__).resolve().parent / ".env")


def _get(name: str, default: str | None = None) -> str | None:
    return os.environ.get(name) or _env_file.get(name) or default


api_key_header = APIKeyHeader(name="A-API-Key", auto_error=False)
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="User/token")

SECRET_KEY = _get("SECRET_KEY")
if not SECRET_KEY or len(SECRET_KEY) < 32:
    raise RuntimeError(
        "SECRET_KEY is missing or too short (min. 32 characters). Set it as an environment "
        "variable or in src/Backend/.env. Generate one with:\n"
        "  python -c \"import secrets; print(secrets.token_urlsafe(64))\""
    )

ALGORITHM = _get("ALGORITHM", "HS256")
ACCESS_TOKEN_EXPIRE_MINUTES = int(_get("ACCESS_TOKEN_EXPIRE_MINUTES", "30"))

API_KEY_PREFIX = "ar_"


# ---------- API keys ----------
# Only a keyed hash (HMAC-SHA256) of an API key is stored. The key itself is shown to the
# user exactly once, when it is created, and can never be recovered afterwards.
# API keys are random 256-bit values, so a fast hash is safe (no need for Argon2 here).
def generate_api_key() -> str:
    return API_KEY_PREFIX + secrets.token_urlsafe(32)


def hash_api_key(api_key: str) -> str:
    return hmac.new(SECRET_KEY.encode(), api_key.encode(), hashlib.sha256).hexdigest()
