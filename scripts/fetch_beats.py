#!/usr/bin/env python3
"""Fetch Creative Commons BY 4.0 tracks from FMA for the Academia de MCs site."""
import html
import json
import os
import re
import sys
import urllib.request
from html.parser import HTMLParser
from urllib.parse import urlparse

TRACKS = [
    ("boom-bap", "https://freemusicarchive.org/music/beat-mekanik/single/night-city/", "Night City"),
    ("trap", "https://freemusicarchive.org/index.php/music/alex-morgan/hip-hop-phonk-trap-beats/trap-beat/", "Trap Beat"),
    ("drill", "https://freemusicarchive.org/music/beat-mekanik/single/runnin/", "Runnin"),
]
OUT = "assets/beats"
UA = "Mozilla/5.0 (compatible; AcademiaDeMCs/1.0; +https://efeitonobrepinturas-bit.github.io/academia-de-mcs/)"

class TrackInfoParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.payloads = []
    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        raw = attrs.get("data-track-info")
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

def main():
    os.makedirs(OUT, exist_ok=True)
    failures = []
    for slug, page, title in TRACKS:
        try:
            page_bytes, _ = get(page)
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
