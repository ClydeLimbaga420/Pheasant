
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
    "Promotions": [
        "sale", "discount", "promo", "offer",
        "limited time", "coupon", "buy now",
        "shop now", "deal"
    ],

    "Social": [
        "facebook", "instagram", "tiktok",
        "linkedin", "twitter", "followed you",
        "mentioned you", "friend request"
    ],

    "Updates": [
        "receipt", "invoice", "order confirmation",
        "verification code", "password reset",
        "payment received", "delivery update",
        "transaction"
    ],

    "Newsletters": [
        "newsletter", "unsubscribe",
        "weekly digest", "monthly update",
        "mailing list"
    ],

    "Potential Spam": [
        "claim your prize", "you won",
        "urgent action required",
        "send your password", "claim reward",
        "free money"
    ]
}


def classify_email(email):
    subject = email.get("subject", "").lower()
    sender = email.get("sender_email", "").lower()
    body = email.get("body", "").lower()
    snippet = email.get("snippet", "").lower()

    content = f"{subject} {sender} {body} {snippet}"

    # Check for potentially suspicious messages first
    if any(word in content for word in KEYWORDS["Potential Spam"]):
        return "Potential Spam"

    # Check other categories
    for category in [
        "Promotions",
        "Social",
        "Updates",
        "Newsletters"
    ]:
        if any(word in content for word in KEYWORDS[category]):
            return category

    # Detect emails that look personally important
    important_words = [
        "school", "professor", "teacher",
        "meeting", "deadline", "application",
        "interview", "project", "work",
        "urgent", "important"
    ]

    if any(word in content for word in important_words):
        return "Important"

    return "Uncertain"


def classify_emails(emails):
    results = []

    for email in emails:
        category = classify_email(email)

        email["category"] = category
        results.append(email)

    return results
