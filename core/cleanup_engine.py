
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime


CLEANUP_CATEGORIES = {
    "Promotions",
    "Newsletters",
    "Social"
}


def get_email_age(date_string):
    """Calculate how many days old an email is."""

    if not date_string:
        return None

    try:
        email_date = parsedate_to_datetime(date_string)

        if email_date.tzinfo is None:
            email_date = email_date.replace(tzinfo=timezone.utc)

        age = datetime.now(timezone.utc) - email_date

        return age.days

    except (TypeError, ValueError, OverflowError):
        return None


def evaluate_email(email):
    """Evaluate an email and recommend an action."""

    category = email.get("category", "Uncertain")
    labels = email.get("labels", [])

    age = get_email_age(email.get("date", ""))

    reasons = []

    # Protect important emails
    if (
        "STARRED" in labels
        or "IMPORTANT" in labels
        or "UNREAD" in labels
        or category == "Important"
    ):
        reasons.append("Protected because it is unread, starred, or important.")

        return {
            "recommendation": "Keep",
            "reason": reasons,
            "age_days": age
        }

    # Suspicious emails require human review
    if category == "Potential Spam":
        return {
            "recommendation": "Manual Review",
            "reason": ["Potentially suspicious content. Verify the sender before acting."],
            "age_days": age
        }

    # Emails without reliable dates need review
    if age is None:
        return {
            "recommendation": "Manual Review",
            "reason": ["Email date could not be verified."],
            "age_days": None
        }

    # Promotional, newsletter, and social emails
    if category in CLEANUP_CATEGORIES:

        if age >= 30:
            reasons.append(
                f"Read email in {category} category, "
                f"{age} days old."
            )

            return {
                "recommendation": "Cleanup Candidate",
                "reason": reasons,
                "age_days": age
            }

        reasons.append("Belongs to a low-priority category but is relatively recent.")

        return {
            "recommendation": "Review",
            "reason": reasons,
            "age_days": age
        }

    # Keep other categories by default
    return {
        "recommendation": "Keep",
        "reason": ["No clear reason to recommend cleanup."],
        "age_days": age
    }


def evaluate_emails(emails):
    """Evaluate all classified emails."""

    results = []

    for email in emails:
        evaluation = evaluate_email(email)

        email["cleanup"] = evaluation
        results.append(email)

    return results
