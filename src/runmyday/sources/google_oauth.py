import logging
from pathlib import Path

from runmyday.config import Settings
from runmyday.errors import ConfigError

logger = logging.getLogger(__name__)

SCOPES = (
    "https://www.googleapis.com/auth/calendar.readonly",
    "https://www.googleapis.com/auth/gmail.readonly",
)


def load_credentials(settings: Settings):
    from google.auth.transport.requests import Request
    from google.oauth2.credentials import Credentials

    token_path = Path(settings.google_token_file)
    if not token_path.is_file():
        raise ConfigError(
            "Google is not connected. Run python -m runmyday.auth.google "
            "after downloading an OAuth client file."
        )
    credentials = Credentials.from_authorized_user_file(str(token_path), list(SCOPES))
    if credentials.expired and credentials.refresh_token:
        credentials.refresh(Request())
        token_path.write_text(credentials.to_json(), encoding="utf-8")
    if not credentials.valid:
        raise ConfigError(
            "The Google token is not valid. Run python -m runmyday.auth.google again."
        )
    return credentials
