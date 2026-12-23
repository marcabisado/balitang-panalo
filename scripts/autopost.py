#!/usr/bin/env python3
"""Auto-post the posting kit to the Balitang Panalo Facebook Page and Instagram.

Runs from GitHub Actions (.github/workflows/autopost.yml) every 10 minutes from
10 AM to midnight Manila time. For every post in kit.json dated today whose time
has come (and is not more than `grace_hours` late), it publishes:
  - Facebook Page: a Reel when the post has an .mp4, otherwise a photo post
  - Instagram: the same Reel (also shared to the feed), or the same photo
using the post's "fbig" caption. Posts without "fbig" (e.g. email newsletter
items) are skipped. TikTok and YouTube stay manual.

What was posted is recorded in autopost-log.json (the posting kit page shows it),
so nothing is ever posted twice. A failed platform is retried on later runs, up
to `max_tries` times.

Settings live in autopost.json. The Meta token is the GitHub secret META_TOKEN:
a non-expiring System User token (or a Page token) with pages_show_list,
pages_read_engagement, pages_manage_posts, instagram_basic and
instagram_content_publish.

Usage:
  python3 scripts/autopost.py            # post what is due (needs "enabled": true)
  python3 scripts/autopost.py --check    # check the token, Page and Instagram; posts nothing
  python3 scripts/autopost.py --dry-run  # show what would be posted now; posts nothing
Only the Python standard library is used.
"""
import argparse, datetime, json, os, re, subprocess, sys, time, urllib.error, urllib.parse, urllib.request


ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MANILA = datetime.timezone(datetime.timedelta(hours=8))
CFG_PATH = os.path.join(ROOT, "autopost.json")
LOG_PATH = os.path.join(ROOT, "autopost-log.json")
KIT_PATH = os.path.join(ROOT, "kit.json")
IG_ONLY_LINE = re.compile(r"^\s*\(Link sa bio sa Instagram\)\s*$", re.I | re.M)

DEFAULTS = {
    "enabled": False,
    "start_date": "",
    "facebook": True,
    "instagram": True,
    "page_id": "",
    "site": "https://balita.dunong.org",
    "graph_version": "v23.0",
    "grace_hours": 3,
    "max_posts_per_run": 2,
    "max_tries": 3,
    "keep_days": 14,
}


# ---------- helpers ----------

BRAND_LINE = "Bahagi ng Dunong 🪔 dunong.org"


def brand_caption(text, link=True):
    """Every caption names Dunong (owner's rule, Dec 22, 2026): adds the line above the hashtags, and #Dunong,
    unless the caption already says Dunong. kit/index.html has the same rule (brandCap). Kept in this file
    because the workflow checks out only this script."""
    text = (text or "").strip()
    if not text or re.search(r"\bDunong\b", text):   # case-sensitive: links such as balita.dunong.org don't count
        return text
    line = BRAND_LINE if link else "Bahagi ng Dunong 🪔"
    m = re.search(r"\n+(?=#[^\n]*\s*$)", text)        # a last line made of hashtags
    if m:
        return text[:m.start()] + "\n" + line + "\n" + text[m.end():] + " #Dunong"
    return text + "\n" + line + "\n#Dunong"



def now_manila():
    return datetime.datetime.now(MANILA)


def parse_time(label):
    """'12 nn' -> 720, '1:30 PM' -> 810, '7–9 PM' -> 1140; None if unknown (same rules as kit_schedule.py)."""
    s = str(label or "").strip().lower()
    if re.match(r"^12\s*(nn|noon)", s):
        return 720
    m = re.match(r"^(\d{1,2})(?::(\d{2}))?\s*(?:[–-]\s*\d{1,2}(?::\d{2})?\s*)?(am|pm)", s)
    if not m:
        return None
    h, mi, ap = int(m.group(1)), int(m.group(2) or 0), m.group(3)
    if ap == "pm" and h != 12:
        h += 12
    if ap == "am" and h == 12:
        h = 0
    return h * 60 + mi


def load_json(path, default):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        return default


def save_json(path, data):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
        f.write("\n")


def post_key(p):
    """Stable id for a kit post: date|time|media file."""
    return "|".join([p.get("date", ""), str(p.get("time", "")), p.get("file") or p.get("image") or p.get("title", "")])


def media_of(p):
    """(kind, path): ('reel', 'reels/x.mp4') or ('photo', 'assets/x.png'); (None, None) if no media."""
    f = p.get("file") or ""
    if f.lower().endswith(".mp4"):
        return "reel", f
    img = f if re.search(r"\.(png|jpe?g)$", f, re.I) else (p.get("image") or "")
    return ("photo", img) if img else (None, None)


def version_tag(path, day):
    """Cache-buster for the media URL: the file's git blob id (changes whenever the file does)."""
    try:
        out = subprocess.run(["git", "-C", ROOT, "ls-tree", "HEAD", "--", path],
                             capture_output=True, text=True, check=True).stdout.split()
        if len(out) >= 3:
            return out[2][:12]
    except Exception:
        pass
    return day.replace("-", "")


def file_in_repo(path):
    try:
        out = subprocess.run(["git", "-C", ROOT, "ls-tree", "HEAD", "--", path],
                             capture_output=True, text=True, check=True).stdout.strip()
        return bool(out)
    except Exception:
        return os.path.exists(os.path.join(ROOT, path))


class GraphError(Exception):
    pass


class Graph:
    def __init__(self, token, version):
        self.token, self.base = token, f"https://graph.facebook.com/{version}"
        self.version = version

    def call(self, method, path, params=None, token=None, base=None, headers=None):
        params = dict(params or {})
        params["access_token"] = token or self.token
        url = (base or self.base) + "/" + path.lstrip("/")
        data = None
        if method == "GET":
            url += "?" + urllib.parse.urlencode(params)
        else:
            data = urllib.parse.urlencode(params).encode()
        req = urllib.request.Request(url, data=data, method=method, headers=headers or {})
        try:
            with urllib.request.urlopen(req, timeout=120) as r:
                return json.loads(r.read().decode() or "{}")
        except urllib.error.HTTPError as e:
            body = e.read().decode(errors="replace")
            try:
                err = json.loads(body).get("error", {})
                msg = f"{err.get('type', 'Error')} {err.get('code', '')}: {err.get('message', body)}"
            except Exception:
                msg = body[:300]
            raise GraphError(f"HTTP {e.code} on {path}: {msg}") from None


# ---------- Meta setup ----------

def resolve(graph, cfg):
    """Return (page_id, page_name, page_token, ig_id, ig_username)."""
    me = graph.call("GET", "me", {"fields": "id,name"})
    page_id = str(cfg.get("page_id") or "")
    if page_id and me.get("id") == page_id:
        page_token = graph.token  # META_TOKEN is already the Page token
        page = graph.call("GET", page_id, {"fields": "id,name,instagram_business_account{id,username}"})
    else:
        if not page_id:
            accts = graph.call("GET", "me/accounts", {"fields": "id,name"}).get("data", [])
            if len(accts) != 1:
                raise GraphError(f"Set page_id in autopost.json; the token can see {len(accts)} Pages.")
            page_id = accts[0]["id"]
        try:
            page = graph.call("GET", page_id, {"fields": "id,name,access_token,instagram_business_account{id,username}"})
        except GraphError as e:
            try:
                accts = graph.call("GET", "me/accounts", {"fields": "id,name"}).get("data", [])
            except GraphError:
                accts = []
            seen = ", ".join(f"{x['name']} = {x['id']}" for x in accts) or "none"
            raise GraphError(f"Can't open Page {page_id} ({e}). Pages this token can see: {seen}") from None
        page_token = page.get("access_token")
        if not page_token:
            raise GraphError("The token can't get a Page token. Check that the System User has the Page "
                             "assigned (Full control) and the pages_* permissions.")
    ig = page.get("instagram_business_account") or {}
    return page_id, page.get("name", ""), page_token, ig.get("id"), ig.get("username")


# ---------- publishing ----------

def fb_photo(graph, page_id, page_token, url, caption):
    r = graph.call("POST", f"{page_id}/photos", {"url": url, "message": caption, "published": "true"}, token=page_token)
    photo_id = r.get("id")
    if not photo_id:
        raise GraphError(f"No photo id returned: {r}")
    return photo_id, r.get("post_id") or photo_id


def fb_photo_jpeg_url(graph, photo_id, page_token):
    """Facebook's own JPEG copy of the photo, used for Instagram (Instagram accepts only JPEG)."""
    for _ in range(6):
        r = graph.call("GET", photo_id, {"fields": "images"}, token=page_token)
        imgs = sorted(r.get("images") or [], key=lambda i: i.get("width", 0), reverse=True)
        if imgs:
            return imgs[0]["source"]
        time.sleep(5)
    raise GraphError("Facebook didn't return the photo's image URL.")


def fb_reel(graph, page_id, page_token, url, caption):
    start = graph.call("POST", f"{page_id}/video_reels", {"upload_phase": "start"}, token=page_token)
    vid = start.get("video_id")
    if not vid:
        raise GraphError(f"Reel upload didn't start: {start}")
    # hosted upload: Facebook fetches the file from our site
    req = urllib.request.Request(f"https://rupload.facebook.com/video-upload/{graph.version}/{vid}",
                                 data=b"", method="POST",
                                 headers={"Authorization": f"OAuth {page_token}", "file_url": url})
    try:
        with urllib.request.urlopen(req, timeout=300) as r:
            up = json.loads(r.read().decode() or "{}")
    except urllib.error.HTTPError as e:
        raise GraphError(f"Reel upload failed: HTTP {e.code} {e.read().decode(errors='replace')[:300]}") from None
    if not up.get("success", True):
        raise GraphError(f"Reel upload failed: {up}")
    fin = graph.call("POST", f"{page_id}/video_reels",
                     {"upload_phase": "finish", "video_id": vid, "video_state": "PUBLISHED", "description": caption},
                     token=page_token)
    if not fin.get("success"):
        raise GraphError(f"Reel publish failed: {fin}")
    # wait for processing so errors show up in this run
    for _ in range(30):
        # Facebook has already accepted the reel here. If only this look-up fails, the post still counts as
        # done: treating it as failed would post the reel a second time.
        try:
            st = graph.call("GET", vid, {"fields": "status"}, token=page_token).get("status") or {}
        except (GraphError, urllib.error.URLError, TimeoutError) as e:
            print(f"status look-up failed, trying again: {e}"); time.sleep(10); continue
        if st.get("video_status") == "error" or (st.get("processing_phase") or {}).get("status") == "error":
            raise GraphError(f"Facebook couldn't process the reel: {json.dumps(st)[:300]}")
        if (st.get("publishing_phase") or {}).get("status") == "complete" or st.get("video_status") == "ready":
            break
        time.sleep(10)
    return vid


def ig_publish(graph, ig_id, page_token, params):
    c = graph.call("POST", f"{ig_id}/media", params, token=page_token)
    cid = c.get("id")
    if not cid:
        raise GraphError(f"Instagram didn't create the media: {c}")
    for _ in range(36):  # up to ~6 minutes for a reel to process
        st = graph.call("GET", cid, {"fields": "status_code,status"}, token=page_token)
        code = st.get("status_code")
        if code == "FINISHED":
            break
        if code in ("ERROR", "EXPIRED"):
            raise GraphError(f"Instagram couldn't process the media: {st.get('status') or code}")
        time.sleep(10)
    else:
        raise GraphError("Instagram took too long to process the media; will retry next run.")
    r = graph.call("POST", f"{ig_id}/media_publish", {"creation_id": cid}, token=page_token)
    if not r.get("id"):
        raise GraphError(f"Instagram didn't publish: {r}")
    return r["id"]


# ---------- main ----------

def due_posts(kit, log, cfg, now):
    today = now.strftime("%Y-%m-%d")
    mins_now = now.hour * 60 + now.minute
    grace = int(float(cfg["grace_hours"]) * 60)
    out = []
    for p in kit.get("posts", []):
        if p.get("date") != today or not p.get("fbig") or today < str(cfg.get("start_date") or ""):
            continue
        t = parse_time(p.get("time"))
        if t is None or t > mins_now or mins_now - t > grace:
            continue
        kind, path = media_of(p)
        if not kind:
            continue
        entry = log.get("posts", {}).get(post_key(p), {})
        need = [pl for pl in ("fb", "ig")
                if cfg["facebook" if pl == "fb" else "instagram"]
                and not entry.get(pl, {}).get("id")
                and entry.get(pl, {}).get("tries", 0) < int(cfg["max_tries"])]
        if need:
            out.append((t, p, kind, path, need))
    out.sort(key=lambda x: x[0])
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()

    cfg = dict(DEFAULTS, **load_json(CFG_PATH, {}))
    kit = load_json(KIT_PATH, {"posts": []})
    log = load_json(LOG_PATH, {"updated": "", "posts": {}})
    log.setdefault("posts", {})
    now = now_manila()

    if a.dry_run:
        for t, p, kind, path, need in due_posts(kit, log, cfg, now):
            print(f"DUE {p.get('time')}: {kind} {path} -> {','.join(need)} · {p.get('title', '')}")
        print("dry run: nothing posted")
        return 0

    token = os.environ.get("META_TOKEN", "").strip()
    if not token:
        print("META_TOKEN is not set (add it under the repo's Settings → Secrets and variables → Actions).")
        return 0 if not (a.check or cfg["enabled"]) else 1
    graph = Graph(token, cfg["graph_version"])

    if a.check:
        page_id, name, _, ig_id, ig_user = resolve(graph, cfg)
        print(f"OK Facebook Page: {name} ({page_id})")
        if ig_id:
            print(f"OK Instagram: @{ig_user} ({ig_id})")
        else:
            print("NOT FOUND: no Instagram professional account is linked to this Page.")
        try:
            perms = graph.call("GET", "me/permissions").get("data", [])
            granted = sorted(x["permission"] for x in perms if x.get("status") == "granted")
            if granted:
                print("Permissions: " + ", ".join(granted))
        except GraphError:
            pass  # Page tokens can't list permissions; fine
        print("Due right now: " + (", ".join(f"{p.get('time')} {p.get('title', '')[:40]}"
                                              for _, p, *_ in due_posts(kit, log, cfg, now)) or "none"))
        print("Auto-posting is " + ("ON" if cfg["enabled"] else "OFF (set \"enabled\": true in autopost.json)")
              + (f", starting {cfg['start_date']}" if cfg.get("start_date") else ""))
        return 0

    if not cfg["enabled"]:
        print("autopost.json has \"enabled\": false; nothing posted.")
        return 0

    due = due_posts(kit, log, cfg, now)
    if not due:
        print("Nothing due.")
        return 0
    page_id, _, page_token, ig_id, _ = resolve(graph, cfg)
    failures, changed = [], False
    for t, p, kind, path, need in due[: int(cfg["max_posts_per_run"])]:
        key = post_key(p)
        entry = log["posts"].setdefault(key, {"title": p.get("title", ""), "date": p.get("date"), "time": p.get("time")})
        if not file_in_repo(path):
            print(f"SKIP {p.get('time')}: {path} is not in the repository.")
            for pl in need:
                entry[pl] = {"error": f"{path} missing", "tries": int(cfg["max_tries"])}
            changed = True
            continue
        url = f"{cfg['site'].rstrip('/')}/{path}?v={version_tag(path, p['date'])}"
        cap_ig = brand_caption(p["fbig"])
        cap_fb = IG_ONLY_LINE.sub("", cap_ig).replace("\n\n\n", "\n\n").strip()
        jpeg_url = None
        for pl in need:
            rec = entry.get(pl, {})
            try:
                if pl == "fb":
                    if kind == "reel":
                        pid = fb_reel(graph, page_id, page_token, url, cap_fb)
                    else:
                        photo_id, pid = fb_photo(graph, page_id, page_token, url, cap_fb)
                        entry["fb_photo"] = photo_id
                    entry["fb"] = {"id": pid, "at": now_manila().isoformat(timespec="seconds")}
                else:
                    if not ig_id:
                        raise GraphError("No Instagram account linked to the Page.")
                    if kind == "reel":
                        params = {"media_type": "REELS", "video_url": url, "caption": cap_ig, "share_to_feed": "true"}
                    else:
                        photo_id = entry.get("fb_photo")
                        if not photo_id:
                            # FB is off or failed: post the photo unpublished just to get a JPEG copy
                            photo_id = graph.call("POST", f"{page_id}/photos",
                                                  {"url": url, "published": "false"}, token=page_token).get("id")
                        jpeg_url = jpeg_url or fb_photo_jpeg_url(graph, photo_id, page_token)
                        params = {"image_url": jpeg_url, "caption": cap_ig}
                    mid = ig_publish(graph, ig_id, page_token, params)
                    entry["ig"] = {"id": mid, "at": now_manila().isoformat(timespec="seconds")}
                print(f"POSTED {pl.upper()} {p.get('time')}: {p.get('title', '')}")
            except (GraphError, urllib.error.URLError, TimeoutError) as e:
                tries = rec.get("tries", 0) + 1
                entry[pl] = {"error": str(e)[:400], "tries": tries}
                if tries >= int(cfg["max_tries"]):
                    failures.append(f"{pl.upper()} {p.get('time')} {p.get('title', '')[:50]}: {e}")
                print(f"FAILED {pl.upper()} {p.get('time')} (try {tries}/{cfg['max_tries']}): {e}")
            changed = True

    # forget entries older than keep_days
    cutoff = (now - datetime.timedelta(days=int(cfg["keep_days"]))).strftime("%Y-%m-%d")
    for k in [k for k, v in log["posts"].items() if (v.get("date") or k[:10]) < cutoff]:
        del log["posts"][k]
        changed = True
    if changed:
        log["updated"] = now_manila().isoformat(timespec="seconds")
        save_json(LOG_PATH, log)
    # fail the workflow run (GitHub emails the owner) only when a platform has used up all its tries
    if failures:
        print("GAVE UP after retries: " + " | ".join(failures))
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
