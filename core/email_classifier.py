
import re


CATEGORIES = {
    "Important": [],
    "Promotions": [],
    "Social": [],
    "Updates": [],
    "Newsletters": [],
    "Potential Spam": [],
    "Uncertain": []
}


KEYWORDS = {
    "Potential Spam": [
        "claim your prize",
        "you won a prize",
        "claim reward",
        "free money",
        "send your password",
        "share your password",
        "guaranteed earnings",
        "you have been selected"
    ],

    "Important": [
        "school",
        "university",
        "college",
        "professor",
        "teacher",
        "assignment",
        "examination",
        "exam schedule",
        "class schedule",
        "meeting",
        "deadline",
        "application",
        "interview",
        "project",
        "work",
        "employment",
        "job offer",
        "contract",
        "personal message",
        "family",
        "appointment"
    ],

    "Updates": [
        "receipt",
        "invoice",
        "order confirmation",
        "verification code",
        "one-time password",
        "password reset",
        "payment received",
        "delivery update",
        "transaction",
        "bank statement",
        "billing statement",
        "security alert",
        "login alert",
        "account activity",
        "subscription renewal",
        "purchase confirmation"
    ],

    "Newsletters": [
        "newsletter",
        "weekly digest",
        "monthly digest",
        "weekly roundup",
        "monthly roundup",
        "mailing list",
        "edition of our newsletter"
    ],

    "Social": [
        "facebook",
        "instagram",
        "tiktok",
        "linkedin",
        "twitter",
        "x.com",
        "followed you",
        "mentioned you",
        "friend request",
        "new follower",
        "liked your post",
        "commented on your post",
        "tagged you"
    ],

    "Promotions": [
        "sale",
        "discount",
        "promo code",
        "special offer",
        "limited time offer",
        "coupon",
        "buy now",
        "shop now",
        "exclusive deal",
        "flash sale",
        "save up to",
        "seasonal offer",
        "clearance sale"
    ]
}


IMPORTANT_SENDER_TERMS = [
    "school",
    "university",
    "college",
    "bank",
    "government",
    "gov.ph",
    "hospital",
    "clinic"
]


def contains_keyword(text, keywords):
    """Check for keywords and phrases without partial-word matches."""

    for keyword in keywords:
        pattern = r"(?<!\w)" + re.escape(keyword.lower()) + r"(?!\w)"

        if re.search(pattern, text):
            return True

    return False


def classify_email(email):
    """Classify an email using conservative keyword rules."""

    subject = str(email.get("subject", "")).lower()
    sender = str(email.get("sender_email", "")).lower()
    sender_name = str(email.get("sender_name", "")).lower()
    body = str(email.get("body", "")).lower()
    snippet = str(email.get("snippet", "")).lower()

    content = " ".join([
        subject,
        sender,
        sender_name,
        snippet,
        body
    ])

    labels = email.get("labels", [])

    # Gmail's own personal-category label is a useful
    # additional protection signal.
    if "CATEGORY_PERSONAL" in labels:
        return "Important"

    # Never classify obvious transactional or security
    # messages as promotional cleanup candidates.
    if contains_keyword(content, KEYWORDS["Updates"]):
        return "Updates"

    # Protect likely school, employment, and personal messages.
    if contains_keyword(content, KEYWORDS["Important"]):
        return "Important"

    if any(term in sender for term in IMPORTANT_SENDER_TERMS):
        return "Important"

    # Suspicious messages are not automatically cleaned.
    if contains_keyword(content, KEYWORDS["Potential Spam"]):
        return "Potential Spam"

    # Newsletter signals.
    if contains_keyword(content, KEYWORDS["Newsletters"]):
        return "Newsletters"

    # Social notifications.
    if contains_keyword(content, KEYWORDS["Social"]):
        return "Social"

    # Promotional messages.
    if contains_keyword(content, KEYWORDS["Promotions"]):
        return "Promotions"

    return "Uncertain"


def classify_emails(emails):
    """Classify all scanned emails."""

    results = []

    for email in emails:
        category = classify_email(email)

        email["category"] = category
        results.append(email)

    return results
