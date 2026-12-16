
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime


# Only these categories can become automatic cleanup candidates.
AUTO_CLEANUP_CATEGORIES = {
    "Promotions",
    "Newsletters"
}

# These categories always require human review.
REVIEW_CATEGORIES = {
    "Social",
    "Potential Spam",
    "Uncertain"
}

# Gmail labels that should prevent automatic cleanup.
PROTECTED_LABELS = {
    "STARRED",
    "IMPORTANT",
    "UNREAD",
    "SENT",
    "DRAFT",
    "CHAT",
    "CATEGORY_PERSONAL"
}

# Minimum age before an email can become a cleanup candidate.
CLEANUP_AGE_DAYS = 30


def get_email_age(date_string):
    """Calculate how many days old an email is."""

    if not date_string:
        return None

    try:
        email_date = parsedate_to_datetime(date_string)

        if email_date.tzinfo is None:
            email_date = email_date.replace(
                tzinfo=timezone.utc
            )

        age = datetime.now(timezone.utc) - email_date

        # Avoid treating future-dated messages as old.
        return max(0, age.days)

    except (TypeError, ValueError, OverflowError):
        return None


def evaluate_email(email):
    """Evaluate an email and recommend a safe cleanup action."""

    category = email.get("category", "Uncertain")
    labels = set(email.get("labels", []))

    age = get_email_age(email.get("date", ""))

    # Protect emails with sensitive or important Gmail labels.
    protected_labels = labels.intersection(PROTECTED_LABELS)

    if protected_labels:
        return {
            "recommendation": "Keep",
            "reason": [
                "Protected by Gmail label: "
                + ", ".join(sorted(protected_labels))
            ],
            "age_days": age
        }

    # Protect all important-category messages.
    if category == "Important":
        return {
            "recommendation": "Keep",
            "reason": [
                "Identified as potentially important."
            ],
            "age_days": age
        }

    # Suspicious messages must never be automatically cleaned.
    if category == "Potential Spam":
        return {
            "recommendation": "Manual Review",
            "reason": [
                "Potentially suspicious content. "
                "Verify the sender before taking action."
            ],
            "age_days": age
        }

    # Messages with unknown dates require manual review.
    if age is None:
        return {
            "recommendation": "Manual Review",
            "reason": [
                "Email age could not be verified."
            ],
            "age_days": None
        }

    # Promotions and newsletters.
    if category in AUTO_CLEANUP_CATEGORIES:

        if age >= CLEANUP_AGE_DAYS:
            return {
                "recommendation": "Cleanup Candidate",
                "reason": [
                    f"Old {category.lower()} email.",
                    f"Received {age} days ago.",
                    "Eligible for cleanup under the "
                    "current cleanup policy."
                ],
                "age_days": age
            }

        return {
            "recommendation": "Review",
            "reason": [
                f"Recent {category.lower()} email.",
                f"Only {age} days old."
            ],
            "age_days": age
        }

    # Social notifications are not automatically deleted.
    if category == "Social":
        return {
            "recommendation": "Review",
            "reason": [
                "Social notification requires review "
                "before cleanup."
            ],
            "age_days": age
        }

    # Other uncertain messages are protected.
    if category in REVIEW_CATEGORIES:
        return {
            "recommendation": "Keep",
            "reason": [
                "Category is not approved for automatic cleanup."
            ],
            "age_days": age
        }

    # Default protection.
    return {
        "recommendation": "Keep",
        "reason": [
            "No clear reason to recommend cleanup."
        ],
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
