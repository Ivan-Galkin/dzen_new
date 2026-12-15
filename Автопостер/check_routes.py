"""Read-only channel checks. Do not expose invitations, updates or private IDs."""
import os
from contextlib import redirect_stdout
from io import StringIO
import destinations as d
import poster as p
from cloud_pilot import max_api


def audit(service):
    if service=="telegram":
        api = p.build_opener(p.NoRedirect())
        token = os.environ["PILOT_TG"]
        bot = p.request(api,"https://api.telegram.org/bot"+token+"/getMe")["result"]
    else:
        api = max_api()
        token = os.environ["PILOT_MAX"]
        bot = p.request(api,p.MAX+"/me",headers={"Authorization":token})
    try:
        found = d.discover(api, service, token)
    except Exception:
        found = {}
    for code, row in d.defaults().items():
        dest = row[service]
        if dest == d.AUTO:
            ids = [cid for cid,chat in found.items() if d.matches(service,code,chat)]
            if len(ids)!=1:
                candidate = any(d.title_only(service,code,c) for c in found.values())
                print("route",service,code,"title-only" if candidate else "manual-id")
                continue
            dest=ids[0]
        try:
            with redirect_stdout(StringIO()):
                p.connect(api, service, credentials=(token,bot), destination=dest)
            print("route",service,code,"ready")
        except Exception as exc:
            print("route",service,code,p.error(exc))


if __name__ == "__main__":
    for service in ("telegram","max"):
        try:
            audit(service)
        except Exception as exc:
            print("route",service,p.error(exc))
