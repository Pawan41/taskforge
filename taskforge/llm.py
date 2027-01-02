"""Call any OpenAI-compatible chat API. Set LLM_BASE_URL, LLM_API_KEY, LLM_MODEL."""
import json
import os
import time
import urllib.error
import urllib.request

WAITS = (5, 15, 30, 60)  # seconds between retries when the service is busy


def ask(prompt, model=None):
    base = os.environ["LLM_BASE_URL"].rstrip("/")
    body = {
        "model": model or os.environ["LLM_MODEL"],
        "messages": [{"role": "user", "content": prompt}],
    }
    req = urllib.request.Request(
        base + "/chat/completions",
        data=json.dumps(body).encode(),
        headers={
            "Authorization": "Bearer " + os.environ["LLM_API_KEY"],
            "Content-Type": "application/json",
        },
    )
    for wait in (*WAITS, None):
        try:
            with urllib.request.urlopen(req, timeout=300) as res:
                return json.load(res)["choices"][0]["message"]["content"]
        except urllib.error.HTTPError as error:
            if wait is None or error.code not in (429, 500, 502, 503, 504):
                raise
            time.sleep(wait)
        except TimeoutError:
            if wait is None:
                raise
            time.sleep(wait)


def parse_json(text):
    start, end = text.find("{"), text.rfind("}")
    if start < 0 or end < start:
        raise ValueError("The reply did not contain a JSON object.")
    return json.loads(text[start : end + 1])
