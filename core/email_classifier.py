
import re

from core.cloud_classifier import (
    classify_with_claude,
    get_api_key
)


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
        "bitcoin investment",
        "act now",
        "final warning",
        "congratulations you won"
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
        "confirm your email",
        "reset your password",
        "your receipt",
        "payment due",
        "due date"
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
        "morning briefing",
        "daily digest",
        "weekly update",
        "monthly update",
        "curated",
        "roundup",
        "in case you missed",
        "what's new",
        "whats new"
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
        "is now following",
        "new connection",
        "sent you a message",
        "posted a new"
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
        "% off",
        "off your",
        "special promotion",
        "promotional",
        "earn rewards",
        "cashback",
        "gift card",
        "new arrivals",
        "shop the",
        "order now",
        "book now",
        "join now",
        "sign up now",
        "get started",
        "upgrade now",
        "only today",
        "ends soon",
        "hurry",
        "best deals",
        "lowest price"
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
    "info@",
    "mail@",
    "email@",
    "notify@",
    "notification@",
    "notifications@",
    "digest@",
    "campaign@"
]

LOW_VALUE_DOMAINS = [
    "facebookmail.com",
    "linkedin.com",
    "quora.com",
    "pinterest.com",
    "medium.com",
    "spotify.com",
    "netflix.com",
    "youtube.com",
    "twitter.com",
    "x.com",
    "tiktok.com",
    "shopee",
    "lazada",
    "aliexpress",
    "temu",
    "shein",
    "grab.com",
    "foodpanda"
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


def count_keyword_hits(text, keywords):
    hits = 0
    for keyword in keywords:
        pattern = r"(?<!\w)" + re.escape(keyword.lower()) + r"(?!\w)"
        if re.search(pattern, text):
            hits += 1
    return hits


def get_sender_domain(sender):
    sender = str(sender or "").lower().strip()
    if "@" not in sender:
        return ""
    return sender.rsplit("@", 1)[-1].strip(" >")


def has_low_value_domain(sender):
    domain = get_sender_domain(sender)
    if not domain:
        return False
    return any(term in domain for term in LOW_VALUE_DOMAINS)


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
        "opt out",
        "update your preferences",
        "subscription preferences",
        "no longer wish to receive",
        "manage your subscriptions"
    ]

    if any(signal in content for signal in bulk_signals):
        return True

    if sender_matches(sender, PROMO_SENDER_TERMS):
        return True

    return False


def score_email_signals(email, content, sender):
    labels = set(email.get("labels", []))
    promo_hits = count_keyword_hits(content, KEYWORDS["Promotions"])
    newsletter_hits = count_keyword_hits(content, KEYWORDS["Newsletters"])
    social_hits = count_keyword_hits(content, KEYWORDS["Social"])
    update_hits = count_keyword_hits(content, KEYWORDS["Updates"])
    important_hits = count_keyword_hits(content, KEYWORDS["Important"])
    spam_hits = count_keyword_hits(content, KEYWORDS["Potential Spam"])

    promo_score = promo_hits * 2
    newsletter_score = newsletter_hits * 2
    social_score = social_hits * 2

    if "CATEGORY_PROMOTIONS" in labels:
        promo_score += 3
    if "CATEGORY_UPDATES" in labels and update_hits > 0:
        promo_score -= 1
    if "CATEGORY_FORUMS" in labels:
        newsletter_score += 2
    if "CATEGORY_SOCIAL" in labels:
        social_score += 3
    if "UNREAD" in labels and promo_hits == 0 and newsletter_hits == 0:
        promo_score -= 1

    if is_bulk_message(content, sender):
        promo_score += 2
        newsletter_score += 1
    if has_low_value_domain(sender):
        promo_score += 2
        newsletter_score += 1
    if sender_matches(sender, PROMO_SENDER_TERMS):
        promo_score += 1

    subject = str(email.get("subject", "")).lower()
    if re.search(r"\b\d{1,2}%\s*off\b", subject) or "%" in subject and "off" in subject:
        promo_score += 2
    if "unsubscribe" in content and promo_hits > 0:
        promo_score += 1
    if "unsubscribe" in content and newsletter_hits > 0:
        newsletter_score += 1

    return {
        "promo": promo_score,
        "newsletter": newsletter_score,
        "social": social_score,
        "updates": update_hits,
        "important": important_hits,
        "spam": spam_hits,
        "bulk": is_bulk_message(content, sender),
        "low_value_domain": has_low_value_domain(sender),
        "labels": labels
    }


def classify_email(email):
    """Classify an email using conservative rules plus lightweight scoring."""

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

    signals = score_email_signals(email, content, sender)
    labels = signals["labels"]

    # User-marked or Gmail-marked important mail must be protected.
    if "STARRED" in labels or "IMPORTANT" in labels or "CATEGORY_PERSONAL" in labels:
        return "Important"

    # Never classify obvious transactional or security
    # messages as promotional cleanup candidates.
    if signals["updates"] > 0 or "CATEGORY_UPDATES" in labels:
        if signals["important"] == 0 and signals["promo"] < 4 and signals["newsletter"] < 4:
            return "Updates"

    # Protect likely school, employment, and personal messages.
    if signals["important"] > 0 or sender_matches(sender, IMPORTANT_SENDER_TERMS):
        return "Important"

    # Suspicious messages are not automatically cleaned.
    if signals["spam"] > 0:
        return "Potential Spam"

    # Strong category labels can be trusted when no safety signal won.
    if "CATEGORY_SOCIAL" in labels:
        return "Social"
    if "CATEGORY_PROMOTIONS" in labels:
        return "Promotions"
    if "CATEGORY_FORUMS" in labels:
        return "Newsletters"

    # Score-based decisions catch obvious marketing/newsletters
    # that don't use the old exact phrases.
    if signals["promo"] >= 3 and signals["promo"] >= signals["newsletter"]:
        return "Promotions"
    if signals["newsletter"] >= 3 and signals["newsletter"] > signals["promo"]:
        return "Newsletters"
    if signals["social"] >= 2:
        return "Social"

    # Bulk automated mail is usually low-value; classify it
    # as promo/newsletter instead of leaving it uncertain.
    if signals["bulk"] or signals["low_value_domain"]:
        if signals["promo"] >= signals["newsletter"]:
            return "Promotions"
        return "Newsletters"

    return "Uncertain"


SAFE_HEURISTIC_CATEGORIES = {
    "Important",
    "Updates",
    "Potential Spam"
}

LOW_VALUE_CATEGORIES = {
    "Promotions",
    "Newsletters",
    "Social"
}

PROTECTED_LABELS = {
    "STARRED",
    "IMPORTANT",
    "CATEGORY_PERSONAL"
}


def classify_emails(emails, use_cloud=True):
    """Classify all scanned emails, using Claude when configured."""

    results = []

    for email in emails:
        email["category"] = classify_email(email)
        email["ai_provider"] = "heuristic"
        results.append(email)

    if not use_cloud or not results or not get_api_key():
        return results

    try:
        predictions = classify_with_claude(
            results,
            set(CATEGORIES)
        )
    except Exception as error:
        print(
            f"[PHEASANT] Claude classification failed, "
            f"using heuristic results: {error}"
        )
        return results

    applied = 0

    for index, email in enumerate(results):
        prediction = predictions.get(str(index))

        if not prediction:
            continue

        labels = set(email.get("labels", []))
        if labels.intersection(PROTECTED_LABELS):
            continue

        category = prediction["category"]

        if (
            email["category"] in SAFE_HEURISTIC_CATEGORIES
            and category in LOW_VALUE_CATEGORIES
        ):
            continue

        email["category"] = category
        email["ai_provider"] = "anthropic"
        email["ai_reason"] = prediction["reason"]
        applied += 1

    print(
        f"[PHEASANT] Claude classification applied to "
        f"{applied}/{len(results)} emails."
    )

    return results
