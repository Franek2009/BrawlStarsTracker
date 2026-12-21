"""Only the sync command calls this module."""
import http.client
import json
import os
import ssl
import time
from email.utils import parsedate_to_datetime
from pathlib import Path
from urllib.parse import quote

from .model import tags, require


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


def collect(tracked):
    tags(tracked, live=True)
    token = (Path(os.environ["CREDENTIALS_DIRECTORY"]) / "bst").read_text().strip()
    require(len(token) >= 20 and token.isascii() and token.isprintable())
    result = {"tags": tracked, "catalog": get("brawlers", token), "profiles": [], "logs": []}
    limited = False
    for tag in tracked:
        path = "players/" + quote(tag, safe="")
        for key, url in (("profiles", path), ("logs", path + "/battlelog")):
            value = None
            if not limited:
                try:
                    value = get(url, token)
                except Failure as error:
                    if str(error) in ("HTTP 401", "HTTP 403"):
                        raise
                    limited = str(error) == "HTTP 429"
                except (ValueError, UnicodeError):
                    pass
            result[key].append(value)
    require(token not in json.dumps(result, ensure_ascii=False))
    return result
