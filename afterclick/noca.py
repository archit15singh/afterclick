"""NOCA browser controller client. Only the local synthetic site is navigable."""
import base64
import json
import os
from pathlib import Path
import ssl
import time
from urllib.request import Request, urlopen


class Browser:
    def __init__(self):
        self.context = ssl.create_default_context(cafile=os.environ["NOCA_SERVICE_TLS_CA_FILE"])
        self.token = Path(os.environ["NOCA_SERVICE_AUTH_TOKEN_FILE"]).read_text().strip()
        self.session = {}

    def call(self, route, **payload):
        req = Request("https://localhost:8001/" + route,
                      json.dumps({**self.session, **payload}).encode(),
                      {"Content-Type": "application/json", "Authorization": "Bearer " + self.token})
        with urlopen(req, context=self.context, timeout=60) as res:
            result = json.load(res)
        if result.get("success") is False:
            raise RuntimeError("NOCA rejected " + route)
        return result

    def __enter__(self):
        self.session["session_id"] = self.call("session/initiate")["session_id"]
        return self

    def __exit__(self, *args):
        self.call("session/cleanup")

    def visit(self, url):
        if not url.startswith("http://127.0.0.1:"):
            raise ValueError("expected local fixture")
        self.url = url
        self.call("navigation/go_to_url", url=url)

    def observe(self, path):
        for _ in range(5):
            state = self.call("state/get_current_state")
            result = state["result"]
            if result.get("url") == self.url and "Booking history" in result["interactive_elements"]:
                break
            time.sleep(.25)
        else:
            raise RuntimeError("booking fixture not ready")
        if state.get("screenshot"):
            path.write_bytes(base64.b64decode(state["screenshot"].split(",")[-1]))
        return result["interactive_elements"]

    def click(self, index):
        self.call("interaction/click_element", index=index)
