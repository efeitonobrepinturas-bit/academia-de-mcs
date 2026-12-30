#!/usr/bin/env python3
"""Fetch Creative Commons BY 4.0 battle instrumentals from Free Music Archive."""
import html, json, os, re, sys, urllib.request
from html.parser import HTMLParser
from urllib.parse import urlparse

TRACKS = [
    # Boom bap
    ("boom-bap", "https://freemusicarchive.org/music/beat-mekanik/single/night-city/", "Night City"),
    ("boom-bap-one-more", "https://freemusicarchive.org/music/beat-mekanik/single/one-more/", "One More"),
    ("boom-bap-circus-act", "https://freemusicarchive.org/music/beat-mekanik/single/circus-act/", "Circus Act"),
    ("boom-bap-old-school", "https://freemusicarchive.org/music/alex-morgan/trap-hip-hop-beats/boom-bap-old-school-hip-hop-beat/", "Boom Bap Old School Hip-Hop Beat"),
    # Trap tradicional (sem Soul Trap)
    ("trap-short", "https://freemusicarchive.org/music/alex-morgan/trap-hip-hop-beats/trap-beat-instrumental-for-short-edits/", "Trap Beat Instrumental for Short Edits"),
    ("trap-banger", "https://freemusicarchive.org/music/alex-morgan/trap-hip-hop-beats/trap-beat-banger-with-rolling-hi-hats/", "Trap Beat Banger With Rolling Hi-Hats"),
    ("trap-instrumental", "https://freemusicarchive.org/music/alex-morgan/hip-hop-phonk-trap-beats/instrumental-beats/", "Instrumental Beats"),
    ("trap-smooth-hype", "https://freemusicarchive.org/music/alex-morgan/trap-hip-hop-beats/smooth-hype-trap-with-wide-dynamics/", "Smooth Hype Trap With Wide Dynamics"),
    # Drill
    ("drill", "https://freemusicarchive.org/music/beat-mekanik/single/runnin/", "Runnin'"),
    ("drill-territorial", "https://freemusicarchive.org/music/beat-mekanik/single/territorial/", "Territorial"),
    ("drill-fugitive", "https://freemusicarchive.org/music/beat-mekanik/single/fugitive/", "Fugitive"),
    ("drill-requiem", "https://freemusicarchive.org/music/beat-mekanik/single/requiem-for-a-dream/", "Requiem for a Dream"),
    ("drill-london", "https://freemusicarchive.org/music/alex-morgan/trap-hip-hop-beats/london-drill-beat-with-sliding-808s/", "London Drill Beat With Sliding 808s"),
]
OUT = "assets/beats"
UA = "Mozilla/5.0 (compatible; AcademiaDeMCs/1.0; +https://efeitonobrepinturas-bit.github.io/academia-de-mcs/)"

class TrackInfoParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.payloads = []
    def handle_starttag(self, tag, attrs):
        raw = dict(attrs).get("data-track-info")
        if raw:
            self.payloads.append(html.unescape(raw))

def find_urls(obj):
    found = []
    if isinstance(obj, dict):
        for key, value in obj.items():
            if key.lower() in {"fileurl", "playbackurl", "downloadurl"} and isinstance(value, str):
                found.append(value)
            found.extend(find_urls(value))
    elif isinstance(obj, list):
        for value in obj:
            found.extend(find_urls(value))
    return found

def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "text/html,application/json,audio/mpeg,*/*"})
    with urllib.request.urlopen(req, timeout=45) as response:
        return response.read(), response.headers.get("Content-Type", "")

def get_track_page(url):
    candidates = [url]
    if "freemusicarchive.org/index.php/" in url:
        candidates.append(url.replace("freemusicarchive.org/index.php/", "freemusicarchive.org/"))
    else:
        candidates.append(url.replace("freemusicarchive.org/", "freemusicarchive.org/index.php/", 1))
    last_error = None
    for candidate in candidates:
        try:
            return get(candidate)
        except urllib.error.HTTPError as exc:
            last_error = exc
            if exc.code != 404:
                raise
    raise last_error

def main():
    os.makedirs(OUT, exist_ok=True)
    failures = []
    for slug, page, title in TRACKS:
        try:
            page_bytes, _ = get_track_page(page)
            parser = TrackInfoParser()
            parser.feed(page_bytes.decode("utf-8", "replace"))
            candidates = []
            for payload in parser.payloads:
                try:
                    candidates.extend(find_urls(json.loads(payload)))
                except Exception:
                    pass
            audio_url = next((u for u in candidates if urlparse(u).scheme == "https" and urlparse(u).hostname and (urlparse(u).hostname == "freemusicarchive.org" or urlparse(u).hostname.endswith(".freemusicarchive.org"))), None)
            if not audio_url:
                raise RuntimeError("A página não forneceu uma URL direta de áudio autorizada.")
            audio, content_type = get(audio_url)
            if len(audio) < 10000 or not (audio[:3] == b"ID3" or audio[:2] == b"\xff\xfb" or "audio" in content_type.lower()):
                raise RuntimeError("O download retornou conteúdo que não parece ser um MP3 válido.")
            path = os.path.join(OUT, slug + ".mp3")
            with open(path, "wb") as f:
                f.write(audio)
            print(f"OK {title}: {len(audio)} bytes -> {path}")
        except Exception as exc:
            failures.append(f"{title}: {exc}")
            print(f"ERRO {title}: {exc}", file=sys.stderr)
    if failures:
        print("\nFalhas no download:\n- " + "\n- ".join(failures), file=sys.stderr)
        sys.exit(1)

if __name__ == "__main__":
    main()
