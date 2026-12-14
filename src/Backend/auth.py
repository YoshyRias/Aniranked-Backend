import pathlib

from dotenv import dotenv_values
from fastapi.security import OAuth2PasswordBearer, APIKeyHeader

config = dotenv_values(pathlib.Path(__file__).resolve().parent / ".env")

api_key_header = APIKeyHeader(name="A-API-Key", auto_error=False)
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="User/token")

SECRET_KEY = config["SECRET_KEY"]
ALGORITHM = config.get("ALGORITHM", "HS256")
ACCESS_TOKEN_EXPIRE_MINUTES = int(config.get("ACCESS_TOKEN_EXPIRE_MINUTES", "30"))