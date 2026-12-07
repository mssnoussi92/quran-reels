"""The morning theme videos (owner's decision, 2026-12-02: « pauser pendant une semaine les reels de récitation la
semaine prochaine et tester ces vidéos thématiques à partir du lundi »; his choices the same day: on every platform,
Al-Kahf keeps its Friday 11): the six shorts of the hook pilot of quran-themes-demo at 10:00 Paris (his choice of the same
evening: « changer les heures pour 10h et 16h ») on 7-10, 12 and 13 December, with the workflow `themes` and
`page: matin`; no reel on those days (config/schedule.yaml)."""
from datetime import date, datetime

import yaml

from quran_reels import notify
from quran_reels.config import load
from quran_reels.selector.calendar import load_schedule
from quran_reels.themepub import calendar as cal
from quran_reels.themepub import run as R
from quran_reels.themepub import texts as T

TEXTS = """# But Allah Said · بس ربنا قال : textes de publication

Légendes courtes **validées par le propriétaire le 2026-12-02**.

## Short 2 · They say money can't buy happiness… really? · بيقولوا: الفلوس ما بتجيبش سعادة… بجد؟

`accroches-short-2-ghina.mp4`, signée `@quran_words_daily` · 0:39 · 9:16 · Facebook, Instagram, YouTube Shorts · couverture : `accroches-short-2-ghina-cover.jpg`

**Facebook · Titre**

```text
بيقولوا: الفلوس ما بتجيبش سعادة… بجد؟
They say money can't buy happiness… really?
```

**Facebook · Description**

```text
Hook (ar)
Hook (en)
```

**Facebook · Hashtags (3)**

```text
#a #b #c
```

**Instagram · Titre**

```text
بيقولوا: الفلوس ما بتجيبش سعادة… بجد؟
They say money can't buy happiness… really?
```

**Instagram · Description**

```text
Hook (ar)
Hook (en)
```

**Instagram · Hashtags (5)**

```text
#a #b #c #d #e
```

**YouTube · Titre (70/100)**

```text
بيقولوا: الفلوس ما بتجيبش سعادة… بجد؟ · They say money can't buy happiness… really?
```

**YouTube · Description**

```text
The long description
```

**YouTube · Crédits**

```text
Quoted:
• a source
```

**YouTube · Hashtags (5)**

```text
#a #b #c #d #e
```
"""

CALENDAR = """## Le calendrier

| Date | Quoi | Où | Fichiers | Texte |
| --- | --- | --- | --- | --- |
| mar. 8 déc. | « بس ربنا قال » 2 : l'argent | Facebook, Instagram, YouTube | release `accroches-candidate` | `publication-accroches.md` : « Short 2 » |
"""


def paris(day, hhmm):
    return datetime.fromisoformat(f"{day}T{hhmm}:00+01:00")


def settings():
    return R.settings(load(), load().root / "config" / "themes-matin.yaml")


def sources():
    videos = T.parse("accroches", TEXTS)
    rows = cal.rows(CALENDAR, date(2026, 12, 8))
    for row in rows:
        cal.resolve(row, videos, ["facebook", "instagram", "youtube"])
    return R.Sources(videos, rows)


def test_the_settings_say_10_00_on_the_pages_platforms_from_the_7th():
    s = settings()
    assert s["time"] == "10:00" and s["platforms"] == ["facebook", "instagram", "youtube"]
    assert str(s["from"]) == "2026-12-07" and s["calendar"] == "docs/retention/calendar-matin.md"
    assert not s.get("rights_check") and not s.get("times")     # Meta's check of Facebook and Instagram, as at 16:00


def test_the_days_row_is_due_at_10_00_paris_on_its_own_page_entry():
    s, src = settings(), sources()
    assert R.due(s, {"posts": {}}, src, paris("2026-12-08", "09:39")) is None
    row = R.due(s, {"posts": {}}, src, paris("2026-12-08", "09:43"))
    assert row.day == date(2026, 12, 8) and set(row.videos) == {"facebook", "instagram", "youtube"}
    assert R.item_key(row, s) == "theme:2026-12-08-matin"     # never the 16:00 video's entry
    assert R.due(s, {"posts": {}}, src, paris("2026-12-08", "13:01")) is None
    assert R.due(s, {"posts": {}}, src, paris("2026-12-09", "10:00")) is None


def test_no_reel_on_the_sketch_and_hook_days_al_kahf_on_fridays_reels_back_on_the_21st():
    sched = load_schedule(load())
    morning = next(s for s in sched.slots if s.name == "morning")
    evening = next(s for s in sched.slots if s.name == "evening")
    off = [date(2026, 12, d) for d in (7, 8, 9, 10, 12, 13)]
    assert not any(morning.on(d) for d in off)
    assert morning.on(date(2026, 12, 6)) and morning.on(date(2026, 12, 11))
    # The week of the 14th the same (owner's choices, 2026-12-06): the sketches of « فيه ناس كده »,
    # Al-Kahf on Friday 18; Sunday 20 is episode 6's (validated on 2026-12-07), the reels back on Monday 21.
    assert not any(morning.on(date(2026, 12, d)) for d in (14, 15, 16, 17, 19, 20))
    assert morning.on(date(2026, 12, 18)) and morning.on(date(2026, 12, 21))
    assert evening.on(date(2026, 12, 6)) and not evening.on(date(2026, 12, 5))   # Sundays only until the 6th
    # Owner's choices, 2026-12-06: the du'a every evening from the 7th, Fridays and the 13th included,
    # with a TikTok draft for this slot alone.
    assert all(evening.on(date(2026, 12, d)) for d in range(7, 21))
    assert evening.also == ("tiktok",) and morning.also == ()
    assert sched.queue_for(evening, date(2026, 12, 11)) == "themes"
    assert sched.queue_for(morning, date(2026, 12, 11)) == "kahf"


def test_the_morning_has_its_own_failure_issue_state_and_settings():
    assert notify.ALERTS["matin"] not in (notify.ALERTS[k] for k in ("themes", "ma3ak", "tiktok", "daily"))
    wf = yaml.safe_load((load().root / ".github" / "workflows" / "themes.yml").read_text(encoding="utf-8"))
    env = wf["jobs"]["post"]["env"]
    assert "themes-matin.json" in env["STATE_FILE"] and "config/themes-matin.yaml" in env["SETTINGS"]
    assert "matin" in wf[True]["workflow_dispatch"]["inputs"]["page"]["options"]


def test_from_the_3rd_the_morning_reel_is_at_10_00_and_the_theme_video_at_16_00():
    """Owner's choice, 2026-12-02 (« changer les heures pour 10h et 16h », from the 3rd)."""
    sched = load_schedule(load())
    morning = next(s for s in sched.slots if s.name == "morning")
    assert f"{morning.at:%H:%M}" == "10:00"
    page = R.settings(load(), load().root / "config" / "themes.yaml")
    assert R.time_for(page, date(2026, 12, 2)) == "13:00"
    assert R.time_for(page, date(2026, 12, 3)) == "16:00"
    assert R.time_for(page, date(2026, 12, 6)) == "16:00"         # Sundays too: the stickman shorts
