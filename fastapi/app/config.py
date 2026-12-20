import os
from dataclasses import dataclass, field

from sqlalchemy import URL


@dataclass
class Settings:
    environment: str = field(default_factory=lambda: os.getenv("VILLA_ENV", "development"))
    database_url: str = field(
        default_factory=lambda: (
            os.getenv("DATABASE_URL", "")
            or str(
                URL.create(
                    "mysql+pymysql",
                    username=os.getenv("MYSQL_USER", "villa"),
                    password=os.getenv("MYSQL_PASSWORD", ""),
                    host=os.getenv("MYSQL_HOST", "mysql"),
                    port=3306,
                    database=os.getenv("MYSQL_DATABASE", "villa"),
                    query={"charset": "utf8mb4"},
                ).render_as_string(hide_password=False)
            )
        )
    )
    cookie_secure: bool = field(
        default_factory=lambda: os.getenv("COOKIE_SECURE", "false").lower() == "true"
    )
    max_guests: int = field(default_factory=lambda: int(os.getenv("VILLA_MAX_GUESTS", "0")))
    advance_days: int = 90
    max_days: int = 3
    max_active: int = 2
    bootstrap_enabled: bool = field(
        default_factory=lambda: os.getenv("BOOTSTRAP_ENABLED", "false").lower() == "true"
    )
    bootstrap_login: str = field(default_factory=lambda: os.getenv("BOOTSTRAP_LOGIN_ID", ""))
    bootstrap_password: str = field(default_factory=lambda: os.getenv("BOOTSTRAP_PASSWORD", ""))

    def __post_init__(self):
        if self.environment not in {"development", "production"}:
            raise ValueError("VILLA_ENV must be development or production")
        if self.max_guests < 0 or (self.environment == "production" and not self.max_guests):
            raise ValueError("VILLA_MAX_GUESTS must be positive in production and never negative")
        if self.environment == "production" and not self.cookie_secure:
            raise ValueError("Set COOKIE_SECURE=true and configure HTTPS for production")
        if self.bootstrap_enabled:
            if (
                not self.bootstrap_login.strip()
                or not self.bootstrap_password.strip()
                or self.bootstrap_password == "replace-with-an-admin-password"
            ):
                raise ValueError("Set a bootstrap login and a new BOOTSTRAP_PASSWORD")
        elif self.environment == "production" and self.bootstrap_password:
            raise ValueError("Remove BOOTSTRAP_PASSWORD after initialization")
