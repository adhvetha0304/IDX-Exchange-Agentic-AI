from uuid import uuid4
from copy import deepcopy
from threading import Lock

from email_templates import valid_recipient


class EmailQueue:

    def __init__(self):
        self.drafts = {}
        self.lock = Lock()

    def add(self, draft):
        if not valid_recipient(draft.get("to")):
            raise ValueError("Invalid recipient.")

        if draft.get("status") != "pending_approval":
            raise ValueError("Invalid draft status.")

        if draft.get("sent") is not False:
            raise ValueError("Invalid delivery status.")

        if draft.get("requiresApproval") is not True:
            raise ValueError("Approval is required.")

        for key, limit in [("subject", 200), ("body", 12000)]:
            value = draft.get(key)

            if not isinstance(value, str) or not value.strip():
                raise ValueError("Invalid email content.")

            if len(value) > limit:
                raise ValueError("Email content is too long.")

        if "\n" in draft["subject"] or "\r" in draft["subject"]:
            raise ValueError("Invalid subject.")

        with self.lock:
            if len(self.drafts) >= 100:
                raise RuntimeError("Email queue is full.")

            draft_id = uuid4().hex

            self.drafts[draft_id] = {
                "draftId": draft_id,
                "type": draft.get("type"),
                "to": draft["to"],
                "subject": draft["subject"],
                "body": draft["body"],
                "status": "pending_approval",
                "requiresApproval": True,
                "sent": False
            }

            return deepcopy(self.drafts[draft_id])

    def preview(self, draft_id):
        with self.lock:
            if draft_id not in self.drafts:
                raise ValueError("Draft not found.")

            return deepcopy(self.drafts[draft_id])

    def review(self, draft_id, decision):
        if decision not in ("approve", "reject"):
            raise ValueError("Invalid review decision.")

        with self.lock:
            if draft_id not in self.drafts:
                raise ValueError("Draft not found.")

            draft = self.drafts[draft_id]

            if draft["status"] != "pending_approval":
                raise ValueError("This draft has already been reviewed.")

            draft["status"] = (
                "approved" if decision == "approve" else "rejected"
            )

            draft["sent"] = False

            return deepcopy(draft)

    def delivery_preview(self, draft_id):
        draft = self.preview(draft_id)

        if draft["status"] != "approved":
            raise PermissionError("Email approval is required.")

        return {
            "status": "delivery_disabled",
            "draftId": draft_id,
            "to": draft["to"],
            "subject": draft["subject"],
            "body": draft["body"],
            "sent": False
        }
