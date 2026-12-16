
from pathlib import Path

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build


BASE_DIR = Path(__file__).resolve().parent.parent

SCOPES = [
    "https://www.googleapis.com/auth/gmail.modify"
]


def connect_gmail():
    credentials = None

    token_file = BASE_DIR / "token.json"
    client_file = BASE_DIR / "credentials.json"

    if not client_file.exists():
        raise FileNotFoundError(
            "credentials.json is missing from the Pheasant folder."
        )

    if token_file.exists():
        credentials = Credentials.from_authorized_user_file(
            str(token_file),
            SCOPES
        )

    if not credentials or not credentials.valid:

        if (
            credentials
            and credentials.expired
            and credentials.refresh_token
        ):
            credentials.refresh(Request())

        else:
            # Existing read-only authorization cannot grant
            # the new Gmail modify permission.
            flow = InstalledAppFlow.from_client_secrets_file(
                str(client_file),
                SCOPES
            )

            credentials = flow.run_local_server(port=0)

        token_file.write_text(
            credentials.to_json(),
            encoding="utf-8"
        )

    return build(
        "gmail",
        "v1",
        credentials=credentials,
        cache_discovery=False
    )
