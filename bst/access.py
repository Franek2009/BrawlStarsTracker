"""Owner-run anonymous checks. No cookies, redirects or response bodies."""
import argparse
import http.client
import re
import ssl
from urllib.parse import urlsplit

from .model import require
from .release import ASSETS


def check(project, team, previews):
    for label in [project,team,*previews]:
        require(re.fullmatch(r"[a-z0-9][a-z0-9-]{0,62}", label))
    require(previews)
    for prefix in ["", *(p+"." for p in previews)]:
        host = prefix+project+".pages.dev"
        for path in ["/", "/data.json", *("/"+name for name in ASSETS if not name.startswith("."))]:
            conn = http.client.HTTPSConnection(host, timeout=10, context=ssl.create_default_context())
            try:
                conn.request("GET",path,headers={"Cache-Control":"no-cache"})
                res = conn.getresponse()
                location = urlsplit(res.getheader("Location") or "")
                require(res.status in (302,303,307) and location.scheme=="https" and
                        location.netloc==team+".cloudflareaccess.com" and
                        location.path.startswith("/cdn-cgi/access/login/"))
            finally:
                conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("project")
    parser.add_argument("team")
    parser.add_argument("previews", nargs="+")
    args = parser.parse_args()
    try:
        check(args.project, args.team, args.previews)
    except Exception:
        raise SystemExit("Access check failed. Keep live publishing disabled.") from None
    print("Anonymous requests redirected to Access. Check authorized sessions separately.")
