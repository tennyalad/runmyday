"""One-time Google OAuth for the read-only Calendar and Gmail scopes.

The token is written to GOOGLE_TOKEN_FILE (default ``.google-token.json``),
which is gitignored.
"""

from pathlib import Path

from runmyday.config import Settings
from runmyday.sources.google_oauth import SCOPES


def main() -> None:
    settings = Settings()
    path = settings.google_credentials_file
    if not path:
        raise SystemExit(
            "Set GOOGLE_CREDENTIALS_FILE to the OAuth client JSON downloaded from Google Cloud."
        )
    if not Path(path).is_file():
        raise SystemExit(f"GOOGLE_CREDENTIALS_FILE does not exist: {path}")
    from google_auth_oauthlib.flow import InstalledAppFlow

    flow = InstalledAppFlow.from_client_secrets_file(path, list(SCOPES))
    credentials = flow.run_local_server(port=0, prompt="consent")
    destination = Path(settings.google_token_file)
    destination.write_text(credentials.to_json(), encoding="utf-8")
    print(f"Saved a Google token to {destination}. It is gitignored.")
    print("Set CALENDAR_SOURCE=google and EMAIL_SOURCE=gmail, then start the app again.")
