
import base64
from email.utils import parseaddr


def decode_email_body(data):
    """Decode Gmail's Base64URL email content."""
    if not data:
        return ""

    try:
        decoded = base64.urlsafe_b64decode(data)
        return decoded.decode("utf-8", errors="replace")
    except Exception:
        return ""


def extract_body(payload):
    """Extract plain-text content from an email."""

    mime_type = payload.get("mimeType", "")

    if mime_type == "text/plain":
        return decode_email_body(
            payload.get("body", {}).get("data")
        )

    parts = payload.get("parts", [])

    for part in parts:
        body = extract_body(part)

        if body:
            return body

    return ""


def get_header(headers, name):
    """Retrieve an email header."""

    for header in headers:
        if header.get("name", "").lower() == name.lower():
            return header.get("value", "")

    return ""


def scan_emails(service, max_results=50):
    """Retrieve recent emails from the Gmail inbox."""

    print("\n[PHEASANT] Scanning Gmail inbox...")

    results = service.users().messages().list(
        userId="me",
        labelIds=["INBOX"],
        maxResults=max_results
    ).execute()

    messages = results.get("messages", [])
    scanned_emails = []

    print(f"[PHEASANT] Found {len(messages)} emails.")

    for index, message in enumerate(messages, start=1):

        try:
            email_data = service.users().messages().get(
                userId="me",
                id=message["id"],
                format="full"
            ).execute()

            payload = email_data.get("payload", {})
            headers = payload.get("headers", [])

            sender_raw = get_header(headers, "From")
            sender_name, sender_email = parseaddr(sender_raw)

            subject = get_header(headers, "Subject")
            date = get_header(headers, "Date")

            body = extract_body(payload)

            email_info = {
                "id": email_data["id"],
                "thread_id": email_data.get("threadId"),
                "sender_name": sender_name,
                "sender_email": sender_email,
                "subject": subject,
                "date": date,
                "snippet": email_data.get("snippet", ""),
                "body": body,
                "labels": email_data.get("labelIds", [])
            }

            scanned_emails.append(email_info)

            print(
                f"[{index}/{len(messages)}] "
                f"Scanned: {subject or '(No Subject)'}"
            )

        except Exception as error:
            print(
                f"[PHEASANT] Failed to scan "
                f"{message['id']}: {error}"
            )

    print(
        f"\n[PHEASANT] Scan completed. "
        f"{len(scanned_emails)} emails retrieved."
    )

    return scanned_emails
