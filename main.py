
from core.gmail_client import connect_gmail
from core.email_scanner import scan_emails


def main():
    print("=" * 50)
    print("                 PHEASANT AI")
    print("               EMAIL SCANNER")
    print("=" * 50)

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

        print("\n" + "=" * 50)
        print("             SCAN RESULTS")
        print("=" * 50)

        for index, email in enumerate(emails, start=1):
            print(f"\nEmail #{index}")
            print("Sender:", email["sender_name"] or email["sender_email"])
            print("Email:", email["sender_email"])
            print("Subject:", email["subject"])
            print("Date:", email["date"])
            print("Preview:", email["snippet"][:120])
            print("Labels:", ", ".join(email["labels"]))

        print("\n" + "=" * 50)
        print("PHEASANT SCAN COMPLETED")
        print("Emails scanned:", len(emails))
        print("No emails were modified or deleted.")
        print("=" * 50)

    except Exception as error:
        print("\n[PHEASANT ERROR]", error)


if __name__ == "__main__":
    main()
