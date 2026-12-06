"""The Sunday reading of the stats repository → manual entries for `insights.yml` (input `manual`).

Owner's decision, 2026-12-06: the private repository mssnoussi92/quran-words-daily-stats, read every
Sunday in the owner's Chrome (TikTok Studio, YouTube Studio, Meta Business Suite), takes the place
of the TikTok screenshots and of the YouTube Studio export, and brings what the nightly API reading
lacks. The weekly review imports it here, so that the « Statistiques » page and `dataset.json`
keep one dataset (docs/insights.md, « Le relevé du dimanche »). What is kept:

- TikTok (`tiktok/snapshots/<day>/videos.csv`): every number of each video (TikTok has no API for
  us); `hook_3s_pct`, when the reading has it, is the hook;
- YouTube (`youtube/snapshots/<day>/videos.csv`): impressions and click-through rate, and
  `viewed_pct` when the reading has it; the API reads the rest every night;
- Facebook (`meta/snapshots/<day>/posts.csv`): a reel's « Spectateurs » as its reach (Meta renamed
  the reach so; the API refuses it for reels; owner's choice, 2026-12-06). Instagram: nothing.

Each row is tied to one video of insights.json or left out (listed on stderr, never guessed):
a theme video by its English title (the first line of its caption, as on Facebook), a reel by the
passage in its title and the day (the last slot of that passage published before it), a YouTube
video by its id, a Facebook reel by its publication time (Paris, three minutes either side, one
post only). Only the videos published in the last `days` days are sent, the input of a
workflow_dispatch being limited to 65 535 characters.
"""

from __future__ import annotations

import csv
import json
import re
import sys
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any

from quran_reels.insights.collect import PARIS
from quran_reels.insights.youtube_import import parse_number, youtube_keys

SOURCES = {"tiktok": "relevé TikTok Studio (dépôt stats)",
           "youtube": "relevé YouTube Studio (dépôt stats)",
           "facebook": "relevé Business Suite, Spectateurs (dépôt stats)"}
FILES = {"tiktok": "videos.csv", "youtube": "videos.csv", "meta": "posts.csv"}
TIKTOK = {          # column of tiktok/…/videos.csv → number of `manual` (insights/metrics.py)
    "views": ("views", True), "likes": ("likes", True), "comments": ("comments", True),
    "shares": ("shares", True), "saves": ("saves", True), "avg_watch_s": ("avg_watch", False),
    "full_watch_pct": ("finished", False), "new_followers": ("follows", True),
    "viewers": ("reach", True), "hook_3s_pct": ("hook", False),
}
YOUTUBE = {"impressions": ("impressions", True), "ctr": ("ctr", False),
           "viewed_pct": ("viewed_pct", False)}
MAX_CHARS = 60_000          # a workflow_dispatch input holds 65 535 characters at most
PASSAGE = re.compile(r"\((?:[^()]*?\s)?(\d{1,3}):(\d{1,3})(?:-(\d{1,3}))?\)")
YOUTUBE_ID = re.compile(r"(?:shorts/|[?&]v=|youtu\.be/)([A-Za-z0-9_-]{11})")
FACEBOOK_KINDS = ("facebook-reel", "facebook-video")


def snapshot(stats: Path, platform: str, day: str | None = None) -> Path | None:
    """The folder of a platform's reading: that day's, or the newest one with its CSV."""
    root = stats / platform / "snapshots"
    days = sorted(p for p in root.glob("????-??-??") if (p / FILES[platform]).is_file())
    if day:
        days = [p for p in days if p.name == day]
    return days[-1] if days else None


def read_rows(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def passage(title: str) -> str | None:
    """« Surah Al-Humazah (104:1-9) » → 104:1-9 ; « Fatir (35:2) » → 35:2-2 (the last one)."""
    found = PASSAGE.findall(title or "")
    if not found:
        return None
    surah, first, last = found[-1]
    return f"{int(surah)}:{int(first)}-{int(last or first)}"


def _numbers(row: dict[str, str], columns: dict[str, tuple[str, bool]]) -> dict[str, Any]:
    out = {}
    for column, (name, integer) in columns.items():
        value = parse_number(row.get(column) or "", integer=integer)
        if value is not None:
            out[name] = value
    return out


def _day(when: str) -> str:
    try:
        return datetime.fromisoformat(when).astimezone(PARIS).date().isoformat()
    except ValueError:
        return when[:10]


def reel_key(posts: dict[str, Any], ref: str, published: str) -> str | None:
    """The reel of that passage: the last one published by the day after `published` (TikTok's
    date is the day the owner published the draft, never before the slot); else the first."""
    found = sorted({(_day(r.get("published", "")), r["key"]) for r in posts.values()
                    if (r.get("ref") or {}).get("passage") == ref and r.get("key")
                    and r["key"].split(":", 1)[0] in ("slot", "hand", "od")})
    if not found:
        return None
    try:
        limit = (date.fromisoformat(published) + timedelta(days=1)).isoformat()
    except ValueError:
        limit = "9999"
    before = [f for f in found if f[0] <= limit]
    return (before[-1] if before else found[0])[1]


def tiktok_entries(rows, posts, themes, seen: str, since: str,
                   skipped: list[str]) -> list[dict[str, Any]]:
    out = []
    for row in rows:
        title, published = (row.get("title") or "").strip(), (row.get("date") or "")[:10]
        if published < since:
            continue
        video = None
        found = themes.match(title, "tiktok") if themes is not None else None
        if found is not None:
            video = found.id
        elif (ref := passage(title)) is not None:
            video = reel_key(posts, ref, published)
        metrics = _numbers(row, TIKTOK)
        if not video or not metrics:
            skipped.append(f"tiktok {published} « {title} »")
            continue
        out.append({"platform": "tiktok", "video": video, "published": published, "seen": seen,
                    "metrics": metrics, "source": SOURCES["tiktok"]})
    return out


def youtube_entries(rows, insights, seen: str, since: str,
                    skipped: list[str]) -> list[dict[str, Any]]:
    known = youtube_keys(insights)
    out = []
    for row in rows:
        m = YOUTUBE_ID.search(row.get("url") or "")
        metrics = _numbers(row, YOUTUBE)
        if not metrics:
            continue
        info = known.get(m[1]) if m else None
        if info is None:
            if (row.get("date") or "")[:10] >= since:
                skipped.append(f"youtube {row.get('date', '')} « {row.get('title', '')} »")
            continue
        published = info["published"] or (row.get("date") or "")[:10]
        if published < since:
            continue
        out.append({"platform": "youtube", "video": info["key"], "published": published,
                    "seen": seen, "metrics": metrics, "source": SOURCES["youtube"]})
    return out


def facebook_entries(rows, posts, seen: str, since: str,
                     skipped: list[str]) -> list[dict[str, Any]]:
    reels = [(uid, rec, datetime.fromisoformat(rec["published"]))
             for uid, rec in posts.items()
             if rec.get("platform") == "facebook" and rec.get("kind_meta") in FACEBOOK_KINDS
             and rec.get("published")]
    out = []
    for row in rows:
        if row.get("platform") != "Facebook" or row.get("type") != "Reel":
            continue
        published = (row.get("date") or "")[:10]
        reach = parse_number(row.get("viewers") or "", integer=True)
        if published < since or reach is None:
            continue
        try:
            when = datetime.fromisoformat(f"{published}T{row.get('time', '')}").replace(tzinfo=PARIS)
        except ValueError:
            skipped.append(f"facebook {published} « {row.get('title', '')} » (heure illisible)")
            continue
        near = [(uid, rec) for uid, rec, t in reels if abs(t - when) <= timedelta(minutes=3)]
        if len(near) != 1:
            skipped.append(f"facebook {published} {row.get('time', '')} « {row.get('title', '')} »")
            continue
        uid, rec = near[0]
        out.append({"platform": "facebook", "video": rec.get("key") or uid, "published": published,
                    "seen": seen, "metrics": {"reach": reach}, "source": SOURCES["facebook"]})
    return out


def entries(stats: Path, insights: dict[str, Any], themes, days: int = 35,
            day: str | None = None, skipped: list[str] | None = None,
            read: dict[str, str] | None = None) -> list[dict[str, Any]]:
    """Every manual entry of the stats repository's reading (newest, or `day`'s).
    `read` gets the day of each platform's reading."""
    skipped = skipped if skipped is not None else []
    read = read if read is not None else {}
    posts = insights.get("posts") or {}
    out: list[dict[str, Any]] = []
    for platform in ("tiktok", "youtube", "meta"):
        folder = snapshot(stats, platform, day)
        if folder is None:
            continue
        seen = folder.name
        read[platform] = seen
        since = (date.fromisoformat(seen) - timedelta(days=days)).isoformat()
        rows = read_rows(folder / FILES[platform])
        if platform == "tiktok":
            out += tiktok_entries(rows, posts, themes, seen, since, skipped)
        elif platform == "youtube":
            out += youtube_entries(rows, insights, seen, since, skipped)
        else:
            out += facebook_entries(rows, posts, seen, since, skipped)
    return out


def main(stats: Path, state: Path, themes, days: int = 35, day: str | None = None) -> int:
    """CLI: prints one JSON line (the list for `manual`); what is left out goes to stderr."""
    path = state / "insights.json"
    if not path.is_file():
        raise SystemExit(f"{path}: no insights.json (a checkout of the state branch)")
    if not (stats / "tiktok").is_dir() and not (stats / "meta").is_dir():
        raise SystemExit(f"{stats}: not a checkout of quran-words-daily-stats")
    skipped: list[str] = []
    read: dict[str, str] = {}
    out = entries(stats, json.loads(path.read_text(encoding="utf-8")), themes, days, day,
                  skipped, read)
    line = json.dumps(out, ensure_ascii=False, separators=(",", ":"))
    count = {p: sum(e["platform"] == p for e in out) for p in ("tiktok", "youtube", "facebook")}
    print("import-stats: relevés " + ", ".join(f"{p} {d}" for p, d in read.items())
          + " · " + ", ".join(f"{n} {p}" for p, n in count.items())
          + f" · {len(line)} caractères", file=sys.stderr)
    for s in skipped:
        print(f"import-stats: non rattachée, laissée de côté : {s}", file=sys.stderr)
    if len(line) > MAX_CHARS:
        raise SystemExit(f"import-stats: {len(line)} characters, more than a workflow input holds "
                         f"({MAX_CHARS}): run it again with a smaller --days")
    print(line)
    return 0
