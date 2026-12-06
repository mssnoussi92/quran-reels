---
name: weekly-review
description: The review of the Page for the owner of Quran Words Daily (his « revue », weekly, on Sunday at 20:23) - read the statistics (insights.json on the state branch, the catalogue's « Statistiques » page) and the Sunday reading of the private stats repository mssnoussi92/quran-words-daily-stats (TikTok, YouTube Studio, Business Suite), import that reading into the page (quran-reels insights import-stats), read the calendars (reels of quran-reels, theme videos of quran-themes-demo, the TikTok channel's drafts), the stocks and every point left for this review in docs/insights.md (a trial to judge, a question to ask), and propose one to three changes for the next two weeks, each with its evidence and how sure it is. Use when the weekly scheduled task fires, and whenever the owner says, in any session and in any words, « on commence la revue », « la revue (du dimanche, de la semaine) », « on fait le point », « fais le point sur les chiffres », « qu'est-ce que disent les stats », or asks what the numbers say; screenshots sent on their own go to the skill record-stats.
---

# Weekly review (Sunday)

## When the owner asks for it

Owner's request, 2026-11-17: every session must know what to do when he says « on commence la revue (dimanche) »,
« on fait le point », « la revue de la semaine » or anything like it, in quran-reels, quran-themes-demo or the planner.

- **Now, with him** (he says it on the day, or « maintenant », « vas-y »): do the review below in this conversation.
  Give him the findings in the chat, short, and each decision as a choice question (CLAUDE.md, « Les questions,
  toujours à choix »), one at a time where one depends on another; then write the issue (step 6) as the record.
- **For a day to come** (« dimanche », « on fait le point dimanche »): the scheduled task « Revue de la semaine
  (Quran Words Daily) » does it every Sunday at **20:23** Paris (`list_triggers`; 09:23 until 2026-12-06: moved after
  the Sunday reading, owner's choice) and writes the issue; check it is enabled, and write what this review must look
  at in docs/insights.md (« À la revue du <date> », a PR he merges), since that is what the task reads. Say so in one
  line. If he wants it with him instead, it is the case above.
- **Unclear which** (« on commence la revue » on a weekday): ask, with a choice question: « Maintenant
  (Recommandé) » or « Dimanche à 20:23, la revue automatique ».
- From a quran-themes-demo session: this file is
  https://raw.githubusercontent.com/mssnoussi92/quran-reels/main/.claude/skills/weekly-review/SKILL.md (that
  repository's skill `weekly-review` points here); attach quran-reels with `add_repo` when its tools are needed.

## The review

The owner decides; the review proposes. Nothing here publishes, changes a calendar or a file on
`main` by itself: a change the owner accepts goes through the usual way (a PR in quran-reels,
`docs/retention/calendar.md` in quran-themes-demo with his word). The one thing it saves is the import of the
Sunday reading (step 3: the owner's choice, 2026-12-06, numbers from a file, not read by eye). Read docs/insights.md
first (« Le relevé du dimanche »).

0. **What this review must look at.** In docs/insights.md, every section « À regarder à la prochaine revue » and
   « À la revue du <date> » that is not done yet (a trial to judge, a question to ask the owner): each one gets its
   answer in the review, with its numbers. Once answered, a PR moves it to what was decided.
1. **Read the numbers.** `git fetch origin state && git show origin/state:insights.json`, and
   the page https://mssnoussi92.github.io/quran-reels/catalog/stats.html (its dashboard: kinds at
   48 h, audits, before / after each trial, YouTube detail, missing data). For any audit, start from
   https://mssnoussi92.github.io/quran-reels/catalog/dataset.json (one row per video and platform,
   docs/insights.md, « Le tableau de bord »); judge each trial of `trials` in config/insights.yaml
   whose window has passed, and add the ones that shipped since. Check `updated` (less
   than 36 h old), the last run (`stopped`, `errors`): a relevé that did not run is said first,
   with the run link (workflow `insights`). For Facebook, Instagram and YouTube, these API numbers are the reference.
2. **Read the calendars.** `quran-reels calendar --days 21 --state <state checkout>/published.json` (reels; `pip install -e .`
   first if the command is missing), `docs/retention/calendar.md` of quran-themes-demo (themes: what is published,
   struck; what is « à faire »). Note the **stock**: the first day without a theme video, three weeks ahead.
   Then the TikTok channel (drafts at 11:00, not the Page): `docs/retention/calendar-tiktok.md` of quran-themes-demo
   against `themes-tiktok.json` on the state branch (each draft sent), and its **stock**, the first day without a line
   (a day without a line sends nothing; the free voice allows 3 to 5 of its videos a week, so a stock under three
   weeks is said). Judge its videos against the pilot's own criterion, `docs/tiktok.md` of quran-themes-demo
   (« Le pilote »), with the Sunday reading (step 3).
3. **The Sunday reading (stats repository).** The owner's decision, 2026-12-06: it replaces the TikTok screenshots and
   the YouTube Studio export; screenshots are no longer asked for.
   - Attach it: `add_repo` (owner `mssnoussi92`, repo `quran-words-daily-stats`, read; it is private), clone it
     shallow, as the tool says. The newest folder of `tiktok/snapshots/`, `youtube/snapshots/`, `meta/snapshots/`
     must be today's or yesterday's; if not, say it first (« pas de relevé cette semaine »), review with the API
     numbers alone and ask him (choice) whether to do it again once he has read the studios.
   - Import it into the page: a checkout of the state branch (`git worktree add <dir> origin/state`), then
     `quran-reels insights import-stats --stats <stats checkout> --state <dir> > line.json`. Read its stderr: the
     count per platform, and every line « non rattachée » (a title no video has, a post the API has not read yet):
     say them in the issue, never send them by hand. Then dispatch `insights.yml` on `main` with that line as
     `manual` (the line is too long for `-f`):
     `python3 -c 'import json,sys; print(json.dumps({"ref": "main", "inputs": {"manual": open(sys.argv[1]).read().strip()}}))' line.json > body.json`,
     `gh api -X POST repos/mssnoussi92/quran-reels/actions/workflows/insights.yml/dispatches --input body.json`.
     Only one at a time (the `insights` group keeps one waiting run). Wait for it (`gh api
     "repos/mssnoussi92/quran-reels/actions/workflows/insights.yml/runs?per_page=1"`, then the run every 2 minutes);
     its log says « insights: N manual entries saved »; the workflow `catalog` rebuilds the page after it.
   - Read what is not imported: `reports/<day>.md` (the facts of the week; its ideas, if any, are not proposals),
     `python3 tools/compare_snapshots.py all` (what each video gained in the week), TikTok's traffic and countries,
     and the columns the extraction adds (`quality` of the Meta reels, `drop_at_s` on TikTok). TikTok numbers are
     lifetime totals at the reading, videos of 1 to 7 days: compare at equal age, never at 48 h.
   - A screenshot the owner sends anyway (a Sunday without a reading): the skill `record-stats`.
4. **What the data says.** Compare kinds at 48 h (medians, n). Below 3 videos or 12 points,
   say « pas encore de différence » — never a conclusion from noise. Look for: the hook (first
   frame), the share of the video watched, shares and saves, follows; the film against its
   shorts on Facebook; the series against the stories; whether the Word of the day takes reach
   from the videos (three posts a day). The day and the kind of video go together in the grid:
   say so when it matters (the morning reels are recitations, the afternoon theme videos).
5. **Propose one to three changes**, each: what, why (the numbers, with n), how sure, what it
   costs, and what would make us change our mind. **The proposals of the week are made here only** (owner's choice,
   2026-12-06): an idea of the stats report is weighed like any other, against his decisions (CLAUDE.md), the trials
   and the calendars. Contradict the owner where the evidence points elsewhere (CLAUDE.md). « Ne rien changer cette
   semaine » is a valid proposal.
6. **Write it up**: an issue « 📊 Revue de la semaine du <date> » in quran-reels (label none), in
   French, short: état (relevé de la nuit, relevé du dimanche et son import, stock), ce que disent les chiffres,
   propositions, questions au propriétaire. End with the link to the statistics page. The scheduled task's answer
   (a push notification) is three lines and the issue link.
