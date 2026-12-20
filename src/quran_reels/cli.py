"""Command line entry point: quran-reels ingest|render|publish|run|catalog."""

from __future__ import annotations

import argparse
import pathlib
import sys

from quran_reels import config


def _reciter_for(cfg, key: str):
    """$QURAN_REELS_RECITER, or else the reciter the rotation chooses for this passage."""
    import os

    from quran_reels import reciters as rec
    from quran_reels.config import RECITER_ENV

    if os.environ.get(RECITER_ENV) or not rec.rotation(cfg):
        return cfg
    name, _ = rec.choose(cfg, key, [])
    print(f"{key}: {name} (content.rotation)", file=sys.stderr)
    return rec.with_reciter(cfg, name)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="quran-reels")
    sub = parser.add_subparsers(dest="command", required=True)

    ingest = sub.add_parser("ingest", help="download the datasets into .cache/")
    ingest.add_argument("--passage", help="also fetch glosses and audio for e.g. 93:1-3")
    ingest.add_argument("--all-glosses", action="store_true",
                        help="download every gloss entry (about 2,400 requests, resumable)")
    ingest.add_argument("--refresh", action="store_true", help="download again what is cached")

    render = sub.add_parser("render", help="build the MP4 for a passage or a short surah")
    render.add_argument("passage", help="e.g. 2:1-5, or 93 for a whole surah that fits")
    render.add_argument("--hook", action="store_true",
                        help="open on the question of video.hook, as a morning reel of the run")
    render.add_argument("--reciter", help="this reciter instead of the rotation's choice")

    lg = sub.add_parser("long", help="a whole surah as one long 16:9 video for YouTube")
    lg_sub = lg.add_subparsers(dest="long_command", required=True)
    for name, text in (("render", "render it: out/long/<slug>.mp4 and its thumbnail"),
                       ("publish", "render it, Meta's check, upload it once to YouTube")):
        p_ = lg_sub.add_parser(name, help=text)
        p_.add_argument("surah", type=int)
        p_.add_argument("--reciter", help="instead of platforms.youtube.reciter")
        if name == "publish":
            p_.add_argument("--state", type=pathlib.Path, default=pathlib.Path("long.json"),
                            help="what was uploaded (state branch: long.json)")
            p_.add_argument("--video", type=pathlib.Path, help="an MP4 rendered by `long render`")
            p_.add_argument("--dry-run", action="store_true",
                            help="Meta's check only, nothing uploaded")

    passages = sub.add_parser("passages", help="split a surah into passages of about a minute")
    passages.add_argument("surah", type=int)
    passages.add_argument("--from", dest="first", type=int, default=1, metavar="AYAH",
                          help="start at this ayah (the ayahs before are published apart)")

    split = sub.add_parser("split", help="reciter with one file per surah: find where each "
                                         "ayah starts (speech recognition), check, write "
                                         "config/splits/ (needs the asr extra)")
    split.add_argument("passages", nargs="*", help="surahs (114) or passages (2:255-257): "
                                                   "only their ayahs are checked")
    split.add_argument("--force", action="store_true", help="check again what is checked")
    split.add_argument("--audit", action="store_true",
                       help="check the cuts of the committed splits of these surahs (each ayah "
                            "keeps its words) and add the word times of long ayahs")
    split.add_argument("--fix", action="store_true",
                       help="with --audit: split again the surahs with a bad cut, checking "
                            "again every ayah that was checked")
    split.add_argument("--upcoming", type=int, metavar="DAYS",
                       help="the passages of the next DAYS days, for every reciter of "
                            "content.rotation (the prepare workflow)")
    split.add_argument("--state", default="state/published.json")

    publish = sub.add_parser("publish", help="publish a reel (Facebook, Instagram, TikTok draft)")
    publish.add_argument("target", help="out/093_001-011.mp4, or a passage/surah to render first")
    publish.add_argument("--dry-run", action="store_true",
                         help="stop before publishing: Facebook draft, Instagram container")
    publish.add_argument("--platform", action="append",
                         choices=["facebook", "instagram", "tiktok"],
                         help="repeat for several; default: enabled platforms in project.yaml")

    check = sub.add_parser("meta-check", help="check the Meta Page token (fails < 14 days)")
    check.add_argument("--platform", action="append", choices=["facebook", "instagram"])

    auth_url = sub.add_parser("tiktok-auth-url",
                              help="print the TikTok sign-in URL (needs TIKTOK_CLIENT_KEY)")
    auth_url.add_argument("--state", default="quran-reels")
    auth = sub.add_parser("tiktok-auth", help="exchange the TikTok code, save the refresh token")
    auth.add_argument("--code", help="default: $TIKTOK_AUTH_CODE or the workflow input")
    yurl = sub.add_parser("youtube-auth-url",
                          help="print the Google sign-in URL (needs YOUTUBE_CLIENT_ID)")
    yurl.add_argument("--state", default="quran-reels")
    yurl.add_argument("--upload", action="store_true",
                      help="the uploads' sign-in (YOUTUBE_UPLOAD_REFRESH_TOKEN), not the statistics'")
    yurl.add_argument("--playlists", action="store_true",
                      help="the playlists' sign-in (YOUTUBE_PLAYLISTS_REFRESH_TOKEN)")
    ych = sub.add_parser("youtube-channel",
                         help="the channel's keywords and description (config/channel.yaml)")
    ych.add_argument("--apply", action="store_true", help="change them (default: dry run)")
    ypl = sub.add_parser("youtube-playlists",
                         help="put the channel's videos in their playlists (config/playlists.yaml)")
    ypl.add_argument("--state", default="state-branch",
                     help="checkout of the state branch (insights.json, published.json)")
    ypl.add_argument("--dry-run", action="store_true", help="print what would be done")
    yauth = sub.add_parser("youtube-auth",
                           help="exchange the Google code, save YOUTUBE_REFRESH_TOKEN (read only) "
                                "or YOUTUBE_UPLOAD_REFRESH_TOKEN (uploads)")
    yauth.add_argument("--code", help="default: $YOUTUBE_AUTH_CODE or the workflow input")

    plan = sub.add_parser("plan", help="split every surah; --write freezes config/plan.yaml")
    plan.add_argument("--write", action="store_true")

    sub.add_parser("series-check", help="check config/series: whole sentences, duration")

    st = sub.add_parser("state", help="the publication state (published.json, branch state)")
    st_sub = st.add_subparsers(dest="state_command", required=True)
    ro = st_sub.add_parser("reopen", help="a slot whose posts were deleted: its passage is "
                                          "published again (next run in its window, or next "
                                          "slot of its queue)")
    ro.add_argument("slot", help="day/slot, e.g. 2026-11-05/evening")
    ro.add_argument("--why", required=True, help="kept with the old record")
    ro.add_argument("--claimed", action="store_true",
                    help="its recording was claimed: never choose its reciter again")
    ro.add_argument("--state", default="state/published.json")
    rc = st_sub.add_parser("record", help="a slot published by hand (publish-test, mode "
                                          "publish): write it as the daily run would, so "
                                          "that its passage is not published again")
    rc.add_argument("slot", help="day/slot, e.g. 2026-11-05/evening")
    rc.add_argument("--publish", required=True,
                    help="publish.json of the run that posted it (publish-test artifact: "
                         "<reciter>/<passage>/publish.json)")
    rc.add_argument("--reciter", help="its reciter (id of content.reciters), for the rotation")
    rc.add_argument("--state", default="state/published.json")

    cal = sub.add_parser("calendar", help="what the next days publish (nothing is published)")
    cal.add_argument("--days", type=int, default=14)
    cal.add_argument("--state", default="state/published.json")
    cal.add_argument("--from", dest="start", help="first day, YYYY-MM-DD (default: today)")

    for name, text in (("daily", "publish the slots due now (config/schedule.yaml)"),
                       ("run", "same as daily")):
        d = sub.add_parser(name, help=text)
        d.add_argument("--state", default="state/published.json")
        d.add_argument("--now", help="ISO date-time instead of now, for tests")
        d.add_argument("--dry-run", action="store_true", help="drafts only, state unchanged")
        d.add_argument("--check", action="store_true", help="only say whether a slot is due")
        d.add_argument("--force", action="store_true", help="even if schedule.enabled is false")
        d.add_argument("--without", action="append", default=[],
                       choices=("facebook", "instagram", "tiktok"),
                       help="leave this platform out, this run only (repeatable)")

    img = sub.add_parser("images", help="daily image posts (docs/images.md)")
    img_sub = img.add_subparsers(dest="images_command", required=True)
    b = img_sub.add_parser("build", help="rules 1-4 → config/image-candidates.yaml")
    b.add_argument("--surah", type=int, action="append", help="only this surah (repeatable)")
    for name, text in (("next", "what the next days post (nothing is published)"),
                       ("render", "render the next days' posts into out/images/ (preview)")):
        n = img_sub.add_parser(name, help=text)
        n.add_argument("--days", type=int, default=7)
        n.add_argument("--kind", default="word", choices=["word", "ayah"])
        n.add_argument("--from", dest="start", help="first day, YYYY-MM-DD (default: today)")
        n.add_argument("--state", default="state/images.json")
    r = img_sub.add_parser("run", help="post the image formats due now (config/images.yaml)")
    r.add_argument("--state", default="state/images.json")
    r.add_argument("--now", help="ISO date-time instead of now, for tests")
    r.add_argument("--dry-run", action="store_true", help="nothing posted, state unchanged")
    r.add_argument("--check", action="store_true", help="only say whether a post is due")

    bgs = sub.add_parser("backgrounds", help="background clips")
    bgs_sub = bgs.add_subparsers(dest="backgrounds_command", required=True)
    se = bgs_sub.add_parser("search", help="Pixabay candidates per theme (to check frame by frame)")
    se.add_argument("--theme", action="append", help="only this theme (repeatable)")
    se.add_argument("--per-theme", type=int, default=4)
    se.add_argument("--out", default="out/pixabay/candidates.json")
    mo = bgs_sub.add_parser("motion", help="how fast clips move (max_motion in backgrounds.yaml)")
    mo.add_argument("files", nargs="*", help="video files; default: every Pixabay clip listed "
                                             "(their previews)")

    cat = sub.add_parser("catalog", help="read-only catalogue for the owner (docs/catalog.md)")
    cat_sub = cat.add_subparsers(dest="catalog_command", required=True)
    cb = cat_sub.add_parser("build", help="write the static catalogue: HTML, data.json, previews")
    cb.add_argument("--out", default="out/catalog")
    cb.add_argument("--state", help="checkout of the state branch (published.json, images.json, "
                                    "splits/); default: none, an empty state")
    cb.add_argument("--previous", help="the deployed data.json (URL or file): a published reel "
                                       "keeps the background computed when it was first seen")
    cb.add_argument("--clip-candidates", help="candidates.json of the backgrounds-search workflow")
    cb.add_argument("--manifests", action="append", default=[],
                    help="folder holding manifest.json of rendered reels (repeatable; out/ is read)")
    cb.add_argument("--no-previews", action="store_true", help="no clip previews (no ffmpeg)")
    cb.add_argument("--days", type=int, default=14)
    cb.add_argument("--meanings-minutes", type=float,
                    help="minutes of Muyassar downloads for the on-demand form (default 15; "
                         "0: only what is cached)")

    ins = sub.add_parser("insights", help="statistics of the Page (docs/insights.md), read only")
    ins_sub = ins.add_subparsers(dest="insights_command", required=True)
    ic = ins_sub.add_parser("collect", help="read Facebook and Instagram numbers → insights.json")
    ic.add_argument("--state", default="state", help="checkout of the state branch")
    ic.add_argument("--dry-run", action="store_true", help="read, print, save nothing")
    ic.add_argument("--file", default="insights.json",
                    help="where the numbers go in the state branch (insights-ma3ak.json: the test page)")
    ic.add_argument("--themes-state", default="themes.json",
                    help="the state of the theme videos of that page (themes-ma3ak.json: the test page)")
    iy = ins_sub.add_parser("youtube", help="read the channel's YouTube numbers → insights.json")
    iy.add_argument("--state", default="state", help="checkout of the state branch")
    iy.add_argument("--dry-run", action="store_true", help="read, print, save nothing")
    iyd = ins_sub.add_parser("youtube-detail",
                             help="each video's traffic sources, countries, retention → a JSON "
                                  "file (read only, nothing saved on the state branch)")
    iyd.add_argument("--out", default="youtube-detail.json")
    iyd.add_argument("--days", type=int, default=30, help="videos published in the last N days")
    ii = ins_sub.add_parser("import-youtube",
                            help="a YouTube Studio export (zip or its per-video CSV) → the JSON "
                                 "line for insights.yml's `manual` (impressions, ctr, viewed_pct)")
    ii.add_argument("--zip", help="the zip YouTube Studio exports")
    ii.add_argument("--csv", help="the per-video table alone")
    ii.add_argument("--state", default="state", help="checkout of the state branch")
    ii.add_argument("--seen", help="YYYY-MM-DD, the day of the export (default: today)")
    ist = ins_sub.add_parser("import-stats",
                             help="the Sunday reading of the stats repository (TikTok, YouTube "
                                  "Studio, Business Suite) → the JSON line for insights.yml's "
                                  "`manual` (docs/insights.md)")
    ist.add_argument("--stats", required=True, help="checkout of quran-words-daily-stats")
    ist.add_argument("--state", default="state", help="checkout of the state branch")
    ist.add_argument("--days", type=int, default=35,
                     help="only the videos published in the last N days of each reading")
    ist.add_argument("--date", help="YYYY-MM-DD, that day's reading (default: the newest)")
    ia = ins_sub.add_parser("add", help="numbers read on a screenshot (YouTube, TikTok)")
    ia.add_argument("--state", default="state", help="checkout of the state branch")
    ia.add_argument("--json", required=True,
                    help='one entry or a list: {"platform": "youtube", "video": "dua/short-1", '
                         '"published": "2026-11-17", "seen": "2026-11-22", '
                         '"metrics": {"views": 340, "avg_watch": 41}}')

    th = sub.add_parser("themes", help="the theme videos of quran-themes-demo on the Page "
                                       "(docs/themes.md)")
    th_sub = th.add_subparsers(dest="themes_command", required=True)
    tr = th_sub.add_parser("run", help="publish the day's theme video when it is due")
    tr.add_argument("--state", default="state/themes.json")
    tr.add_argument("--dry-run", action="store_true",
                    help="upload, read Meta's checks, delete; nothing public, nothing recorded")
    tr.add_argument("--day", help="YYYY-MM-DD: that day's video, whatever the time (dry run)")
    tr.add_argument("--platform", action="append", choices=("facebook", "instagram", "tiktok"))
    tr.add_argument("--check", action="store_true", help="only say whether one is due")
    tr.add_argument("--now", help="pretend it is this time (ISO), for --check")
    tr.add_argument("--settings", help="another page's settings (config/themes-ma3ak.yaml: the test "
                                       "page); default config/themes.yaml, the Page")
    tc = th_sub.add_parser("check", help="the next days: each row tied to a video, files public")
    tc.add_argument("--days", type=int, default=14)
    tc.add_argument("--settings", help="another page's settings (config/themes-ma3ak.yaml)")
    tf = th_sub.add_parser("files", help="the day's video on the page publier.html (feed.py)")
    tf.add_argument("--report", default="out/themes-report.json")

    from quran_reels.ondemand import cli as on_demand_cli

    on_demand_cli.add_parser(sub)

    note = sub.add_parser("notify", help="GitHub issues: failure alert, captions to copy")
    note.add_argument("--outcome", required=True, help="the job status: success or failure")
    note.add_argument("--run-url", required=True)
    note.add_argument("--owner", help="assigned to the failure issue (push notification)")
    note.add_argument("--report", help="default: out/daily-report.json")
    note.add_argument("--missed", default="",
                      help="slots no run took (output `missed` of `quran-reels daily --check`)")
    note.add_argument("--alert", choices=("daily", "images", "themes", "ma3ak", "tiktok", "matin"), default="daily",
                      help="which failure issue this workflow opens and closes")

    args = parser.parse_args(argv)
    cfg = config.load()

    if args.command == "ingest":
        from quran_reels import ingest as ingest_mod

        ingest_mod.run(cfg, passage=args.passage, all_glosses=args.all_glosses,
                       refresh=args.refresh)
        return 0

    if args.command == "passages":
        from quran_reels.selector.plan import plan_surah

        for p in plan_surah(cfg, args.surah, first=args.first):
            notes = [n for n, on in (("whole surah", p.whole_surah),
                                     ("cut inside a tafsir group", p.relaxed)) if on]
            print(f"{p.key:<10} {p.seconds:6.1f} s  {', '.join(notes)}".rstrip())
        return 0

    if args.command == "split" and args.upcoming:
        import os
        import subprocess
        from datetime import UTC, date, datetime
        from pathlib import Path

        from quran_reels import reciters as rec
        from quran_reels.config import RECITER_ENV
        from quran_reels.passage import for_day
        from quran_reels.selector.calendar import State, load_schedule, load_series, preview

        series = load_series(cfg)
        sched = load_schedule(cfg, series)
        today = datetime.now(UTC).astimezone(sched.tz).date()
        # The days of a pause count as if published nothing: its queues wait, and the passages
        # that come first once the reels are back on are these, kept checked meanwhile. Each
        # with the day it is due: on the basmala's days off, a reciter's basmala does not have
        # to be checked for it (passage.for_day).
        days: dict[str, date] = {}
        state = Path(args.state)
        if state.is_dir():                  # a checkout of the state branch
            state = state / "published.json"
        for day, _, _, item in preview(sched, series, State.load(state), today,
                                       args.upcoming, skip_paused=False):
            if item:
                days.setdefault(item.key, day)
        keys = list(days)
        if sched.pause and (sched.pause.end is None or sched.pause.end >= today):
            print(f"reels paused {sched.pause}: these passages come first after the pause")
        print(f"next {args.upcoming} days: {' '.join(keys)}")
        # The rotation's reciters, and the one a platform always takes even when he is out
        # of the rotation (platforms.youtube.reciter). One process per reciter: its own sources.
        for name in dict.fromkeys([*rec.rotation(cfg), *rec.fixed_reciters(cfg)]):
            if not cfg.content["reciters"][name].get("surah_url"):
                continue                    # one file per ayah (EveryAyah): nothing to split
            env = {**os.environ, RECITER_ENV: name}
            subprocess.run(["quran-reels", "split", *keys], env=env, check=False)
        missing = []                        # a reciter may fail; a passage must have one
        for key in keys:
            ready = [o.name for o in rec.options(for_day(cfg, days[key]), key)
                     if o.seconds is not None]
            print(f"{key:<12} {', '.join(ready) or 'NO RECITER READY'}")
            if not ready:
                missing.append(key)
        # A platform's own reciter not ready: that passage gets nothing there (YouTube). Not
        # red, the other platforms publish; said days ahead, so that the split can be fixed.
        for platform in cfg.project.get("platforms") or {}:
            gaps: dict[str, str] = {}
            for key in keys:
                gaps |= rec.fixed_gaps(for_day(cfg, days[key]), platform, [key])
            if gaps:
                own = rec.fixed_on(cfg, platform)
                text = "; ".join(f"{key} ({reason})" for key, reason in gaps.items())
                print(f"::warning title={platform} reciter not ready::"
                      f"{platform} takes {own} only, and he is not ready for {text}: nothing "
                      f"for {platform} on these passages until his split of them is checked "
                      f"({RECITER_ENV}={own} quran-reels split <passage>; a bad cut: "
                      f"split --audit --fix <surah>)")
        if missing:
            print(f"no reciter ready for {', '.join(missing)}: nothing would be published",
                  file=sys.stderr)
        return 1 if missing else 0

    if args.command == "split":
        from quran_reels.sources import Sources
        from quran_reels.sources.surah_audio import SurahFiles

        if not args.passages:
            raise SystemExit("quran-reels split: give passages, or --upcoming DAYS")
        src = Sources.from_config(cfg)
        if not isinstance(src.audio, SurahFiles):
            raise SystemExit(f"{cfg.content['reciter']['name']}: one file per ayah, nothing to "
                             f"split (choose one with QURAN_REELS_RECITER)")
        from quran_reels.models import parse_passage
        from quran_reels.sources.surah_audio import MIN_MATCH

        src.quran.ensure(src.translation_slug)
        if args.audit:
            bad = 0
            for key in args.passages:
                surah = parse_passage(key if ":" in key else f"{key}:1-1")[0]
                if not src.audio.split_path(surah).is_file():
                    continue
                problems = src.audio.audit(surah)
                for label, problem in problems.items():
                    print(f"{src.audio.reciter} {surah}:{label}: {problem}")
                if problems and args.fix:
                    checked = {k for k, v in src.audio.matches(surah).items() if v >= MIN_MATCH}
                    if "basmala" in problems:       # refused: checked again all the same
                        checked.add("basmala")
                    try:
                        src.audio.make_split(surah, checked)
                        problems = src.audio.audit(surah)
                    except SystemExit as e:
                        print(e, file=sys.stderr)
                    for label, problem in problems.items():
                        print(f"{src.audio.reciter} {surah}:{label}: still {problem}")
                bad += bool(problems)
                print(f"{src.audio.reciter} {surah}: "
                      + ("cuts ok" if not problems else f"{len(problems)} segments to fix"))
            return 1 if bad else 0
        failed = []
        for key in args.passages:
            surah, start, end = parse_passage(key if ":" in key else f"{key}:1-999")
            end = min(end, src.quran.chapters[surah]["verses_count"])
            check = {str(a) for a in range(start, end + 1)}
            if surah not in (1, 9):
                check.add("basmala")
            done = {k for k, v in src.audio.matches(surah).items() if v >= MIN_MATCH}
            if "basmala" in check & done:
                # Checked, but by recognition alone, which does not hear a letter of ayah 1
                # left at its end: asked again on the recording, and cut again if it is wrong
                # (Tawfiq As-Sayegh 29, 2026-11-11). The prepare workflow runs this nightly.
                try:
                    problem = src.audio.basmala_problem(surah)
                except Exception as e:      # noqa: BLE001  (no recording: checked as before)
                    problem = ""
                    print(f"warning: {key}: basmala not read again: {type(e).__name__}: {e}",
                          file=sys.stderr)
                if problem:
                    print(f"{key}: {src.audio.reciter}: basmala cut again ({problem})",
                          file=sys.stderr)
                    done.discard("basmala")
            if check <= done and not args.force:
                print(f"{key}: already checked ({src.audio.split_path(surah)})")
                continue
            try:
                src.audio.make_split(surah, None if ":" not in key else check)
            except SystemExit as e:
                print(e, file=sys.stderr)
                failed.append(key)
            except Exception as e:      # noqa: BLE001  (this passage only: the next ones go on)
                print(f"{src.audio.reciter} {key}: cannot be split: {type(e).__name__}: {e}; "
                      f"nothing rendered", file=sys.stderr)
                failed.append(key)
        if failed:
            print(f"not ready: {', '.join(failed)}", file=sys.stderr)
        return 1 if failed else 0

    if args.command == "long":
        from quran_reels import longvideo

        if args.long_command == "render":
            result = longvideo.render(cfg, args.surah, args.reciter)
            print(result.video)
            return 0
        return longvideo.publish(cfg, args.surah, args.state, dry_run=args.dry_run,
                                 reciter=args.reciter, video=args.video)

    if args.command == "render":
        from datetime import datetime
        from zoneinfo import ZoneInfo

        from quran_reels.render import render_passage
        from quran_reels.selector.plan import resolve

        key = resolve(cfg, args.passage)
        if args.reciter:
            from quran_reels.reciters import with_reciter

            rcfg = with_reciter(cfg, args.reciter)
        else:
            rcfg = _reciter_for(cfg, key)
        today = datetime.now(ZoneInfo("Europe/Paris")).date()
        print(render_passage(rcfg, key, hook_day=today if args.hook else None,
                             day=today).video)
        return 0

    if args.command == "meta-check":
        from quran_reels.publish import meta_check, platforms_for

        _, _, report = meta_check(cfg, platforms_for(cfg, args.platform))
        print(report.summary())
        return 0

    if args.command == "publish":
        from pathlib import Path

        from quran_reels import publish as publish_mod

        platforms = publish_mod.platforms_for(cfg, args.platform)
        if not platforms:
            raise SystemExit("no platform to publish to (see platforms in config/project.yaml)")
        meta = [p for p in platforms if p in publish_mod.META]
        checked = publish_mod.meta_check(cfg, meta) if meta else None  # before rendering
        video = Path(args.target)
        if video.suffix != ".mp4":
            from datetime import datetime
            from zoneinfo import ZoneInfo

            from quran_reels.render import render_passage
            from quran_reels.selector.plan import resolve

            key = resolve(cfg, args.target)
            cfg = _reciter_for(cfg, key)
            video = render_passage(cfg, key,
                                   day=datetime.now(ZoneInfo("Europe/Paris")).date()).video
        elif not video.is_file():
            raise SystemExit(f"{video}: no such file")
        return publish_mod.run(cfg, video, platforms, dry_run=args.dry_run, checked=checked)

    if args.command == "tiktok-auth-url":
        import os

        from quran_reels.publishers.tiktok import auth_url

        if not os.environ.get("TIKTOK_CLIENT_KEY"):
            raise SystemExit("TIKTOK_CLIENT_KEY not set; on a phone use docs/tiktok-login.html")
        conf = cfg.project["platforms"]["tiktok"]
        print(auth_url(os.environ["TIKTOK_CLIENT_KEY"], conf["redirect_uri"], args.state))
        return 0

    if args.command == "youtube-channel":
        from quran_reels import channel

        return channel.run(cfg.root, dry_run=not args.apply)

    if args.command == "youtube-playlists":
        from pathlib import Path

        from quran_reels import playlists

        return playlists.run(cfg.root, Path(args.state), dry_run=args.dry_run)

    if args.command in ("youtube-auth-url", "youtube-auth"):
        import os

        from quran_reels.insights import collect as insights_collect
        from quran_reels.insights import youtube

        redirect = (insights_collect.settings(cfg).get("youtube") or {})["redirect_uri"]
        if args.command == "youtube-auth-url":
            print(youtube.auth_url(os.environ["YOUTUBE_CLIENT_ID"], redirect, args.state,
                                   upload=args.upload, playlists=args.playlists))
            return 0
        return youtube.auth(redirect, args.code)

    if args.command == "tiktok-auth":
        from quran_reels import publish as publish_mod

        return publish_mod.tiktok_auth(cfg, args.code)

    if args.command == "plan":
        from quran_reels.selector.calendar import write_plan
        from quran_reels.selector.plan import plan_surah

        if args.write:
            print(write_plan(cfg))
            return 0
        n = sum(len(plan_surah(cfg, s)) for s in range(1, 115))
        print(f"{n} passages (add --write to save config/plan.yaml)")
        return 0

    if args.command == "state" and args.state_command == "record":
        import json
        from pathlib import Path

        from quran_reels.selector.calendar import (
            State,
            load_schedule,
            load_series,
            record_by_hand,
        )

        try:
            posted = json.loads(Path(args.publish).read_text(encoding="utf-8"))
        except (OSError, ValueError) as e:
            raise SystemExit(f"{args.publish}: not a publish.json ({e})") from None
        if posted.get("dry_run"):
            raise SystemExit(f"{args.publish} is a dry run: nothing was published")
        series = load_series(cfg)
        path = Path(args.state)
        state = State.load(path)
        record = record_by_hand(load_schedule(cfg, series), series, state, args.slot,
                                posted["passage"], posted["results"], args.reciter)
        state.save(path)
        done = record["item"] in state.queue(record["queue"])["done"]
        print(f"{args.slot}: {record['passage']} recorded ("
              + ", ".join(f"{p} {r['status']}" for p, r in record["results"].items())
              + f"); queue {record['queue']} "
              + ("moves on" if done else "keeps it first: no platform has it"))
        return 0

    if args.command == "state" and args.state_command == "reopen":
        from pathlib import Path

        from quran_reels.selector.calendar import State, reopen

        path = Path(args.state)
        state = State.load(path)
        record = reopen(state, args.slot, args.why, args.claimed)
        state.save(path)
        print(f"{args.slot}: {record['passage']} ({record.get('reciter') or 'reciter unknown'}) "
              f"back at the head of queue {record['queue']}"
              + (f"; {record['reciter']} never chosen again" if args.claimed
                 and record.get("reciter") else ""))
        return 0

    if args.command == "series-check":
        from quran_reels.selector.calendar import check_series, load_series

        bad = 0
        for c in check_series(cfg, load_series(cfg)):
            if c.problems:
                long_only = all(p.startswith("longer than max_seconds") for p in c.problems)
                bad += not long_only
                print(f"{'note' if long_only else 'ERROR'} {c.series}: {c.key} "
                      f"{'; '.join(c.problems)}")
        print("series OK" if not bad else f"{bad} passage(s) to fix")
        return 1 if bad else 0

    if args.command == "calendar":
        from datetime import UTC, date, datetime
        from pathlib import Path

        from quran_reels.selector.calendar import State, load_schedule, load_series, preview

        series = load_series(cfg)
        sched = load_schedule(cfg, series)
        path = Path(args.state)
        if path.is_dir():                   # a checkout of the state branch
            path = path / "published.json"
        state = State.load(path)
        start = (date.fromisoformat(args.start) if args.start
                 else datetime.now(UTC).astimezone(sched.tz).date())
        if not sched.enabled:
            print("(schedule disabled: this is what it would publish)")
        if sched.pause and (sched.pause.end is None or sched.pause.end >= start):
            print(f"(reels paused {sched.pause}: nothing on those days, the queues wait)")
        from quran_reels import reciters as rec

        order = {s.name: i for i, s in enumerate(sorted(sched.slots, key=lambda s: s.at))}
        recent = rec.recent_reciters(state, order)
        from quran_reels.passage import for_day

        for day, slot, queue, item in preview(sched, series, state, start, args.days):
            what = f"{item.key:<10} {item.label_en or item.series.id}" if item else "— nothing left"
            reciter = ""
            dcfg = for_day(cfg, day)            # without the basmala on its days off
            if item and rec.rotation(cfg):
                done = state.slot(day, slot.name) or {}
                try:
                    name = done.get("reciter") or rec.choose(
                        dcfg, item.key, recent, rec.claimed_reciters(state))[0]
                    secs = rec.passage_seconds(rec.with_reciter(dcfg, name), item.key).seconds
                    reciter = f"  [{name}, {secs} s]"
                    recent.append(name)
                except SystemExit:
                    reciter = "  [no reciter ready: quran-reels split " + item.key + "]"
            if item and dcfg is not cfg:
                reciter += "  (no basmala)"
            print(f"{day:%a %Y-%m-%d} {slot.at:%H:%M} {queue:<8} {what}{reciter}")
        return 0

    if args.command in ("daily", "run"):
        from datetime import datetime
        from pathlib import Path

        from quran_reels import daily

        now = datetime.fromisoformat(args.now) if args.now else None
        return daily.run(cfg, Path(args.state), now=now, dry_run=args.dry_run,
                         check=args.check, force=args.force,
                         report=cfg.out / "daily-report.json", without=tuple(args.without))

    if args.command == "images":
        return _images(cfg, args)

    if args.command == "backgrounds" and args.backgrounds_command == "motion":
        from pathlib import Path

        from quran_reels.sources.backgrounds import motion
        from quran_reels.sources.pixabay import Pixabay

        limit = float(cfg.backgrounds.get("max_motion") or 0)
        if args.files:
            clips = [(Path(f).name, Path(f)) for f in args.files]
        else:
            client = Pixabay(cfg.cache)
            clips = [(c["id"], client.preview(client.video(int(c["pixabay_id"])) or
                                              {"id": c["pixabay_id"]}))
                     for c in cfg.backgrounds.get("backgrounds") or [] if c.get("pixabay_id")]
        fast = 0
        for name, path in clips:
            score = motion(path)
            over = bool(limit) and score > limit
            fast += over
            print(f"{score:6.2f}  {name}" + ("  ← faster than max_motion" if over else ""))
        return 1 if fast else 0

    if args.command == "backgrounds":
        import json
        from pathlib import Path

        from quran_reels.sources.pixabay import candidates

        found = candidates(cfg, args.theme, args.per_theme)
        out = Path(args.out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(found, ensure_ascii=False, indent=1), encoding="utf-8")
        for c in found:                 # one line each: public metadata only, never the key
            print(json.dumps(c, ensure_ascii=False))
        print(f"{len(found)} candidates → {out}", file=sys.stderr)
        return 0

    if args.command == "catalog":
        import os
        from pathlib import Path

        from quran_reels import catalog
        from quran_reels.sources import SPLITS_ENV

        state = Path(args.state) if args.state else None
        if state and not state.is_dir():
            raise SystemExit(f"--state {state}: no such folder (a checkout of the state branch)")
        if state and (state / "splits").is_dir() and not os.environ.get(SPLITS_ENV):
            os.environ[SPLITS_ENV] = str(state / "splits")     # splits of the prepare workflow
        out = catalog.build(cfg, Path(args.out), state, previous=args.previous,
                            clip_candidates=Path(args.clip_candidates) if args.clip_candidates
                            else None, manifests=[Path(m) for m in args.manifests],
                            previews=not args.no_previews, days=args.days,
                            meanings_budget=None if args.meanings_minutes is None
                            else args.meanings_minutes * 60)
        print(out / "index.html")
        return 0

    if args.command == "on-demand":
        return on_demand_cli.run(cfg, args)

    if args.command == "themes":
        from datetime import date, datetime
        from pathlib import Path

        from quran_reels.themepub import run as themes

        if args.themes_command == "files":
            return themes.page_files(Path(args.report))
        if args.themes_command == "check":
            lines, problems = themes.check_upcoming(
                cfg, days=args.days, settings_path=Path(args.settings) if args.settings else None)
            print("\n".join(lines))
            for p in problems:
                print(f"PROBLÈME {p}", file=sys.stderr)
            return 1 if problems else 0
        if args.day and not args.dry_run:
            raise SystemExit("--day is for a dry run only: the real run publishes today's video")
        out = themes.run(cfg, Path(args.state), dry_run=args.dry_run,
                         now=datetime.fromisoformat(args.now) if args.now else None,
                         day=date.fromisoformat(args.day) if args.day else None,
                         platforms=args.platform, check=args.check,
                         report=cfg.out / "themes-report.json",
                         settings_path=Path(args.settings) if args.settings else None)
        if args.check:
            import os

            if os.environ.get("GITHUB_OUTPUT"):
                with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as f:
                    f.write(f"due={'true' if out['due'] else 'false'}\n")
            return 0
        return 1 if out.get("failed") else 0

    if args.command == "insights":
        import json
        from pathlib import Path

        from quran_reels.insights import collect as insights

        if args.insights_command == "youtube-detail":
            from quran_reels.insights import youtube, youtube_detail

            try:
                print(youtube_detail.main(Path(args.out), days=args.days))
            except youtube.YouTubeError as e:
                print(f"::error::YouTube non lu : {e}")
                return 1
            return 0
        if args.insights_command == "import-youtube":
            from quran_reels.insights import youtube_import

            if bool(args.zip) == bool(args.csv):
                raise SystemExit("insights import-youtube: give --zip or --csv (one of them)")
            return youtube_import.main(Path(args.zip) if args.zip else None,
                                       Path(args.csv) if args.csv else None,
                                       Path(args.state), args.seen)
        if args.insights_command == "import-stats":
            import os
            from datetime import datetime

            from quran_reels.insights import stats_import
            from quran_reels.insights import themes as themes_mod

            try:      # the theme videos, known by their title; without them, nothing is sent
                index, _ = themes_mod.load_github(insights.settings(cfg)["themes"],
                                                  datetime.now(insights.PARIS).date(),
                                                  os.environ.get("GITHUB_TOKEN"))
            except Exception as e:     # noqa: BLE001
                raise SystemExit(f"insights import-stats: quran-themes-demo not read "
                                 f"({type(e).__name__}): run it again") from None
            return stats_import.main(Path(args.stats), Path(args.state), index, args.days,
                                     args.date)
        state = Path(args.state)
        if args.insights_command == "collect":
            if not state.is_dir():
                raise SystemExit(f"--state {state}: no such folder (a checkout of the state branch)")
            return insights.main_collect(cfg, state, dry_run=args.dry_run, file=args.file,
                                         themes_state=args.themes_state)
        if args.insights_command == "youtube":
            from quran_reels.insights import youtube

            if not state.is_dir():
                raise SystemExit(f"--state {state}: no such folder (a checkout of the state branch)")
            import os
            from datetime import datetime

            from quran_reels.insights import themes as themes_mod

            s = insights.settings(cfg)
            try:      # the theme videos, recognised by their title (as on Facebook and Instagram)
                index, _ = themes_mod.load_github(s["themes"], datetime.now(insights.PARIS).date(),
                                                  os.environ.get("GITHUB_TOKEN"))
            except Exception as e:     # noqa: BLE001  (the reels are still matched)
                index = None
                print(f"::warning::vidéos thématiques non lues ({type(e).__name__})")
            try:
                print(youtube.collect(state / "insights.json", s, dry_run=args.dry_run,
                                      themes=index))
            except youtube.YouTubeError as e:
                print(f"::warning::YouTube non lu : {e}")
                return 1
            return 0
        entries = json.loads(args.json)
        entries = entries if isinstance(entries, list) else [entries]
        try:
            n = insights.add_manual(state / "insights.json", entries)
        except ValueError as e:
            raise SystemExit(f"insights add: {e}") from None
        print(f"insights: {n} manual entr{'y' if n == 1 else 'ies'} saved")
        return 0

    if args.command == "notify":
        from pathlib import Path

        from quran_reels import notify

        report = Path(args.report) if args.report else cfg.out / "daily-report.json"
        return notify.run(report, args.outcome, args.run_url, args.owner,
                          missed=[k for k in args.missed.split(",") if k], alert=args.alert)

    print(f"'{args.command}' is not implemented yet", file=sys.stderr)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())


def _images(cfg: config.Config, args) -> int:
    from datetime import UTC, date, datetime
    from pathlib import Path

    from quran_reels.images import candidates as cand_mod
    from quran_reels.images import daily as images_daily
    from quran_reels.images.select import ImageState, load_exclusions, upcoming
    from quran_reels.sources import Sources

    if args.images_command == "build":
        src = Sources.from_config(cfg)
        words_out, ayahs_out, left_out = cand_mod.build(cfg, src, surahs=args.surah)
        if args.surah:
            print(f"{len(words_out)} words, {len(ayahs_out)} ayahs (not written: --surah)")
            for c in words_out:
                print(c.row())
            return 0
        path = cand_mod.write(cfg, words_out, ayahs_out, left_out)
        print(f"{path}: {len(words_out)} words, {len(ayahs_out)} ayahs")
        for reason, n in sorted(left_out.items()):
            print(f"  left out, {reason}: {n}")
        return 0

    if args.images_command == "run":
        now = datetime.fromisoformat(args.now) if args.now else None
        return images_daily.run(cfg, Path(args.state), now=now, dry_run=args.dry_run,
                                check=args.check, report=cfg.out / "images-report.json")

    # next / render: the coming days, from the state, nothing published
    settings = images_daily.settings(cfg)
    conf = (settings.get("formats") or {}).get(args.kind) or {}
    start = date.fromisoformat(args.start) if args.start else datetime.now(UTC).date()
    picks = upcoming(cand_mod.load(cfg, args.kind), ImageState.load(Path(args.state)),
                     args.kind, conf.get("seed", "quran-words-daily"), load_exclusions(cfg),
                     start, args.days)
    if not conf.get("enabled"):
        print(f"({args.kind} is disabled in config/images.yaml: this is what it would post)")
    src = Sources.from_config(cfg)
    src.quran.ensure(src.translation_slug)
    if args.images_command == "next":
        from quran_reels.arabic import words
        from quran_reels.models import AyahRef
        from quran_reels.passage import shown_words

        for day, c in picks:
            name = src.quran.chapters[c.surah]["name_simple"]
            what = ""
            if c.kind == "word":
                ref = AyahRef(c.surah, c.ayah)
                what = shown_words(words(src.quran.text([ref])[ref]), c.positions)
            a, b = c.context
            shown = f"{c.surah}:{a}" if a == b else f"{c.surah}:{a}-{b}"
            print(f"{day:%a %Y-%m-%d}  {c.key:<9} {name:<16} {what:<18} image 2: {shown}")
        return 0

    from quran_reels.images.cards import CardRenderer

    with CardRenderer(cfg) as renderer:
        for day, c in picks:
            post = images_daily.render(cfg, src, args.kind, day, c, cfg.out / "images",
                                       renderer=renderer)
            print(f"{day}  {c.key}  {post.folder}")
    return 0

