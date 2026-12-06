"""The Sunday reading of the stats repository → `manual` entries (insights/stats_import.py)."""

from __future__ import annotations

import csv
import json

import pytest

from quran_reels.insights import collect as C
from quran_reels.insights import stats_import as S
from quran_reels.insights import themes as T

SERIES = """# A Verse and Its Story · آية وحكايتها : textes de publication

## Short 1 · They walked out of the Friday sermon… why? · سابوا خطبة الجمعة… ليه؟

`ayah-short-1-caravan.mp4` · 1:40 · 9:16 · Facebook, Instagram, TikTok, YouTube Shorts
"""

TIKTOK = ["date", "title", "format", "private", "duration_s", "views", "likes", "comments", "shares",
          "saves", "avg_watch_s", "full_watch_pct", "new_followers", "viewers", "url"]
YOUTUBE = ["date", "title", "format", "kind", "views", "impressions", "ctr", "url"]
META = ["date", "time", "platform", "type", "format", "title", "views", "reach", "viewers"]


def _csv(path, columns, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=columns)
        w.writeheader()
        for r in rows:
            w.writerow({c: r.get(c, "") for c in columns})


def _reel(key, passage, published, platform="facebook", kind_meta="facebook-reel"):
    return {"platform": platform, "key": key, "published": published, "kind_meta": kind_meta,
            "ref": {"passage": passage}}


INSIGHTS = {"posts": {
    "facebook:1": _reel("slot:2026-11-06/morning", "18:1-10", "2026-11-06T06:35:00+00:00"),
    "facebook:2": _reel("slot:2026-11-27/morning", "18:1-10", "2026-11-27T08:40:00+00:00"),
    "facebook:3": _reel("slot:2026-11-22/morning", "35:2-2", "2026-11-22T08:45:00+00:00"),
    "facebook:4": {"platform": "facebook", "key": "theme:ayah/short-1", "kind_meta": "facebook-reel",
                   "published": "2026-11-20T16:45:17+00:00", "ref": {"theme": "ayah/short-1"}},
    "instagram:5": _reel("slot:2026-11-22/morning", "35:2-2", "2026-11-22T08:46:00+00:00",
                         "instagram", "instagram-reel"),
    "youtube:Qs1JsZOdPjo": {"platform": "youtube", "key": "slot:2026-11-22/morning",
                            "published": "2026-11-22T09:10:00+00:00"},
}}


@pytest.fixture
def stats(tmp_path):
    root = tmp_path / "stats"
    _csv(root / "tiktok/snapshots/2026-11-28/videos.csv", TIKTOK, [])           # an older reading
    _csv(root / "tiktok/snapshots/2026-12-05/videos.csv", TIKTOK, [
        {"date": "2026-11-20", "title": "They walked out of the Friday sermon… why?", "views": "700",
         "avg_watch_s": "3.5", "full_watch_pct": "1.2", "new_followers": "2", "viewers": "650"},
        {"date": "2026-11-28", "title": "The first ten verses of Surah Al-Kahf (18:1-10)",
         "views": "959", "likes": "112", "saves": "4"},
        {"date": "2026-11-23", "title": "Seven munjiyat verses 6/7: Fatir (35:2)", "views": "1,250"},
        {"date": "2026-11-22", "title": 'The Quran every morning: "Ababil" (pinned)', "views": "732"},
        {"date": "2026-10-01", "title": "Surah Al-Ikhlas (112:1-4)", "views": "99"},    # too old
    ])
    _csv(root / "youtube/snapshots/2026-12-06/videos.csv", YOUTUBE + ["viewed_pct"], [
        {"date": "2026-11-22", "title": "سورة القارعة", "impressions": "512", "ctr": "1.8",
         "viewed_pct": "71.5", "url": "https://www.youtube.com/shorts/Qs1JsZOdPjo"},
        {"date": "2026-11-27", "title": "Al-Kahf 4/36", "impressions": "40", "ctr": "2.0",
         "url": "https://www.youtube.com/shorts/AAAAAAAAAAA"},                   # private: unknown
        {"date": "2026-11-23", "title": "No numbers", "url": "https://youtu.be/BBBBBBBBBBB"},
    ])
    _csv(root / "meta/snapshots/2026-12-06/posts.csv", META, [
        {"date": "2026-11-27", "time": "09:41", "platform": "Facebook", "type": "Reel",
         "viewers": "2492", "title": "Surah Al-Kahf"},
        {"date": "2026-11-20", "time": "17:46", "platform": "Facebook", "type": "Reel",
         "viewers": "300", "title": "They walked out…"},
        {"date": "2026-11-22", "time": "09:46", "platform": "Instagram", "type": "Reel",
         "viewers": "120", "reach": "130"},                                        # API reads it
        {"date": "2026-12-06", "time": "09:49", "platform": "Facebook", "type": "Reel",
         "viewers": "50", "title": "Ash-Shams"},                                   # not read yet
        {"date": "2026-11-21", "time": "10:00", "platform": "Facebook", "type": "Carousel",
         "viewers": "20"},
    ])
    return root


def index():
    return T.ThemeIndex(T.parse_texts("ayah", SERIES))


def test_passages_in_titles():
    assert S.passage("Surah Al-Humazah (104:1-9)") == "104:1-9"
    assert S.passage("Seven munjiyat verses 6/7: Fatir (35:2)") == "35:2-2"
    assert S.passage("Surah Al-Kahf on Friday 3/36 (18:17-18)") == "18:17-18"
    assert S.passage("Who said this in the Quran?") is None


def test_the_newest_reading_or_that_day(stats):
    assert S.snapshot(stats, "tiktok").name == "2026-12-05"
    assert S.snapshot(stats, "tiktok", "2026-11-28").name == "2026-11-28"
    assert S.snapshot(stats, "tiktok", "2026-11-01") is None
    assert S.snapshot(stats, "nothing") is None


def test_every_platform_under_its_page_key(stats):
    skipped, read = [], {}
    got = S.entries(stats, INSIGHTS, index(), days=35, skipped=skipped, read=read)
    assert read == {"tiktok": "2026-12-05", "youtube": "2026-12-06", "meta": "2026-12-06"}
    by = {(e["platform"], e["video"]): e for e in got}
    theme = by[("tiktok", "ayah/short-1")]                  # a theme video: its id, by its title
    assert theme == {"platform": "tiktok", "video": "ayah/short-1", "published": "2026-11-20",
                     "seen": "2026-12-05", "source": "relevé TikTok Studio (dépôt stats)",
                     "metrics": {"views": 700, "avg_watch": 3.5, "finished": 1.2, "follows": 2,
                                 "reach": 650}}
    # a passage published twice: the slot published last before the TikTok date
    assert by[("tiktok", "slot:2026-11-27/morning")]["metrics"] == {"views": 959, "likes": 112,
                                                                     "saves": 4}
    assert by[("tiktok", "slot:2026-11-22/morning")]["metrics"] == {"views": 1250}
    yt = by[("youtube", "slot:2026-11-22/morning")]
    assert yt["metrics"] == {"impressions": 512, "ctr": 1.8, "viewed_pct": 71.5}
    assert yt["published"] == "2026-11-22" and yt["seen"] == "2026-12-06"
    fb = by[("facebook", "slot:2026-11-27/morning")]        # by its time, Paris, ± 3 min
    assert fb["metrics"] == {"reach": 2492} and fb["published"] == "2026-11-27"
    assert by[("facebook", "theme:ayah/short-1")]["metrics"] == {"reach": 300}
    assert len(got) == 6                                    # Instagram, carousels: not sent
    assert any("Ababil" in s for s in skipped)              # a title no video has
    assert any("Al-Kahf 4/36" in s for s in skipped)        # a YouTube id the state lacks
    assert any("Ash-Shams" in s for s in skipped)           # a reel the API has not read yet
    assert not any("Ikhlas" in s or "No numbers" in s for s in skipped)


def test_the_hook_when_the_reading_has_it(tmp_path):
    root = tmp_path / "stats"
    _csv(root / "tiktok/snapshots/2026-12-13/videos.csv", TIKTOK + ["hook_3s_pct"], [
        {"date": "2026-12-08", "title": "Surah Al-Kahf (18:1-10)", "views": "10", "hook_3s_pct": "38.5"}])
    got = S.entries(root, INSIGHTS, index())
    assert got[0]["metrics"] == {"views": 10, "hook": 38.5}


def test_two_posts_at_the_same_time_are_not_guessed(stats):
    posts = dict(INSIGHTS["posts"])
    posts["facebook:9"] = _reel("slot:2026-11-27/evening", "18:11-12", "2026-11-27T08:42:00+00:00")
    skipped = []
    got = S.entries(stats, {"posts": posts}, index(), skipped=skipped)
    assert not any(e["platform"] == "facebook" and e["published"] == "2026-11-27" for e in got)
    assert any("09:41" in s for s in skipped)


def test_one_json_line_that_manual_accepts(stats, tmp_path, capsys):
    state = tmp_path / "state"
    state.mkdir()
    (state / "insights.json").write_text(json.dumps(INSIGHTS), encoding="utf-8")
    assert S.main(stats, state, index()) == 0
    cap = capsys.readouterr()
    assert cap.out.count("\n") == 1
    out = json.loads(cap.out)
    assert "3 tiktok, 1 youtube, 2 facebook" in cap.err and "non rattachée" in cap.err
    assert C.add_manual(tmp_path / "m.json", out) == len(out) == 6
    saved = json.loads((tmp_path / "m.json").read_text())["manual"]
    assert {m["source"] for m in saved} == set(S.SOURCES.values())


def test_too_long_for_a_workflow_input(stats, tmp_path, monkeypatch):
    state = tmp_path / "state"
    state.mkdir()
    (state / "insights.json").write_text(json.dumps(INSIGHTS), encoding="utf-8")
    monkeypatch.setattr(S, "MAX_CHARS", 100)
    with pytest.raises(SystemExit, match="smaller --days"):
        S.main(stats, state, index())


def test_not_a_stats_checkout(tmp_path):
    state = tmp_path / "state"
    state.mkdir()
    (state / "insights.json").write_text("{}", encoding="utf-8")
    with pytest.raises(SystemExit, match="quran-words-daily-stats"):
        S.main(tmp_path / "nowhere", state, index())
