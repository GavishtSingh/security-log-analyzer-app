"""Application settings, read from environment variables (or a .env file)."""
import os
from dataclasses import dataclass
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent


def _load_dotenv(path: Path) -> None:
    """Minimal .env loader so the app runs without extra packages."""
    if not path.is_file():
        return
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


_load_dotenv(BACKEND_DIR / ".env")


@dataclass(frozen=True)
class Settings:
    database_url: str
    jwt_secret: str
    jwt_algorithm: str
    token_minutes: int
    bcrypt_rounds: int
    max_upload_bytes: int
    admin_username: str
    admin_password: str
    cors_origins: tuple[str, ...]


def load_settings() -> Settings:
    return Settings(
        database_url=os.environ.get("DATABASE_URL", "sqlite:///" + str(BACKEND_DIR / "dev.db")),
        jwt_secret=os.environ.get("JWT_SECRET", "change-me-in-production"),
        jwt_algorithm="HS256",
        token_minutes=int(os.environ.get("TOKEN_MINUTES", "30")),
        bcrypt_rounds=int(os.environ.get("BCRYPT_ROUNDS", "12")),
        max_upload_bytes=int(os.environ.get("MAX_UPLOAD_MB", "10")) * 1024 * 1024,
        admin_username=os.environ.get("ADMIN_USERNAME", "admin"),
        admin_password=os.environ.get("ADMIN_PASSWORD", ""),
        cors_origins=tuple(o.strip() for o in os.environ.get("CORS_ORIGINS", "http://localhost:5173").split(",") if o.strip()),
    )


settings = load_settings()
