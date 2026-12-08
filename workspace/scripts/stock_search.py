"""Find B-roll checkpoint: search Pexels, Pixabay and Openverse; log source, terms and trigger.

Keys come from the environment (never hard-code them):
  PEXELS_API_KEY, PIXABAY_API_KEY  (Openverse works without a key, rate-limited)

Usage:
  python scripts/stock_search.py "chai stall rain" --type video --orientation portrait
  python scripts/stock_search.py "whoosh" --provider openverse --type audio
  python scripts/stock_search.py "laptop coding night" --type video --download 1,3 \
        --to projects/reel01/broll --trigger "coding" --at 12.4

Every download is appended to <to>/broll_log.csv with: file, provider, page URL, author,
licence/terms, trigger word and its time on the cut timeline.
"""
from __future__ import annotations

import argparse
import csv
import os
from pathlib import Path

import requests

import salib  # noqa: F401  (pins env/paths)

UA = {"User-Agent": "SkilledAssistant/0.1 (local editing toolkit)"}
TERMS = {
    "pexels": "Pexels License: free to use, no attribution required; no resale of unaltered copies; identifiable people/brands need care (pexels.com/license)",
    "pixabay": "Pixabay Content License: free to use, no attribution required; restrictions on standalone resale and trademarks (pixabay.com/service/license-summary)",
}


def pexels(q, kind, orientation, n):
    key = os.environ.get("PEXELS_API_KEY")
    if not key:
        return [], "PEXELS_API_KEY not set"
    url = "https://api.pexels.com/videos/search" if kind == "video" else "https://api.pexels.com/v1/search"
    p = {"query": q, "per_page": n}
    if orientation:
        p["orientation"] = orientation
    r = requests.get(url, params=p, headers={"Authorization": key, **UA}, timeout=30)
    r.raise_for_status()
    out = []
    for it in r.json().get("videos" if kind == "video" else "photos", []):
        if kind == "video":
            files = sorted(it.get("video_files", []), key=lambda f: (f.get("height") or 0), reverse=True)
            best = next((f for f in files if (f.get("height") or 0) <= 2160), files[0] if files else None)
            out.append(dict(provider="pexels", id=it["id"], page=it["url"], author=it.get("user", {}).get("name"),
                            w=best and best.get("width"), h=best and best.get("height"), dur=it.get("duration"),
                            download=best and best.get("link"), terms=TERMS["pexels"]))
        else:
            out.append(dict(provider="pexels", id=it["id"], page=it["url"], author=it.get("photographer"),
                            w=it.get("width"), h=it.get("height"), dur=None, download=it["src"]["original"], terms=TERMS["pexels"]))
    return out, None


def pixabay(q, kind, orientation, n):
    key = os.environ.get("PIXABAY_API_KEY")
    if not key:
        return [], "PIXABAY_API_KEY not set"
    url = "https://pixabay.com/api/videos/" if kind == "video" else "https://pixabay.com/api/"
    p = {"key": key, "q": q, "per_page": max(3, n), "safesearch": "true"}
    if orientation and kind != "video":
        p["orientation"] = {"portrait": "vertical", "landscape": "horizontal"}.get(orientation, "all")
    r = requests.get(url, params=p, headers=UA, timeout=30)
    r.raise_for_status()
    out = []
    for it in r.json().get("hits", [])[:n]:
        if kind == "video":
            v = it["videos"].get("large") or it["videos"].get("medium") or {}
            out.append(dict(provider="pixabay", id=it["id"], page=it["pageURL"], author=it.get("user"),
                            w=v.get("width"), h=v.get("height"), dur=it.get("duration"), download=v.get("url"), terms=TERMS["pixabay"]))
        else:
            out.append(dict(provider="pixabay", id=it["id"], page=it["pageURL"], author=it.get("user"),
                            w=it.get("imageWidth"), h=it.get("imageHeight"), dur=None,
                            download=it.get("largeImageURL"), terms=TERMS["pixabay"]))
    return out, None


def openverse(q, kind, orientation, n):
    kind = "audio" if kind == "audio" else "images"
    r = requests.get(f"https://api.openverse.org/v1/{kind}/", params={"q": q, "page_size": n, "license_type": "commercial,modification"},
                     headers=UA, timeout=30)
    r.raise_for_status()
    out = []
    for it in r.json().get("results", []):
        lic = f"{it.get('license', '').upper()} {it.get('license_version', '')} - {it.get('license_url', '')}; attribution: {it.get('attribution') or it.get('creator')}"
        out.append(dict(provider="openverse", id=it["id"], page=it.get("foreign_landing_url"), author=it.get("creator"),
                        w=it.get("width"), h=it.get("height"), dur=(it.get("duration") or 0) / 1000 if kind == "audio" else None,
                        download=it.get("url"), terms=lic))
    return out, None


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("query")
    ap.add_argument("--type", default="video", choices=["video", "photo", "audio"])
    ap.add_argument("--provider", default="all", choices=["all", "pexels", "pixabay", "openverse"])
    ap.add_argument("--orientation", default=None, choices=[None, "portrait", "landscape", "square"])
    ap.add_argument("-n", type=int, default=6)
    ap.add_argument("--download", default=None, help="comma list of result numbers to download")
    ap.add_argument("--to", default=None)
    ap.add_argument("--trigger", default="", help="spoken word the insert is anchored to")
    ap.add_argument("--at", type=float, default=None, help="trigger time on the edited timeline (s)")
    a = ap.parse_args()

    providers = {"pexels": pexels, "pixabay": pixabay, "openverse": openverse}
    if a.type == "audio":
        chosen = ["openverse"]  # only Openverse indexes sound
    elif a.type == "video":
        chosen = ["pexels", "pixabay"] if a.provider == "all" else [a.provider]  # Openverse has no video
    else:
        chosen = list(providers) if a.provider == "all" else [a.provider]
    results = []
    for name in chosen:
        try:
            got, note = providers[name](a.query, a.type, a.orientation, a.n)
        except requests.HTTPError as e:
            got, note = [], f"HTTP {e.response.status_code}"
        if note:
            print(f"[{name}] skipped: {note}" + (" (free key: set it as a user environment variable, see .env.example)" if "not set" in note else ""))
        results += got
    for i, r in enumerate(results, 1):
        size = f"{r['w']}x{r['h']}" if r["w"] else ""
        dur = f"{r['dur']:.1f}s" if r["dur"] else ""
        print(f"{i:2d}. [{r['provider']}] {size:10s} {dur:7s} by {r['author']}  {r['page']}")
    if a.download:
        if not a.to:
            raise SystemExit("--to is required with --download")
        dest = Path(a.to)
        dest.mkdir(parents=True, exist_ok=True)
        log = dest / "broll_log.csv"
        new = not log.exists()
        with log.open("a", newline="", encoding="utf-8") as fh:
            w = csv.writer(fh)
            if new:
                w.writerow(["file", "provider", "id", "page", "author", "terms", "trigger_word", "timeline_s", "query"])
            for k in [int(x) for x in a.download.split(",")]:
                r = results[k - 1]
                ext = Path(r["download"].split("?")[0]).suffix or (".mp4" if a.type == "video" else ".jpg")
                f = dest / f"{r['provider']}_{r['id']}{ext}"
                with requests.get(r["download"], headers=UA, stream=True, timeout=120) as resp:
                    resp.raise_for_status()
                    with f.open("wb") as out:
                        for chunk in resp.iter_content(1 << 16):
                            out.write(chunk)
                w.writerow([f.name, r["provider"], r["id"], r["page"], r["author"], r["terms"], a.trigger, a.at, a.query])
                print(f"downloaded {f}")
        print(f"logged in {log}")


if __name__ == "__main__":
    main()
