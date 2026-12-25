
from googleapiclient.discovery import build

from core.gmail_client import DRIVE_SCOPES, get_credentials


def get_storage_quota():
    """Return Google Account storage quota usage and limits in bytes."""

    credentials = get_credentials(DRIVE_SCOPES)
    service = build(
        "drive",
        "v3",
        credentials=credentials,
        cache_discovery=False
    )

    response = service.about().get(
        fields="storageQuota"
    ).execute()

    quota = response.get("storageQuota", {})

    usage = int(quota.get("usage", 0) or 0)
    limit = int(quota.get("limit", 0) or 0)
    drive_usage = int(quota.get("usageInDrive", 0) or 0)
    drive_trash = int(quota.get("usageInDriveTrash", 0) or 0)

    return {
        "usage": usage,
        "limit": limit,
        "free": max(0, limit - usage) if limit else None,
        "usage_in_drive": drive_usage,
        "usage_in_drive_trash": drive_trash
    }
