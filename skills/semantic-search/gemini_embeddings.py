import json
import urllib.request
import urllib.error

from vector_store import validate_vector

MODEL = "gemini-embedding-001"
DIMENSIONS = 1536


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def get_embedding(text, api_key=None, task_type="RETRIEVAL_DOCUMENT", *, authorized=False):
    if authorized is not True:
        raise RuntimeError("External embedding requests are disabled.")

    if not isinstance(text, str) or not text.strip():
        raise ValueError("Embedding input must be nonempty text.")

    if not isinstance(api_key, str) or not api_key.strip():
        raise RuntimeError("An approved internship API key is required.")

    if task_type not in ("RETRIEVAL_DOCUMENT", "RETRIEVAL_QUERY"):
        raise ValueError("Invalid embedding task type.")

    payload = {
        "model": f"models/{MODEL}",
        "content": {
            "parts": [
                {"text": text.replace("\n", " ").strip()[:8000]}
            ]
        },
        "taskType": task_type,
        "outputDimensionality": DIMENSIONS
    }

    request = urllib.request.Request(
        f"https://generativelanguage.googleapis.com/v1beta/models/{MODEL}:embedContent",
        data=json.dumps(payload).encode(),
        headers={
            "Content-Type": "application/json",
            "x-goog-api-key": api_key.strip()
        },
        method="POST"
    )

    opener = urllib.request.build_opener(
        urllib.request.ProxyHandler({}),
        NoRedirect()
    )

    try:
        with opener.open(request, timeout=30) as response:
            result = json.load(response)
    except urllib.error.HTTPError as error:
        raise RuntimeError(f"Gemini API returned HTTP {error.code}") from None

    vector = result["embedding"]["values"]
    validate_vector(vector)

    return vector
