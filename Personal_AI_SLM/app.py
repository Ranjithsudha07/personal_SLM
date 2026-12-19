import json
import logging
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import socket
from urllib.parse import urlparse

from config import PROFILE_PATH


ROOT_DIR = Path(__file__).resolve().parent
WEB_DIR = ROOT_DIR / "web"
MAX_REQUEST_SIZE = 8_192


class PersonalAIHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        path = urlparse(self.path).path

        if path == "/api/profile":
            self._send_profile()
            return
        if path == "/api/status":
            from assistant import _model_is_available

            mode = "qwen" if _model_is_available() else "profile"
            self._send_json({"mode": mode, "ready": True})
            return

        static_files = {
            "/": ("index.html", "text/html; charset=utf-8"),
            "/styles.css": ("styles.css", "text/css; charset=utf-8"),
            "/app.js": ("app.js", "text/javascript; charset=utf-8"),
        }
        asset = static_files.get(path)
        if asset is None:
            self._send_json({"error": "Not found."}, status=404)
            return

        filename, content_type = asset
        try:
            content = (WEB_DIR / filename).read_bytes()
        except OSError:
            logging.exception("Could not read website asset: %s", filename)
            self._send_json({"error": "The website files could not be loaded."}, status=500)
            return

        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(content)))
        self.end_headers()
        self.wfile.write(content)

    def do_POST(self):
        if urlparse(self.path).path != "/api/chat":
            self._send_json({"error": "Not found."}, status=404)
            return

        try:
            content_length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            self._send_json({"error": "Invalid request size."}, status=400)
            return

        if content_length <= 0 or content_length > MAX_REQUEST_SIZE:
            self._send_json({"error": "The request must be between 1 byte and 8 KB."}, status=413)
            return

        try:
            payload = json.loads(self.rfile.read(content_length))
        except (json.JSONDecodeError, UnicodeDecodeError):
            self._send_json({"error": "Send a valid JSON request."}, status=400)
            return

        question = payload.get("question") if isinstance(payload, dict) else None
        if not isinstance(question, str) or not question.strip():
            self._send_json({"error": "Enter a question before sending."}, status=400)
            return
        if len(question) > 2_000:
            self._send_json({"error": "Questions must be 2,000 characters or fewer."}, status=400)
            return

        try:
            from assistant import generate_answer

            answer = generate_answer(question.strip())
        except (OSError, RuntimeError, ValueError) as error:
            logging.exception("Personal AI could not answer the request")
            self._send_json({"error": str(error)}, status=503)
            return

        self._send_json({"answer": answer})

    def _send_profile(self):
        try:
            with open(PROFILE_PATH, "r", encoding="utf-8") as file:
                profile = json.load(file)
        except (OSError, json.JSONDecodeError):
            logging.exception("Could not read the personal profile")
            self._send_json({"error": "The profile could not be loaded."}, status=500)
            return

        self._send_json(profile)

    def _send_json(self, payload, status=200):
        content = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(content)))
        self.end_headers()
        self.wfile.write(content)

    def log_message(self, format_string, *args):
        logging.info("%s - %s", self.address_string(), format_string % args)


def main():
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    server = ThreadingHTTPServer(("0.0.0.0", 8000), PersonalAIHandler)
    addresses = sorted({
        address[4][0]
        for address in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET)
        if not address[4][0].startswith("127.")
    })
    print("Ranjith AI is ready:")
    print("  This computer: http://127.0.0.1:8000")
    for address in addresses:
        print(f"  Same Wi-Fi:    http://{address}:8000")
    print("Press Ctrl+C to stop the server.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping Ranjith AI...")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
