from threading import Lock
from formatting import format_for_whatsapp


class WhatsAppHandler:

    def __init__(self, assistant):
        self.assistant = assistant
        self.user_id = "idx-demo-user"
        self.lock = Lock()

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
                result = self.assistant.handle(message)
                return format_for_whatsapp(result)
            except Exception:
                return "Sorry, I hit an issue. Please try again."
