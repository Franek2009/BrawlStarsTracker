"""Only the sync command calls this module."""
import http.client
import json
import os
import ssl
import time
from email.utils import parsedate_to_datetime
from pathlib import Path
from urllib.parse import quote

from .model import TAGS, require


class Failure(Exception):
    pass


def delay(value, attempt):
    if value:
        try:
            return max(0, int(value) if value.isdigit() else parsedate_to_datetime(value).timestamp() - time.time())
        except (ValueError, TypeError, OverflowError):
            pass
    return 2 ** attempt


def get(path, token):
    for attempt in range(3):
        wait = 2 ** attempt
        conn = http.client.HTTPSConnection("api.brawlstars.com", timeout=12, context=ssl.create_default_context())
        try:
            conn.request("GET", "/v1/" + path, headers={"Authorization": "Bearer " + token})
            res = conn.getresponse()
            if res.status == 200:
                data = res.read(8_388_609)
                require(len(data) <= 8_388_608 and token.encode() not in data)
                return json.loads(data)
            if res.status != 429 and res.status < 500:
                raise Failure(f"HTTP {res.status}")
            wait = delay(res.getheader("Retry-After"), attempt)
            if wait > 60 or attempt == 2:
                raise Failure(f"HTTP {res.status}")
        except (OSError, http.client.HTTPException):
            if attempt == 2:
                raise Failure("Network failure") from None
        finally:
            conn.close()
        time.sleep(wait)


def collect():
    token = (Path(os.environ["CREDENTIALS_DIRECTORY"]) / "bst").read_text().strip()
    require(len(token) >= 20 and token.isascii() and token.isprintable())
    result = {"catalog": get("brawlers", token), "profiles": [], "logs": []}
    for tag in TAGS:
        path = "players/" + quote(tag, safe="")
        result["profiles"].append(get(path, token))
        result["logs"].append(get(path + "/battlelog", token))
    require(token not in json.dumps(result, ensure_ascii=False))
    return result
