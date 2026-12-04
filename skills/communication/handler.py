from threading import Lock
from formatting import format_for_whatsapp
from email_commands import EmailCommands


class WhatsAppHandler:

    def __init__(self, assistant, call_agent=None, smtp_port=None):
        self.assistant = assistant
        self.user_id = "idx-demo-user"
        self.lock = Lock()
        self.email = EmailCommands(assistant, call_agent, smtp_port=smtp_port) if call_agent is not None else None

    def scheduled_tick(self):
        with self.lock:
            if self.email is None:
                return {"drafts": [], "failures": 0, "sent": False}

            return self.email.scheduler.tick()

    def handle(self, message, user_id):
        if user_id != self.user_id:
            return "This session is not available."

        if not isinstance(message, str):
            return "Please send a text message."

        message = message.strip()

        if not 1 <= len(message) <= 500:
            return "Please enter a message between 1 and 500 characters."

        with self.lock:
            try:
                if self.email is not None:
                    draft = self.email.handle(message)
                    if draft is not None:
                        return draft
                result = self.assistant.handle(message)
                if message.casefold() == 'reset' and self.email is not None:
                    self.email = EmailCommands(self.assistant, self.email.service.call_agent, smtp_port=self.email.smtp_port)
                return format_for_whatsapp(result)
            except Exception:
                return "Sorry, I hit an issue. Please try again."
