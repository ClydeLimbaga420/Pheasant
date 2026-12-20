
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
        "you have been selected",
        "you have won",
        "lottery winner",
        "urgent response needed",
        "verify your account immediately",
        "suspended account",
        "wire transfer",
        "bitcoin investment"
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
        "employment",
        "job offer",
        "contract",
        "personal message",
        "family",
        "appointment",
        "medical",
        "hospital",
        "doctor",
        "tax",
        "legal notice"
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
        "purchase confirmation",
        "shipping confirmation",
        "your order",
        "payment confirmation",
        "two-factor",
        "2fa",
        "confirm your email"
    ],

    "Newsletters": [
        "newsletter",
        "weekly digest",
        "monthly digest",
        "weekly roundup",
        "monthly roundup",
        "mailing list",
        "edition of our newsletter",
        "top stories",
        "editors picks",
        "editor's picks",
        "this week in",
        "your weekly",
        "daily briefing",
        "morning briefing"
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
        "tagged you",
        "shared a post",
        "replied to your",
        "people you may know",
        "is now following"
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
        "clearance sale",
        "last chance",
        "don't miss",
        "dont miss",
        "deal of the day",
        "limited time",
        "free shipping",
        "percent off",
        "% off"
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
    "clinic",
    "registrar",
    "hr@",
    "billing@",
    "support@"
]

PROMO_SENDER_TERMS = [
    "noreply",
    "no-reply",
    "donotreply",
    "do-not-reply",
    "newsletter",
    "marketing",
    "promo",
    "promotions",
    "deals",
    "offers",
    "news@",
    "updates@",
    "hello@",
    "info@"
]


def contains_keyword(text, keywords):
    """Check for keywords and phrases without partial-word matches."""

    for keyword in keywords:
        pattern = r"(?<!\w)" + re.escape(keyword.lower()) + r"(?!\w)"

        if re.search(pattern, text):
            return True

    return False


def sender_matches(sender, terms):
    sender = str(sender or "").lower()
    return any(term in sender for term in terms)


def is_bulk_message(content, sender):
    sender = str(sender or "").lower()
    bulk_signals = [
        "unsubscribe",
        "manage preferences",
        "email preferences",
        "view in browser",
        "view this email in your browser",
        "mailing list",
        "you are receiving this",
        "you received this",
        "opt out"
    ]

    if any(signal in content for signal in bulk_signals):
        return True

    if sender_matches(sender, PROMO_SENDER_TERMS):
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

    labels = set(email.get("labels", []))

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

    if sender_matches(sender, IMPORTANT_SENDER_TERMS):
        return "Important"

    # Suspicious messages are not automatically cleaned.
    if contains_keyword(content, KEYWORDS["Potential Spam"]):
        return "Potential Spam"

    # Trust Gmail category labels when no important/safety
    # signal was found.
    if "CATEGORY_SOCIAL" in labels:
        return "Social"
    if "CATEGORY_PROMOTIONS" in labels:
        return "Promotions"
    if "CATEGORY_UPDATES" in labels:
        return "Updates"
    if "CATEGORY_FORUMS" in labels:
        return "Newsletters"

    # Newsletter signals.
    if contains_keyword(content, KEYWORDS["Newsletters"]):
        return "Newsletters"

    # Social notifications.
    if contains_keyword(content, KEYWORDS["Social"]):
        return "Social"

    # Promotional messages.
    if contains_keyword(content, KEYWORDS["Promotions"]):
        return "Promotions"

    # Bulk automated mail is usually low-value; treat as
    # newsletter/promo-like rather than "Important".
    if is_bulk_message(content, sender):
        if "offer" in content or "sale" in content or "deal" in content:
            return "Promotions"
        return "Newsletters"

    return "Uncertain"


def classify_emails(emails):
    """Classify all scanned emails."""

    results = []

    for email in emails:
        category = classify_email(email)

        email["category"] = category
        results.append(email)

    return results
