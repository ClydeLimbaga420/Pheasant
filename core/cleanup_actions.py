def trash_messages(service, message_ids):
    results = {"trashed": [], "failed": []}

    for message_id in message_ids:
        try:
            service.users().messages().trash(
                userId="me",
                id=message_id
            ).execute()
            results["trashed"].append(message_id)
        except Exception as error:
            results["failed"].append({
                "id": message_id,
                "error": str(error)
            })

    return results


def untrash_messages(service, message_ids):
    results = {"restored": [], "failed": []}

    for message_id in message_ids:
        try:
            service.users().messages().untrash(
                userId="me",
                id=message_id
            ).execute()
            results["restored"].append(message_id)
        except Exception as error:
            results["failed"].append({
                "id": message_id,
                "error": str(error)
            })

    return results
