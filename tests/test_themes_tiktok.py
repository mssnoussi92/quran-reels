"""The TikTok channel (owner's request, 2026-11-29: « published automatically to draft in TikTok every day at 11AM »;
his choices: every day that has a video while the stock lasts, from Monday 30 November, 11:00 Paris): the workflow
`themes` with `page: tiktok` sends the day's video of calendar-tiktok.md as a TikTok draft, directly (his decision of
the same day: « remove the check in meta, publish directly to draft TikTok »). Meta's check on unpublished Facebook
and Instagram copies stays available as a setting (`rights_check`), tested here."""
import json
from datetime import date, datetime

import pytest
import yaml

from quran_reels import notify
from quran_reels.config import load
from quran_reels.models import PublishResult, PublishStatus
from quran_reels.publishers.rights import RightsCheck
from quran_reels.themepub import calendar as cal
from quran_reels.themepub import run as R
from quran_reels.themepub import texts as T

TEXTS = """# Quran Words Daily · TikTok (en anglais, sous-titres en français) : textes de publication

Titres et descriptions **validés par le propriétaire le 2026-11-29**. Une légende par vidéo.

## Short 1 · One sentence could have proved the Quran wrong · Une seule phrase aurait pu prouver que le Coran avait tort

`tiktok-short-1-lahab-en-tiktok.mp4`, signée `@quran.words.daily` · 1:14 · 9:16 · TikTok · couverture : `tiktok-short-1-lahab-en-cover.jpg`

**TikTok · Titre**

```text
One sentence could have proved the Quran wrong
Une seule phrase aurait pu prouver que le Coran avait tort
```

**TikTok · Description**

```text
Quran 111:1-5 · Tawfiq As-Sayegh · Saheeh International · Muhammad Hamidullah
```

**TikTok · Hashtags (5)**

```text
#AbuLahab #Quran #Islam #Muslim #QuranRecitation
```

## Short 4 · Have you ever wished you could just disappear? · T'as déjà voulu juste disparaître ?

tiktok-short-4-maryam-tiktok.mp4 (pas encore rendue : pas de voix), signée `@quran.words.daily` · 1:20 (estimée) · 9:16 · TikTok

**TikTok · Titre**

```text
Have you ever wished you could just disappear?
```
"""

CALENDAR = """## Le calendrier

| Date | Quoi | Où | Fichiers | Texte |
| --- | --- | --- | --- | --- |
| lun. 30 nov. | Abou Lahab | TikTok (brouillon) | release `page-tiktok` | `publication-tiktok.md` : « Short 1 » |
"""


def paris(day, hhmm):
    return datetime.fromisoformat(f"{day}T{hhmm}:00+01:00")


def settings():
    return R.settings(load(), load().root / "config" / "themes-tiktok.yaml")


def sources():
    videos = T.parse("tiktok", TEXTS)
    rows = cal.rows(CALENDAR, date(2026, 11, 30))
    for row in rows:
        cal.resolve(row, videos, ["tiktok"])
    return R.Sources(videos, rows)


def test_the_settings_say_11_00_tiktok_alone_without_metas_check_from_the_30th():
    s = settings()
    assert s["time"] == "11:00" and s["platforms"] == ["tiktok"] and str(s["from"]) == "2026-11-30"
    assert not s.get("rights_check")                  # the owner's decision, 2026-11-29
    assert s["calendar"] == "docs/retention/calendar-tiktok.md"


def test_a_tiktok_only_line_of_files_and_its_cards_are_read():
    v = T.parse("tiktok", TEXTS)["tiktok/short-1"]
    assert (v.tiktok, v.cover, v.video, v.seconds, v.platforms) == (
        "tiktok-short-1-lahab-en-tiktok.mp4", "tiktok-short-1-lahab-en-cover.jpg", "", 74, ["tiktok"])
    assert v.captions["tiktok"].startswith("One sentence could have proved the Quran wrong\nUne seule phrase")
    assert v.captions["tiktok"].rstrip().endswith("#QuranRecitation") and not v.pending
    assert not T.parse("tiktok", TEXTS)["tiktok/short-4"].tiktok     # not rendered yet: no file named


def test_the_day_is_due_at_11_00_paris_and_a_day_without_a_row_sends_nothing():
    s, src = settings(), sources()
    assert R.due(s, {"posts": {}}, src, paris("2026-11-30", "10:39")) is None
    row = R.due(s, {"posts": {}}, src, paris("2026-11-30", "10:42"))
    assert row.day == date(2026, 11, 30) and set(row.videos) == {"tiktok"}
    assert R.due(s, {"posts": {}}, src, paris("2026-11-30", "14:01")) is None
    assert R.due(s, {"posts": {}}, src, paris("2026-12-05", "11:00")) is None


class FakePub:
    def __init__(self, name, check=("complete", False)):
        self.name, self.check, self.calls = name, check, []

    def prepare(self, reel):
        self.calls.append(("prepare", reel))
        if self.check == "upload fails":
            from quran_reels.publishers.base import PublisherError
            raise PublisherError("upload refused")
        return f"{self.name}-draft-{len(self.calls)}"

    def rights(self, object_id):
        status, matches = self.check
        return RightsCheck(self.name, status, matches_found=matches)

    def commit(self, draft_id, reel):
        self.calls.append(("commit", reel))
        return PublishResult(self.name, PublishStatus.PUBLISHED, remote_id="1")

    def publish(self, reel, dry_run=False):
        self.calls.append(("publish", reel))
        return PublishResult(self.name, PublishStatus.DRAFT, remote_id="v_inbox~1")

    def remove(self, object_id):
        self.calls.append(("remove", object_id))


@pytest.fixture
def run(tmp_path, monkeypatch):
    cfg = load()

    def go(pubs, check=True):
        path = cfg.root / "config" / "themes-tiktok.yaml"
        if check:                                     # the setting that brings Meta's check back
            path = tmp_path / "themes-tiktok-checked.yaml"
            path.write_text(yaml.safe_dump(settings() | {"rights_check": ["facebook", "instagram"]}), encoding="utf-8")

        def download(s, doc, name, folder):
            f = tmp_path / "files" / name
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_bytes(b"x")
            return f
        asked = []

        def make(cfg, s, row, wanted):
            asked.append(list(wanted))
            return pubs
        out = R.run(cfg, tmp_path / "themes-tiktok.json", now=paris("2026-11-30", "10:45"), src=sources(),
                    download=download, encode=lambda video: video.with_name(video.stem + "-instagram.mp4"),
                    publish_file=lambda path: f"https://example.org/reels/{path.name}",
                    make_publishers=make, report=tmp_path / "report.json",
                    settings_path=path)
        state = json.loads((tmp_path / "themes-tiktok.json").read_text())["posts"]["2026-11-30"]
        return out, state, asked
    return go


def pubs(fb=("complete", False), ig=("complete", False)):
    return {"facebook": FakePub("facebook", fb), "instagram": FakePub("instagram", ig), "tiktok": FakePub("tiktok")}


def test_the_channel_sends_the_draft_directly_without_meta(run):
    p = pubs()
    out, state, asked = run(p, check=False)
    assert asked == [["tiktok"]] and not out["failed"]
    assert not p["facebook"].calls and not p["instagram"].calls
    assert p["tiktok"].calls[0][0] == "publish"
    assert p["tiktok"].calls[0][1].video.name == "tiktok-short-1-lahab-en-tiktok.mp4"
    assert state["results"]["tiktok"]["status"] == "draft" and not state["results"]["tiktok"].get("rights")


def test_the_draft_has_its_own_entry_on_the_page_a_publier_with_its_caption(run, tmp_path):
    """The owner, 2026-12-02: no caption to copy for the TikTok draft on « À publier ». The channel's run and the
    Page's wrote the same theme/<day>/reel.json, and the Page's, two hours later, replaced it."""
    out, _, _ = run(pubs(), check=False)
    item = out["items"][0]
    assert item["key"] == "theme:2026-11-30-tiktok" and item["caption"].startswith("One sentence could")
    assert R.item_key(sources().rows[0]) == "theme:2026-11-30"          # the Page's own key is unchanged

    class Hosting:
        def publish(self, files, message, derived=None):
            self.files = files
    report = tmp_path / "report.json"
    hosting = Hosting()
    R.page_files(report, hosting=hosting)
    assert list(hosting.files) == ["theme/2026-11-30-tiktok/reel.json"]
    meta = json.loads(hosting.files["theme/2026-11-30-tiktok/reel.json"])
    assert meta["tiktok"].startswith("One sentence could have proved the Quran wrong")
    from quran_reels import feed
    assert feed.entry(meta)["tiktok"] == meta["tiktok"]


def test_with_the_setting_the_draft_goes_after_metas_check_and_nothing_is_published_on_meta(run):
    p = pubs()
    out, state, asked = run(p)
    assert asked == [["facebook", "instagram", "tiktok"]] and not out["failed"]
    assert [c[0] for c in p["facebook"].calls] == ["prepare", "remove"]       # checked, then deleted
    assert [c[0] for c in p["instagram"].calls] == ["prepare"]                # never published
    sent = p["tiktok"].calls[0][1]
    assert p["tiktok"].calls[0][0] == "publish" and sent.video.name == "tiktok-short-1-lahab-en-tiktok.mp4"
    assert sent.caption.startswith("One sentence could have proved the Quran wrong")
    assert p["facebook"].calls[0][1].video.name == "tiktok-short-1-lahab-en-tiktok.mp4"    # the same file
    assert p["instagram"].calls[0][1].video_url.endswith("tiktok-short-1-lahab-en-tiktok-instagram.mp4")
    assert set(state["results"]) == {"tiktok"} and state["results"]["tiktok"]["status"] == "draft"
    assert set(state["results"]["tiktok"]["rights"]) == {"facebook", "instagram"}


def test_a_match_sends_no_draft(run):
    p = pubs(ig=("complete", True))
    out, state, _ = run(p)
    assert not any(c[0] == "publish" for c in p["tiktok"].calls)
    assert state["results"]["tiktok"]["status"] == "blocked" and out["failed"] == ["tiktok"]


def test_no_check_no_draft_and_a_later_run_tries_again(run):
    p = pubs(fb="upload fails")
    _, state, _ = run(p)
    assert not p["tiktok"].calls and state["results"]["tiktok"]["status"] == "failed"
    assert "vérification des droits de Meta" in state["results"]["tiktok"]["error"]
    assert not R.done(state["results"]["tiktok"])


def test_instagram_that_meta_could_not_check_twice_is_set_aside_when_facebook_is_clean(run):
    p = pubs(ig=("error", False))
    _, state, _ = run(p)
    assert p["tiktok"].calls and state["results"]["tiktok"]["status"] == "draft"


def test_the_tiktok_channel_has_its_own_failure_issue_and_its_own_files():
    assert notify.ALERTS["tiktok"] not in (notify.ALERTS["themes"], notify.ALERTS["ma3ak"], notify.ALERTS["daily"])
    wf = yaml.safe_load((load().root / ".github" / "workflows" / "themes.yml").read_text(encoding="utf-8"))
    env = wf["jobs"]["post"]["env"]
    assert "themes-tiktok.json" in env["STATE_FILE"] and "config/themes-tiktok.yaml" in env["SETTINGS"]
    assert "tiktok" in wf[True]["workflow_dispatch"]["inputs"]["page"]["options"]


def test_a_video_whose_section_says_it_is_not_validated_is_pending_alone():
    """The TikTok series grows a video at a time (2026-11-29): the 5th, not validated yet, says so in its section, and
    the four validated ones go on (a « pas encore validé » of the head would have held them all back)."""
    text = TEXTS.replace("tiktok-short-4-maryam-tiktok.mp4 (pas encore rendue : pas de voix), signée",
                         "tiktok-short-4-maryam-tiktok.mp4 (pas encore rendue : pas de voix), signée") \
        .replace("**TikTok · Titre**\n\n```text\nHave you ever",
                 "Texte **proposé par la session, pas encore validé par le propriétaire** : quran-reels n'en publie rien."
                 "\n\n**TikTok · Titre**\n\n```text\nHave you ever")
    videos = T.parse("tiktok", text)
    assert videos["tiktok/short-4"].pending and not videos["tiktok/short-1"].pending
