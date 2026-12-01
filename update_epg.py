"""Download the provider EPG (gz), keep only the channels in the playlist
(minus the ones listed in exclude.txt), keep 3 days back / 1 day forward,
drop descriptions, write docs/epg.xml."""
import gzip, os, re, sys, urllib.request, xml.etree.ElementTree as ET
from datetime import datetime, timezone, timedelta

# Option A: set only ACCESS_KEY (links are built from it).
# Option B: set EPG_URL and PLAYLIST_URL explicitly (they win over ACCESS_KEY).
KEY = os.environ.get("ACCESS_KEY", "").strip()
EPG_URL = os.environ.get("EPG_URL", "").strip() or (
    f"http://bethoven.af-stream.com:8080/xml/{KEY}.gz" if KEY else "")
PLAYLIST_URL = os.environ.get("PLAYLIST_URL", "").strip() or (
    f"http://af-play.com/playlist/ss/{KEY}.m3u8" if KEY else "")
if not EPG_URL or not PLAYLIST_URL:
    sys.exit("set ACCESS_KEY, or both EPG_URL and PLAYLIST_URL")
DAYS_BACK = int(os.environ.get("DAYS_BACK", "3"))
DAYS_FWD = int(os.environ.get("DAYS_FWD", "1"))

def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=300) as r:
        return r.read()

# channels the user does not need a guide for (exact channel names)
exclude = set()
if os.path.exists("exclude.txt"):
    for line in open("exclude.txt", encoding="utf-8"):
        line = line.strip()
        if line and not line.startswith("#"):
            exclude.add(line)

playlist = get(PLAYLIST_URL).decode("utf-8", "replace")
ids, skipped = set(), 0
for line in playlist.splitlines():
    if not line.startswith("#EXTINF"):
        continue
    m = re.search(r'tvg-id="([^"]*)"', line)
    if not m:
        continue
    name = line.rsplit(",", 1)[-1].strip()
    if name in exclude:
        skipped += 1
        continue
    ids.add(m.group(1))
print(f"excluded {skipped} channels listed in exclude.txt")
if not ids:
    sys.exit("no tvg-id found in playlist")

raw = get(EPG_URL)
if raw[:2] == b"\x1f\x8b":
    raw = gzip.decompress(raw)
open("epg_full.tmp", "wb").write(raw)
del raw

def parse(s):
    return datetime.strptime(s[:14], "%Y%m%d%H%M%S").replace(tzinfo=timezone.utc)

now = datetime.now(timezone.utc)
lo, hi = now - timedelta(days=DAYS_BACK), now + timedelta(days=DAYS_FWD)
root = ET.Element("tv")
seen, n = set(), 0
for _, el in ET.iterparse("epg_full.tmp", events=("end",)):
    if el.tag == "channel":
        if el.get("id") in ids:
            root.append(el); seen.add(el.get("id"))
        else:
            el.clear()
    elif el.tag == "programme":
        if el.get("channel") in ids:
            try:
                if parse(el.get("stop")) >= lo and parse(el.get("start")) <= hi:
                    for c in list(el):
                        if c.tag != "title":
                            el.remove(c)
                    root.append(el); n += 1
            except Exception:
                pass
        else:
            el.clear()
os.remove("epg_full.tmp")
os.makedirs("docs", exist_ok=True)
ET.ElementTree(root).write("docs/epg.xml", encoding="utf-8", xml_declaration=True)
size = os.path.getsize("docs/epg.xml")
print(f"channels {len(seen)}/{len(ids)}, programmes {n}, size {size/1e6:.2f} MB")
if len(seen) == 0 or n == 0:
    sys.exit("empty result, not publishing")
if size > 5_000_000:
    sys.exit("epg.xml larger than 5 MB (SS IPTV limit)")
