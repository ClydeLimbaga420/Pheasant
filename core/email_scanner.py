
import base64
import re
import time

from email.utils import parseaddr


# Smaller batches reduce the chance of Gmail rate limiting.
BATCH_SIZE = 5

# Maximum attempts for an individual failed message.
MAX_RETRIES = 5

# Exponential backoff: 1, 2, 4, 8, 16 seconds.
INITIAL_RETRY_DELAY = 1
MAX_RETRY_DELAY = 16

_LAST_SCAN_REPORT = {}


def get_last_scan_report():
    """Return statistics from the most recent scan."""
    return dict(_LAST_SCAN_REPORT)


def decode_email_body(data):
    """Decode Gmail Base64URL email content."""

    if not data:
        return ""

    try:
        padding = "=" * (-len(data) % 4)
        decoded = base64.urlsafe_b64decode(data + padding)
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

    return re.sub(r"[ \t]+", " ", html).strip()


def extract_body(payload):
    """Extract plain text, with HTML fallback."""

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

    plain_text = []
    html_text = []

    for part in payload.get("parts", []):
        result = extract_body(part)

        if not result:
            continue

        part_type = part.get("mimeType", "")

        if part_type == "text/plain":
            plain_text.append(result)

        elif part_type == "text/html":
            html_text.append(result)

        elif part.get("parts"):
            plain_text.append(result)

    return (
        "\n".join(plain_text).strip()
        or "\n".join(html_text).strip()
    )


def get_header(headers, name):
    """Retrieve an email header without case sensitivity."""

    for header in headers:
        if header.get("name", "").lower() == name.lower():
            return header.get("value", "")

    return ""


def parse_email(email_data):
    """Convert Gmail API response into Pheasant email format."""

    payload = email_data.get("payload", {})
    headers = payload.get("headers", [])

    sender_raw = get_header(headers, "From")
    sender_name, sender_email = parseaddr(sender_raw)

    return {
        "id": email_data.get("id"),
        "thread_id": email_data.get("threadId"),
        "sender_name": sender_name,
        "sender_email": sender_email,
        "subject": get_header(headers, "Subject"),
        "date": get_header(headers, "Date"),
        "snippet": email_data.get("snippet", ""),
        "body": extract_body(payload),
        "labels": email_data.get("labelIds", []),
        "size_estimate": email_data.get("sizeEstimate", 0)
    }


def format_storage_size(size_bytes):
    """Format a byte count as a readable storage size."""

    size = max(0, int(size_bytes or 0))

    for unit in ("B", "KB", "MB", "GB"):
        if size < 1024 or unit == "GB":
            if unit == "B":
                return f"{size} B"
            return f"{size:.1f} {unit}"
        size /= 1024


def get_message_references(service, max_results, should_cancel=None):
    """Retrieve Gmail message IDs, oldest first."""

    message_references = []
    page_token = None

    while True:

        if should_cancel and should_cancel():
            break

        response = None
        last_error = None

        for attempt in range(1, MAX_RETRIES + 1):
            if should_cancel and should_cancel():
                return []
            try:
                response = service.users().messages().list(
                    userId="me",
                    labelIds=["INBOX"],
                    maxResults=500,
                    pageToken=page_token
                ).execute()
                break
            except Exception as error:
                last_error = error
                if not is_retryable_error(error) or attempt >= MAX_RETRIES:
                    raise
                delay = min(
                    INITIAL_RETRY_DELAY * (2 ** (attempt - 1)),
                    MAX_RETRY_DELAY
                )
                print(
                    f"[PHEASANT] Message list failed, "
                    f"retrying in {delay}s: {error}"
                )
                remaining = delay
                while remaining > 0:
                    if should_cancel and should_cancel():
                        return []
                    interval = min(0.25, remaining)
                    time.sleep(interval)
                    remaining -= interval

        if response is None:
            if last_error:
                raise last_error
            break

        messages = response.get("messages", [])

        message_references.extend(messages)

        print(
            f"[PHEASANT] Found "
            f"{len(message_references)} message references."
        )

        page_token = response.get("nextPageToken")

        if not page_token:
            break

    # Gmail lists newest first, so the tail holds the oldest messages.
    if max_results is not None:
        message_references = message_references[-max_results:]

    message_references.reverse()

    return message_references


def is_retryable_error(error):
    """Determine whether a Gmail API error should be retried."""

    if isinstance(error, str):
        message = error.lower()
    else:
        status = getattr(error, "status_code", None)

        if status is None:
            status = getattr(
                getattr(error, "resp", None),
                "status",
                None
            )

        if status in (429, 500, 502, 503, 504):
            return True

        message = str(error).lower()

    retryable_phrases = (
        "ratelimitexceeded",
        "userratelimitexceeded",
        "quota exceeded",
        "too many concurrent requests",
        "backenderror",
        "service unavailable",
        "no response received",
        "deadline exceeded",
        "timeout",
        "timed out",
        "connection reset",
        "transport"
    )

    return any(
        phrase in message
        for phrase in retryable_phrases
    )


def report_progress(callback, completed, total, subject):
    """Safely report scan progress."""

    if not callback:
        return

    try:
        callback(completed, total, subject)
    except Exception as error:
        print(
            f"[PHEASANT] Progress callback error: {error}"
        )


def retrieve_single_message(service, message_id):
    """Retrieve one message directly."""

    return service.users().messages().get(
        userId="me",
        id=message_id,
        format="full"
    ).execute()


def retry_failed_message(
    service,
    message_id,
    should_cancel=None
):
    """
    Retry one failed message using exponential backoff.

    Returns:
        (email_info, attempts, error)
    """

    last_error = None

    for attempt in range(1, MAX_RETRIES + 1):

        if should_cancel and should_cancel():
            return None, attempt - 1, "Scan cancelled"

        try:
            print(
                f"[PHEASANT] Retrying {message_id} "
                f"({attempt}/{MAX_RETRIES})..."
            )

            response = retrieve_single_message(
                service,
                message_id
            )

            email_info = parse_email(response)

            return email_info, attempt, None

        except Exception as error:
            last_error = error

            print(
                f"[PHEASANT] Retry {attempt} failed "
                f"for {message_id}: {error}"
            )

            if not is_retryable_error(error):
                break

            if attempt < MAX_RETRIES:
                delay = min(
                    INITIAL_RETRY_DELAY * (2 ** (attempt - 1)),
                    MAX_RETRY_DELAY
                )

                print(
                    f"[PHEASANT] Waiting {delay}s "
                    f"before retry..."
                )

                # Sleep in small increments so cancellation
                # can be checked while waiting.
                remaining = delay

                while remaining > 0:

                    if should_cancel and should_cancel():
                        return None, attempt, "Scan cancelled"

                    interval = min(0.25, remaining)
                    time.sleep(interval)
                    remaining -= interval

    return None, MAX_RETRIES, last_error


def scan_emails(
    service,
    max_results=50,
    progress_callback=None,
    should_cancel=None
):
    """
    Retrieve inbox emails with smaller batches and retries.

    max_results:
        Maximum number of inbox emails to retrieve,
        starting from the oldest. Use None to scan
        the entire inbox.

    progress_callback:
        Called as progress_callback(current, total, subject).

    should_cancel:
        Optional function returning True when scanning should stop.

    Successful emails are returned as a list.

    Use get_last_scan_report() to inspect failures and
    determine whether the scan was complete.
    """

    global _LAST_SCAN_REPORT

    _LAST_SCAN_REPORT = {
        "total": 0,
        "retrieved": 0,
        "failed": 0,
        "retries": 0,
        "cancelled": False,
        "complete": False,
        "status": "starting",
        "failed_ids": []
    }

    print("\n[PHEASANT] Starting Gmail scan...")

    if max_results is not None:
        if not isinstance(max_results, int) or max_results <= 0:
            raise ValueError(
                "max_results must be a positive integer or None."
            )

    if should_cancel and should_cancel():
        _LAST_SCAN_REPORT["cancelled"] = True
        _LAST_SCAN_REPORT["status"] = "cancelled"
        return []

    print("[PHEASANT] Retrieving inbox message references...")

    message_references = get_message_references(
        service,
        max_results,
        should_cancel
    )

    total = len(message_references)

    _LAST_SCAN_REPORT["total"] = total

    print(f"[PHEASANT] Total messages found: {total}")

    if total == 0:
        _LAST_SCAN_REPORT["complete"] = True
        _LAST_SCAN_REPORT["status"] = "complete"
        return []

    retrieved_emails = {}
    failed_messages = {}
    completed_ids = set()
    retry_count = 0

    def finish_message(message_id, email_info=None, error=None):
        """Record one message's final retrieval outcome."""

        if message_id in completed_ids:
            return

        completed_ids.add(message_id)

        if email_info is not None:
            retrieved_emails[message_id] = email_info

            subject = (
                email_info.get("subject")
                or "(No Subject)"
            )

            print(
                f"[PHEASANT] Retrieved: {subject}"
            )

        else:
            failed_messages[message_id] = str(error)

            print(
                f"[PHEASANT] Could not retrieve "
                f"{message_id}: {error}"
            )

            subject = "Email retrieval failed"

        report_progress(
            progress_callback,
            len(completed_ids),
            total,
            subject
        )

    def batch_callback(request_id, response, exception):
        """Handle an individual response inside a Gmail batch."""

        if exception is not None:
            failed_messages[request_id] = exception

            print(
                f"[PHEASANT] Initial retrieval failed "
                f"for {request_id}: {exception}"
            )

            return

        try:
            email_info = parse_email(response)

            finish_message(
                request_id,
                email_info=email_info
            )

        except Exception as error:
            failed_messages[request_id] = error

            print(
                f"[PHEASANT] Parsing failed "
                f"for {request_id}: {error}"
            )

    # Process small batches.
    for start in range(0, total, BATCH_SIZE):

        if should_cancel and should_cancel():
            print("[PHEASANT] Scan cancelled between batches.")
            break

        batch_messages = message_references[
            start:start + BATCH_SIZE
        ]

        batch_ids = [
            message["id"]
            for message in batch_messages
        ]

        print(
            f"\n[PHEASANT] Processing batch "
            f"{start // BATCH_SIZE + 1} "
            f"({len(batch_ids)} messages)..."
        )

        batch = service.new_batch_http_request(
            callback=batch_callback
        )

        for message_id in batch_ids:

            request = service.users().messages().get(
                userId="me",
                id=message_id,
                format="full"
            )

            batch.add(
                request,
                request_id=message_id
            )

        try:
            batch.execute()

        except Exception as error:
            print(
                f"[PHEASANT] Batch execution error: {error}"
            )
            if is_retryable_error(error):
                delay = min(
                    INITIAL_RETRY_DELAY + (start // BATCH_SIZE),
                    5
                )
                print(
                    f"[PHEASANT] Waiting {delay}s before retrying failed messages..."
                )
                remaining = delay
                while remaining > 0:
                    if should_cancel and should_cancel():
                        break
                    interval = min(0.25, remaining)
                    time.sleep(interval)
                    remaining -= interval

        # Any request without a callback is treated as failed.
        for message_id in batch_ids:

            if (
                message_id not in completed_ids
                and message_id not in failed_messages
            ):
                failed_messages[message_id] = (
                    "No response received from Gmail batch."
                )

        # Retry only failed messages from this batch.
        for message_id in batch_ids:

            if message_id not in failed_messages:
                continue

            if should_cancel and should_cancel():
                print("[PHEASANT] Cancellation requested.")
                break

            original_error = failed_messages.pop(message_id)

            if not is_retryable_error(original_error):
                finish_message(
                    message_id,
                    error=original_error
                )
                continue

            email_info, attempts, retry_error = (
                retry_failed_message(
                    service,
                    message_id,
                    should_cancel
                )
            )

            retry_count += attempts

            if email_info is not None:
                finish_message(
                    message_id,
                    email_info=email_info
                )

            else:
                finish_message(
                    message_id,
                    error=retry_error or original_error
                )

        if should_cancel and should_cancel():
            print("[PHEASANT] Scan cancelled.")
            break

    # Record anything not processed because of cancellation.
    for message in message_references:

        message_id = message["id"]

        if message_id not in completed_ids:

            if should_cancel and should_cancel():
                _LAST_SCAN_REPORT["cancelled"] = True

            finish_message(
                message_id,
                error="Not processed before scan stopped."
            )

    # Preserve original Gmail message order.
    scanned_emails = [
        retrieved_emails[message["id"]]
        for message in message_references
        if message["id"] in retrieved_emails
    ]

    retrieved_count = len(scanned_emails)
    failed_count = total - retrieved_count

    cancelled = (
        should_cancel is not None
        and should_cancel()
    )

    complete = (
        retrieved_count == total
        and not cancelled
    )

    _LAST_SCAN_REPORT = {
        "total": total,
        "retrieved": retrieved_count,
        "failed": failed_count,
        "retries": retry_count,
        "cancelled": cancelled,
        "complete": complete,
        "status": (
            "complete" if complete
            else "cancelled" if cancelled
            else "partial"
        ),
        "failed_ids": [
            message["id"]
            for message in message_references
            if message["id"] not in retrieved_emails
        ]
    }

    print("\n[PHEASANT] Scan finished.")
    print(
        f"[PHEASANT] Retrieved: "
        f"{retrieved_count}/{total}"
    )
    print(
        f"[PHEASANT] Failed: {failed_count}"
    )
    print(
        f"[PHEASANT] Retry attempts: {retry_count}"
    )
    print(
        f"[PHEASANT] Status: "
        f"{_LAST_SCAN_REPORT['status'].upper()}"
    )

    return scanned_emails
