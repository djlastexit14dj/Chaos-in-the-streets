from pathlib import Path
from datetime import date, timedelta
import html
import hashlib
import json
import math
import re
import shutil
import subprocess
import sys
import tempfile

P = Path("public")
legacy = (P / "index.html").read_text(encoding="utf-8").replace('"assets/', '"/assets/')
LEGACY = "2026-12-07"

def esc(s):
    return html.escape(str(s), quote=True)

def date_label(s):
    d = date.fromisoformat(s)
    return d.strftime("%B ") + str(d.day) + d.strftime(", %Y")

def clock(n):
    n = max(0, int(round(n)))
    return f"{n//60}:{n%60:02d}"

def section(doc, ident, body):
    pattern = r'<section class="section" id="' + re.escape(ident) + r'">.*?</section>'
    doc, count = re.subn(pattern, lambda _: body, doc, count=1, flags=re.S)
    if count != 1:
        raise ValueError("Missing section " + ident)
    return doc

def ffmpeg_path():
    f = shutil.which("ffmpeg")
    if f:
        return f
    target = "/tmp/cts-ffmpeg-tools"
    subprocess.run([sys.executable, "-m", "pip", "install", "--target", target, "imageio-ffmpeg==0.6.0"], check=True)
    sys.path.insert(0, target)
    import imageio_ffmpeg
    return imageio_ffmpeg.get_ffmpeg_exe()

def load_episode(manifest):
    data = json.loads(manifest.read_text(encoding="utf-8"))
    d = data["date"]
    assert d == manifest.parent.name and date.fromisoformat(d).isoformat() == d and d > LEGACY
    assert data["extension"] in ("mp3", "m4a", "wav", "aac")
    assert 0 < data["bytes"] <= 250000000 and 1 <= data["parts"] <= 32
    duration = float(data["duration"])
    assert math.isfinite(duration) and 0 < duration <= 43200
    tracks = data["tracks"]
    assert 1 <= len(tracks) <= 300
    starts = [float(t["start"]) for t in tracks]
    assert starts[0] == 0 and all(math.isfinite(s) and 0 <= s < duration for s in starts)
    assert all(b > a for a,b in zip(starts, starts[1:]))
    assert all(str(t["artist"]).strip() and str(t["title"]).strip() for t in tracks)
    assert str(data["title"]).strip()
    return data

manifests = sorted(Path("episodes").glob("*/episode.json")) if Path("episodes").exists() else []
episodes = [load_episode(m) for m in manifests]
entries = [{"date":LEGACY,"title":"Monday Night Mayhem","description":"22 songs · Full show replay"}]
entries += [{"date":e["date"],"title":e["title"],"description":str(sum(t.get("kind") != "intro" for t in e["tracks"]))+" songs · Full show replay"} for e in episodes]
entries.sort(key=lambda e:e["date"], reverse=True)
latest = entries[0]["date"]

def navigation(doc, current):
    archives = '<section class="section" id="archives"><p class="kicker">Show library</p><h2>Show archives</h2><p class="muted">Catch up on every published edition of Chaos in the Streets.</p>'
    for e in entries:
        badge = " · Latest show" if e["date"] == latest else ""
        archives += '<article class="panel"><p class="kicker">'+esc(date_label(e["date"])+badge)+'</p><h3>'+esc(e["title"])+'</h3><p class="muted">'+esc(e["description"])+'</p><a class="button" style="margin-top:10px" href="/shows/'+e["date"]+'/">Open show</a></article>'
    archives += '</section>'
    doc = doc.replace('</nav>', '<a href="/">Latest Show</a><a href="#archives">Show Archives</a></nav>',1)
    doc = doc.replace('<footer>', archives+'<footer>',1)
    return doc

def player(src, label):
    return '<audio controls playsinline preload="none" aria-label="'+esc(label)+'" src="'+esc(src)+'">Your browser does not support audio playback.</audio>'

def new_episode(data, source_dir):
    d = data["date"]
    out = P / "shows" / d
    assets = out / "media"
    assets.mkdir(parents=True, exist_ok=True)
    base_url = "/shows/" + d + "/media/"
    master = assets / ("full-show." + data["extension"])
    with master.open("wb") as w:
        for i in range(1,data["parts"]+1):
            part = source_dir / f"recording.{i:03d}.part"
            with part.open("rb") as r:
                shutil.copyfileobj(r,w)
    if master.stat().st_size != data["bytes"]:
        raise ValueError("Incomplete recording "+d)
    if data.get("sha256"):
        checksum = hashlib.sha256()
        with master.open("rb") as original:
            for block in iter(lambda: original.read(1048576), b""):
                checksum.update(block)
        if checksum.hexdigest() != data["sha256"]:
            raise ValueError("Recording checksum mismatch "+d)
    tracks = data["tracks"]
    duration = float(data["duration"])
    rows = []
    tags = set()
    intro_count = 0
    song_count = 0
    has_intro = any(t.get('kind') == 'intro' for t in tracks)
    if has_intro:
        rows.append('<h3>Show opening</h3>')
    for i,t in enumerate(tracks):
        start = float(t["start"])
        end = float(tracks[i+1]["start"]) if i+1 < len(tracks) else duration
        # The UI displays section-relative time; all playback still uses the untouched master.
        fragment = base_url + master.name + "#t=" + str(start) + "," + str(end)
        label = esc(t["artist"]+" — "+t["title"])
        bounded_player = '<div class="cts-range-player" role="group" aria-label="'+label+'" data-start="'+str(start)+'" data-end="'+str(end)+'"><audio hidden playsinline preload="none" src="'+esc(fragment)+'"></audio><button type="button" class="cts-play" aria-label="Play '+label+'">▶</button><span class="cts-time" aria-hidden="true">0:00 / '+clock(end-start)+'</span><input class="cts-scrub" type="range" min="0" max="'+str(end-start)+'" step="0.1" value="0" aria-label="Seek within '+label+'"><button type="button" class="cts-mute" aria-label="Mute '+label+'">🔊</button><span class="cts-player-status" role="status"></span></div>'
        handle_links = []
        for name in re.findall(r"@?([A-Za-z0-9_.]{1,30})",str(t.get("handles",""))):
            if name not in tags:
                tags.add(name)
            handle_links.append('<a class="tag" href="https://www.instagram.com/'+esc(name)+'/" target="_blank" rel="noopener">@'+esc(name)+'</a>')
        title = str(t["artist"])+" — "+str(t["title"])
        if t.get("kind") == "intro":
            number = chr(65 + intro_count)
            intro_count += 1
            heading = esc(t["title"])
            details = clock(end-start)+' · Opening section'
        else:
            if song_count == 0 and has_intro:
                rows.append('<h3>Music begins</h3>')
            song_count += 1
            number = f"{song_count:02d}"
            heading = esc(t["artist"])
            details = esc(t["title"])+' · '+clock(end-start)
        rows.append('<article class="track"><span class="num">'+number+'</span><div><h3>'+heading+'</h3><p>'+details+'</p>'+''.join(handle_links)+bounded_player+'</div></article>')
    display_date = date_label(d)
    doc = legacy.replace("December 7, 2026 edition",esc(display_date)+" edition",1)
    doc = re.sub(r'Live station streams, not a replay of the December 7 show\.', 'Listen to the live radio station. For recorded episodes, open the Media Room.',doc)
    lineup = '<section class="section" id="lineup"><p class="kicker">03 · The music</p><h2>'+esc(data["title"])+'</h2><p class="muted">'+esc(display_date)+' · Hosted by DJ LAST</p>'+('<p class="muted">Song playback markers are provisional and may be fine-tuned.</p>' if data.get("provisional") else '')+''.join(rows)+'</section>'
    artists = '<section class="section" id="artists"><p class="kicker">02 · Connect</p><h2>Featured artists</h2><div class="panel tags">'+(''.join('<a class="tag" href="https://www.instagram.com/'+esc(x)+'/" target="_blank" rel="noopener">@'+esc(x)+'</a>' for x in sorted(tags,key=str.lower)) or '<p class="muted">Explore the artist lineup below.</p>')+'</div></section>'
    media = '<section class="section" id="media"><p class="kicker">04 · Behind the show</p><h2>Media room</h2><div class="panel"><h3>Full show replay</h3><p class="muted">DJ LAST · '+esc(display_date)+' · '+clock(duration)+'<br>Original recording — uninterrupted.</p>'+player(base_url+master.name,"Full show "+display_date)+'</div>'
    art = data.get("artwork")
    if art:
        if art not in ("artwork.png","artwork.jpg","artwork.webp"):
            raise ValueError("Invalid artwork")
        shutil.copyfile(source_dir/art,assets/art)
        media += '<div class="panel"><h3>Episode artwork</h3><img src="'+base_url+art+'" alt="Episode artwork" style="display:block;width:100%;height:auto;border-radius:8px"></div>'
    media += '</section>'
    next_section='<section class="section" id="next"><p class="kicker">05 · Indie Invasion</p><h2>Monday Night Mayhem</h2><p class="muted">Mondays · 6–7 PM Eastern · Crate Runner Radio</p><div class="panel"><h3>Artist submissions</h3><p>Send an MP3 with your artist name, song title, Instagram handle and city.</p><a class="button primary" style="margin-top:10px" href="mailto:djlastexit14djs@gmail.com">Submit music</a></div></section>'
    for ident,body in [("artists",artists),("lineup",lineup),("media",media),("next",next_section)]:
        doc=section(doc,ident,body)
    script = '<link rel="stylesheet" href="/segment-player.css"><script src="/segment-player.js"></script>'
    doc = doc.replace('</body>', script+'</body>', 1) if '</body>' in doc else doc+script
    return doc

documents = {LEGACY:legacy}
for manifest,data in zip(manifests,episodes):
    documents[data["date"]] = new_episode(data,manifest.parent)
for d,doc in documents.items():
    out = P/"shows"/d
    out.mkdir(parents=True,exist_ok=True)
    (out/"index.html").write_text(navigation(doc,d),encoding="utf-8")
(P/"index.html").write_text(navigation(documents[latest],latest),encoding="utf-8")
(P/"admin").mkdir(exist_ok=True)
shutil.copyfile("studio.html",P/"admin"/"index.html")
shutil.copyfile("segment-player.js",P/"segment-player.js")
shutil.copyfile("segment-player.css",P/"segment-player.css")
(P/"shows.json").write_text(json.dumps(entries,ensure_ascii=False),encoding="utf-8")
print("Published "+str(len(entries))+" show(s); latest "+latest)


