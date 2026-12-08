"""Sets up a fresh Jellyfin server with a restricted user, then measures what that user gets from search."""
import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid

JELLYFIN = "http://jellyfin:8096"
SEMANTIC = "http://semantic:8080"
VARIANT = os.environ["VARIANT"]
CUTOFF = 20  # seconds the client is willing to wait
REPEATS = 3
PASSWORD = "local-eval-only"  # throwaway accounts on a throwaway server


def call(method, url, body=None, token=None, timeout=60):
    auth = 'MediaBrowser Client="eval", Device="eval", DeviceId="eval-%s", Version="1.0"' % (token or "anon")[:8]
    if token:
        auth += ', Token="%s"' % token
    request = urllib.request.Request(url, method=method, headers={"Authorization": auth, "Content-Type": "application/json"})
    data = None if body is None else json.dumps(body).encode()
    with urllib.request.urlopen(request, data, timeout=timeout) as response:
        raw = response.read()
        return json.loads(raw) if raw else None


def wait_for(check, seconds=240):
    end = time.time() + seconds
    while True:
        try:
            value = check()
            if value:
                return value
        except (urllib.error.URLError, ConnectionError, TimeoutError):
            pass
        if time.time() > end:
            raise SystemExit("timed out waiting for the server")
        time.sleep(2)


def login(name):
    reply = call("POST", JELLYFIN + "/Users/AuthenticateByName", {"Username": name, "Pw": PASSWORD})
    return reply["AccessToken"], reply["User"]["Id"]


def setup():
    wait_for(lambda: call("GET", JELLYFIN + "/System/Info/Public").get("Version"))
    wait_for(lambda: call("GET", JELLYFIN + "/Startup/User"))
    call("POST", JELLYFIN + "/Startup/Configuration", {"UICulture": "en-US", "MetadataCountryCode": "US", "PreferredMetadataLanguage": "en"})
    call("POST", JELLYFIN + "/Startup/User", {"Name": "admin", "Password": PASSWORD})
    call("POST", JELLYFIN + "/Startup/Complete")
    admin, _ = login("admin")

    off = [{"Type": "Movie", "MetadataFetchers": [], "ImageFetchers": []}]
    for name in ("family", "private"):
        query = urllib.parse.urlencode({"name": name, "collectionType": "movies", "paths": "/media/" + name, "refreshLibrary": "true"})
        call("POST", JELLYFIN + "/Library/VirtualFolders?" + query, {"LibraryOptions": {"TypeOptions": off}}, admin)

    call("POST", JELLYFIN + "/Library/Refresh", token=admin)

    def movies():
        items = call("GET", JELLYFIN + "/Items?recursive=true&includeItemTypes=Movie&fields=Path", token=admin)["Items"]
        return items if len(items) == 125 else None

    items = wait_for(movies)

    def idle():
        tasks = call("GET", JELLYFIN + "/ScheduledTasks", token=admin)
        return all(t["State"] == "Idle" for t in tasks if t["Key"] == "RefreshLibrary")

    time.sleep(5)
    wait_for(idle)

    folders = {f["Name"]: f["ItemId"] for f in call("GET", JELLYFIN + "/Library/VirtualFolders", token=admin)}
    kid = call("POST", JELLYFIN + "/Users/New", {"Name": "kid", "Password": PASSWORD}, admin)
    policy = dict(kid["Policy"], EnableAllFolders=False, EnabledFolders=[folders["family"]])
    call("POST", JELLYFIN + "/Users/%s/Policy" % kid["Id"], policy, admin)
    return items


def ranking(items, scores_from):
    return [{"id": str(uuid.UUID(item["Id"])), "score": round(scores_from - n * 0.001, 3)} for n, item in enumerate(items)]


def main():
    items = setup()
    # Name items after their folder, so the script does not depend on how the server parses titles.
    by_name = {item["Path"].split("/")[-2].removesuffix(" (2020)"): item for item in items}
    print("sample titles:", sorted(i["Name"] for i in items)[:3], sorted(i["Name"] for i in items)[-3:])
    private = sorted((i for i in items if "/media/private/" in i["Path"]), key=lambda i: i["Name"])
    family = sorted((i for i in items if "/media/family/" in i["Path"]), key=lambda i: i["Name"])
    private_ids = {i["Id"] for i in private}

    mixed = [by_name[n] for n in ("Vault Reel 001", "Paper Boats", "Harbor Secrets", "Garden Clock", "Vault Reel 002", "Winter Kite")]
    wait_for(lambda: call("PUT", SEMANTIC + "/mode/healthy") is None and True)
    call("PUT", SEMANTIC + "/ranking", {"mixed": ranking(mixed, 0.9), "crowded": ranking(private + family, 0.9)})

    token, kid = login("kid")
    visible = call("GET", JELLYFIN + "/Items?userId=%s&recursive=true&includeItemTypes=Movie" % kid, token=token)["Items"]
    assert len(visible) == 5 and not private_ids & {i["Id"] for i in visible}, "restricted user setup is wrong"

    def search(endpoint, term, limit):
        if endpoint == "Items":
            url = "/Items?userId=%s&searchTerm=%s&recursive=true&includeItemTypes=Movie&limit=%d" % (kid, term, limit)
        else:
            url = "/Search/Hints?userId=%s&searchTerm=%s&includeItemTypes=Movie&limit=%d" % (kid, term, limit)
        started = time.time()
        try:
            reply = call("GET", JELLYFIN + url, token=token, timeout=CUTOFF)
        except (TimeoutError, urllib.error.URLError) as error:
            if "timed out" not in str(error):
                raise
            return {"answered": False, "seconds": round(time.time() - started, 1)}
        found = reply["Items"] if endpoint == "Items" else reply["SearchHints"]
        ids = {i.get("Id") or i.get("ItemId") for i in found}
        return {
            "answered": True,
            "seconds": round(time.time() - started, 1),
            "private": len(ids & private_ids),
            "family": len(ids - private_ids),
        }

    rows = []
    cases = [("healthy", "mixed", 24), ("healthy", "crowded", 24), ("healthy", "crowded", 100),
             ("healthy", "harbor", 24), ("error", "harbor", 24), ("hang", "harbor", 24)]
    for mode, term, limit in cases:
        call("PUT", SEMANTIC + "/mode/" + mode)
        for endpoint in ("Items", "Hints"):
            runs = [search(endpoint, term, limit) for _ in range(REPEATS)]
            outcomes = {(r["answered"], r.get("private"), r.get("family")) for r in runs}
            row = {"variant": VARIANT, "service": mode, "term": term, "limit": limit, "endpoint": endpoint,
                   "stable": len(outcomes) == 1, "runs": runs}
            rows.append(row)
            first = runs[0]
            print("%-8s %-7s %-7s %3d %-5s answered=%s private=%s family=%s seconds=%s stable=%s" % (
                VARIANT, mode, term, limit, endpoint, first["answered"], first.get("private", "-"),
                first.get("family", "-"), [r["seconds"] for r in runs], row["stable"]))

    with open("/results/%s.json" % VARIANT, "w") as handle:
        json.dump(rows, handle, indent=1)


main()
