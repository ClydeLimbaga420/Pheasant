
from pathlib import Path

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build


BASE_DIR = Path(__file__).resolve().parent.parent

SCOPES = [
    "https://www.googleapis.com/auth/gmail.modify",
    "https://www.googleapis.com/auth/drive.metadata.readonly"
]


def get_credentials():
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

    missing_scopes = bool(
        credentials
        and not set(SCOPES).issubset(
            set(credentials.scopes or [])
        )
    )

    if (
        not credentials
        or not credentials.valid
        or missing_scopes
    ):

        if (
            credentials
            and credentials.expired
            and credentials.refresh_token
            and not missing_scopes
        ):
            credentials.refresh(Request())

        else:
            flow = InstalledAppFlow.from_client_secrets_file(
                str(client_file),
                SCOPES
            )

            credentials = flow.run_local_server(port=0)

        token_file.write_text(
            credentials.to_json(),
            encoding="utf-8"
        )

    return credentials


def connect_gmail():
    credentials = get_credentials()

    return build(
        "gmail",
        "v1",
        credentials=credentials,
        cache_discovery=False
    )
