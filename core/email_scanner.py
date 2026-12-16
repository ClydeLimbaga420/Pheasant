
import base64
import re

from email.utils import parseaddr


def decode_email_body(data):
    """Decode Gmail Base64URL email content."""

    if not data:
        return ""

    try:
        decoded = base64.urlsafe_b64decode(data)
        return decoded.decode("utf-8", errors="replace")
    except Exception:
        return ""


def html_to_text(html):
    """Convert basic HTML email content into readable text."""

    if not html:
        return ""

    html = re.sub(
        r"(?is)<(script|style).*?>.*?</\1>",
        "",
        html
    )

    html = re.sub(r"(?i)<br\s*/?>", "\n", html)
    html = re.sub(r"(?i)</(p|div|tr|li)>", "\n", html)
    html = re.sub(r"<[^>]+>", " ", html)

    return re.sub(r"\s+", " ", html).strip()


def extract_body(payload):
    """Extract plain-text content, with HTML fallback."""

    mime_type = payload.get("mimeType", "")

    if mime_type == "text/plain":
        return decode_email_body(
            payload.get("body", {}).get("data")
        )

    if mime_type == "text/html":
        html = decode_email_body(
            payload.get("body", {}).get("data")
        )
        return html_to_text(html)

    plain_text = ""
    html_text = ""

    for part in payload.get("parts", []):
        result = extract_body(part)

        if part.get("mimeType") == "text/plain" and result:
            plain_text += result + "\n"

        elif part.get("mimeType") == "text/html" and result:
            html_text += result + "\n"

        elif part.get("parts"):
            plain_text += result + "\n"

    return plain_text.strip() or html_text.strip()


def get_header(headers, name):
    """Retrieve an email header."""

    for header in headers:
        if header.get("name", "").lower() == name.lower():
            return header.get("value", "")

    return ""


def scan_emails(
    service,
    max_results=50,
    progress_callback=None,
    should_cancel=None
):
    """
    Retrieve emails from Gmail.

    progress_callback(current, total, subject)
    should_cancel() returns True when scanning should stop.
    """

    print("\n[PHEASANT] Scanning Gmail inbox...")

    scanned_emails = []
    page_token = None
    total_found = 0

    while True:

        if should_cancel and should_cancel():
            print("[PHEASANT] Scan cancelled.")
            break

        remaining = max_results - total_found

        if remaining <= 0:
            break

        request = service.users().messages().list(
            userId="me",
            labelIds=["INBOX"],
            maxResults=min(100, remaining),
            pageToken=page_token
        )

        results = request.execute()

        messages = results.get("messages", [])

        total_found += len(messages)

        print(
            f"[PHEASANT] Retrieved {total_found} "
            "message references."
        )

        for message in messages:

            if should_cancel and should_cancel():
                print("[PHEASANT] Scan cancelled.")
                break

            index = len(scanned_emails) + 1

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
                    f"[{index}/{max_results}] "
                    f"Scanned: {subject or '(No Subject)'}"
                )

                if progress_callback:
                    progress_callback(
                        index,
                        max_results,
                        subject or "(No Subject)"
                    )

            except Exception as error:
                print(
                    f"[PHEASANT] Failed to scan "
                    f"{message['id']}: {error}"
                )

                if progress_callback:
                    progress_callback(
                        index,
                        max_results,
                        "Failed to retrieve email"
                    )

        if should_cancel and should_cancel():
            break

        page_token = results.get("nextPageToken")

        if not page_token:
            break

    print(
        f"\n[PHEASANT] Scan completed. "
        f"{len(scanned_emails)} emails retrieved."
    )

    return scanned_emails
