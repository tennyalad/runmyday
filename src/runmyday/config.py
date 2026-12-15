from functools import lru_cache
from typing import Literal

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


def reveal(value: SecretStr | str | None) -> str | None:
    if value is None:
        return None
    text = value.get_secret_value() if isinstance(value, SecretStr) else value
    text = text.strip()
    return text or None


class Settings(BaseSettings):
    """Process configuration.

    Demo connectors are the default. A real connector is used only when its
    source variable is set. Secrets are read from the environment and are never
    written by this app.
    """

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        populate_by_name=True,
    )

    calendar_source: Literal["demo", "google"] = "demo"
    email_source: Literal["demo", "gmail"] = "demo"
    crm_source: Literal["demo", "salesforce", "off"] = "demo"

    anthropic_api_key: SecretStr | None = None
    anthropic_model: str = "claude-sonnet-5-5"

    host: str = Field(default="127.0.0.1", alias="RUNMYDAY_HOST")
    port: int = Field(default=8000, alias="RUNMYDAY_PORT")
    timezone: str = "Europe/London"
    user_name: str = "Alex Okonkwo"
    user_email: str = "alex.okonkwo@northline.example"
    stale_days: int = 21
    coming_up_days: int = 4

    salesforce_client_id: str | None = None
    salesforce_client_secret: SecretStr | None = None
    salesforce_username: str | None = None
    salesforce_password: SecretStr | None = None
    salesforce_security_token: SecretStr | None = None
    salesforce_access_token: SecretStr | None = None
    salesforce_instance_url: str | None = None
    salesforce_login_url: str = "https://login.salesforce.com"
    salesforce_api_version: str = "v62.0"
    salesforce_currency: str = "GBP"
    salesforce_rate_limit_calls: int = 20
    salesforce_rate_limit_period_seconds: float = 10

    google_credentials_file: str | None = None
    google_token_file: str = ".google-token.json"

    def uses_sample_data(self) -> bool:
        chosen = [self.calendar_source, self.email_source]
        if self.crm_source != "off":
            chosen.append(self.crm_source)
        return any(source == "demo" for source in chosen)

    def fully_sample(self) -> bool:
        if self.calendar_source != "demo" or self.email_source != "demo":
            return False
        return self.crm_source in {"demo", "off"}


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
