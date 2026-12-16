
from core.gmail_client import connect_gmail
from core.email_scanner import scan_emails
from core.email_classifier import classify_emails


def main():
    print("=" * 55)
    print("                  PHEASANT AI")
    print("             EMAIL INTELLIGENCE")
    print("=" * 55)

    try:
        print("\nConnecting to Gmail...")

        service = connect_gmail()

        profile = service.users().getProfile(
            userId="me"
        ).execute()

        print("\nConnected successfully!")
        print("Account:", profile["emailAddress"])

        emails = scan_emails(
            service,
            max_results=50
        )

        print("\n[PHEASANT] Analyzing emails...")

        classified_emails = classify_emails(emails)

        category_counts = {}

        for email in classified_emails:
            category = email["category"]

            category_counts[category] = (
                category_counts.get(category, 0) + 1
            )

        print("\n" + "=" * 55)
        print("              CLASSIFICATION RESULTS")
        print("=" * 55)

        for category, count in category_counts.items():
            print(f"{category:<20} : {count}")

        print("\n" + "=" * 55)
        print("                EMAIL DETAILS")
        print("=" * 55)

        for index, email in enumerate(classified_emails, start=1):
            print(f"\nEmail #{index}")
            print("Sender:", email["sender_name"] or email["sender_email"])
            print("Subject:", email["subject"])
            print("Category:", email["category"])
            print("Preview:", email["snippet"][:100])

        print("\n" + "=" * 55)
        print("           PHEASANT ANALYSIS COMPLETED")
        print("Emails analyzed:", len(classified_emails))
        print("No emails were modified or deleted.")
        print("=" * 55)

    except Exception as error:
        print("\n[PHEASANT ERROR]", error)


if __name__ == "__main__":
    main()
