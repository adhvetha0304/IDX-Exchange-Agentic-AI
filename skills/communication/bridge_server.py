import json
import hmac
import re
from http.server import BaseHTTPRequestHandler, HTTPServer

HOST = "127.0.0.1"
PORT = 18795


class Handler(BaseHTTPRequestHandler):
    def setup(self):
        super().setup()
        self.connection.settimeout(5)

    def reply(self, status, message):
        data = json.dumps({
            "response": message,
            "sent": False
        }, ensure_ascii=False).encode("utf-8")

        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def do_POST(self):
        if self.headers.get("Host") != f"{HOST}:{PORT}":
            return self.reply(403, "Invalid host.")

        supplied = self.headers.get("Authorization", "")
        expected = "Bearer " + self.server.token

        if not hmac.compare_digest(
            supplied.encode(), expected.encode()
        ):
            return self.reply(403, "Unauthorized.")

        if self.path != "/api/chat":
            return self.reply(404, "Not found.")

        if self.headers.get_content_type() != "application/json":
            return self.reply(415, "JSON required.")

        try:
            length = int(self.headers.get("Content-Length", "0"))

            if not 1 <= length <= 8192:
                raise ValueError()

            request = json.loads(self.rfile.read(length))

            if not isinstance(request, dict) or set(request) != {"message"}:
                raise ValueError()

            message = request["message"]

            if not isinstance(message, str) or not 1 <= len(message.strip()) <= 500:
                raise ValueError()

        except (ValueError, TypeError, TimeoutError):
            return self.reply(400, "Invalid request.")

        response = self.server.assistant.handle(
            message.strip(), "idx-demo-user"
        )

        if not isinstance(response, str) or not 1 <= len(response) <= 4000:
            return self.reply(500, "Invalid assistant response.")

        self.reply(200, response)

    def log_message(self, format, *args):
        pass


def create_server(assistant, token):
    if not isinstance(token, str) or not re.fullmatch(r"[a-f0-9]{64}", token):
        raise ValueError("Invalid bridge token.")

    server = HTTPServer((HOST, PORT), Handler)
    server.assistant = assistant
    server.token = token
    return server
