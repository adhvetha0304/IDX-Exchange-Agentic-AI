import smtplib
from email.message import EmailMessage


def deliver_local(queue, draft_id, port):
    if not isinstance(port, int) or not 1024 <= port <= 65535:
        raise ValueError("Invalid SMTP port.")

    with queue.lock:
        draft = queue.drafts.get(draft_id)

        if draft is None:
            raise ValueError("Draft not found.")

        if draft["status"] != "approved":
            raise PermissionError("Email approval is required.")

        if draft["sent"]:
            raise RuntimeError("Email has already been sent.")

        if not draft["to"].lower().endswith("@example.test"):
            raise PermissionError("Only synthetic test recipients are permitted.")

        message = EmailMessage()
        message["From"] = "idx@example.test"
        message["To"] = draft["to"]
        message["Subject"] = draft["subject"]
        message.set_content(draft["body"])

        with smtplib.SMTP("127.0.0.1", port, timeout=5) as smtp:
            refused = smtp.send_message(message)
            if refused:
                raise RuntimeError("Recipient rejected.")

        draft["sent"] = True
        draft["status"] = "sent"

        return {
            "draftId": draft_id,
            "status": "sent",
            "sent": True,
            "transport": "local_test"
        }
