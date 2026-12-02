"""quran-reels notify: tell the owner, through GitHub issues, what the daily run did.

- A failed run opens the issue «⚠️ Publication quotidienne en échec», assigned to the owner
  (a push notification in the GitHub app), or comments on it if it is already open. The next
  run that publishes comments and closes it.
- Every publishing run updates the issue «📋 Légendes à copier (TikTok, YouTube)»: the
  captions of the latest videos as TikTok takes them (5 hashtags at most), to paste on its
  drafts. caption.txt, in the run's artifact, keeps every hashtag (YouTube).
  Editing it notifies nobody; TikTok already notifies its drafts.

Input: out/daily-report.json, written by `quran-reels daily`. Uses the gh CLI with the
workflow's token (permissions: issues: write). Nothing here contains a secret: errors are
built without tokens, as in the logs, which are public too.
"""

from __future__ import annotations

import json
import os
import re
import subprocess
from collections.abc import Callable
from datetime import date
from pathlib import Path

from quran_reels.feed import PAGE
from quran_reels.models import ASIDE

FAILURE_TITLE = "⚠️ Publication quotidienne en échec"
CAPTIONS_TITLE = "📋 Légendes à copier (TikTok, YouTube)"
# Each workflow closes only its own alert: a Word of the day posted at 12:30 closed the alert of
# the morning reel that had not gone out (2026-11-15, the Meta token cut by a password change).
IMAGES_FAILURE_TITLE = "⚠️ Image du jour en échec"
THEMES_FAILURE_TITLE = "⚠️ Vidéo thématique en échec"
MA3AK_FAILURE_TITLE = "⚠️ Page test « معاك 5 ثواني » en échec"     # its own issue (2026-11-19)
TIKTOK_FAILURE_TITLE = "⚠️ Brouillon TikTok en échec"                # the TikTok channel (2026-11-29)
MATIN_FAILURE_TITLE = "⚠️ Vidéo thématique du matin en échec"       # the morning calendar (2026-12-02)
ALERTS = {"daily": FAILURE_TITLE, "images": IMAGES_FAILURE_TITLE, "themes": THEMES_FAILURE_TITLE,
          "ma3ak": MA3AK_FAILURE_TITLE, "tiktok": TIKTOK_FAILURE_TITLE,
          "matin": MATIN_FAILURE_TITLE}
KEEP_CAPTIONS = 4               # the last two days

_DAYS = ["lun.", "mar.", "mer.", "jeu.", "ven.", "sam.", "dim."]
_MONTHS = ["janv.", "févr.", "mars", "avr.", "mai", "juin", "juil.", "août", "sept.", "oct.",
           "nov.", "déc."]
_STATUS = {"published": "publié", "draft": "brouillon", "ready": "prêt (dry run)",
           "manual": "à publier à la main", "cancelled": "annulé (pas mis en ligne)",
           "failed": "échec",
           "blocked": "bloqué par la vérification des droits",
           "removed": "retiré après publication (Meta l'a rendu muet ou bloqué)"}


def _when(item: dict) -> str:
    d = date.fromisoformat(item["day"])
    return f"{_DAYS[d.weekday()]} {d.day} {_MONTHS[d.month - 1]} · {item['time']}"


def _results(item: dict, errors: bool = False) -> str:
    parts = []
    for platform, r in item["results"].items():
        label = ("brouillon dans ta boîte TikTok" if (platform, r["status"]) == ("tiktok", "draft")
                 else _STATUS.get(r["status"], r["status"]))
        label = f"[{label}]({r['url']})" if r.get("url") else label
        parts.append(f"{platform} : {label}")
    out = " · ".join(parts)
    if errors:
        out += "".join(f"\n  - {p} : `{r['error']}`" for p, r in item["results"].items()
                       if r.get("error"))
    return out


def failure_text(report: dict | None, run_url: str) -> str:
    lines = [f"Run : {run_url}", ""]
    if not report or not (report.get("items") or report.get("errors")):
        lines.append("Le run a échoué avant de publier : ouvre le lien ci-dessus (journal).")
    for item in (report or {}).get("items", []):
        lines.append(f"- **{_when(item)} · {item['passage']}** — {_results(item, errors=True)}")
    for e in (report or {}).get("errors", []):
        lines += ["", "```text", e.strip(), "```"]
    aside = any(r.get("status") == "blocked" and ASIDE in (r.get("error") or "")
                for i in (report or {}).get("items", []) for r in i["results"].values())
    blocked = any(r.get("status") == "blocked" and ASIDE not in (r.get("error") or "")
                  for i in (report or {}).get("items", []) for p, r in i["results"].items()
                  if p != "youtube")
    youtube = {r.get("status") for i in (report or {}).get("items", [])
               for p, r in i["results"].items() if p == "youtube"}
    themes = any(str(i.get("key", "")).startswith("theme:") for i in (report or {}).get("items", []))
    if blocked and themes:
        lines += ["", ("⛔ Meta a reconnu un contenu protégé dans la vidéo thématique (ou n'a pas pu "
                       "vérifier) : rien n'est publié, sur aucune plateforme, et elle n'est pas "
                       "réessayée. À voir dans une session de quran-themes-demo (la récitation, "
                       "l'ambiance ou le clip en cause), puis `page-files` et une publication à "
                       "la main.")]
    elif blocked:
        lines += ["", ("⛔ Meta a reconnu un contenu protégé (ou n'a pas pu vérifier) : rien n'est "
                       "publié, sur aucune plateforme, et le créneau n'est pas réessayé. Le passage "
                       "reste en tête de sa file : changer de récitateur (config/project.yaml → "
                       "content.reciter) avant la prochaine publication.")]
    if aside:
        lines += ["", ("⚠️ Instagram : Meta n'a pas pu faire la vérification des droits (« error », "
                       "deux envois, aucune correspondance) et Facebook ne trouvait rien sur le "
                       "même reel : il est publié sur les autres plateformes, pas sur Instagram "
                       "(ton choix du 2026-11-20). Rien à faire ; le créneau n'est pas réessayé.")]
    if "blocked" in youtube:
        lines += ["", ("📺 Meta a reconnu un contenu protégé dans la version YouTube (ou n'a pas pu "
                       "la vérifier) : elle n'est pas mise sur YouTube, ni réessayée ; le reel du "
                       "jour est sorti ailleurs. Rien à faire de plus.")]
    if "failed" in youtube:
        lines += ["", ("📺 YouTube : la mise en ligne du Short a échoué (détail ci-dessus). Quand "
                       "YouTube n'a rien reçu, le run suivant du créneau réessaie ; sinon (ou en "
                       "attendant) le MP4 et ses textes sont sur la page « À publier » : à mettre "
                       "à la main, comme avant, et rien ne la remettra.")]
    claimed = any(r.get("status") == "removed" or "À RETIRER À LA MAIN" in (r.get("error") or "")
                  for i in (report or {}).get("items", []) for r in i["results"].values())
    if claimed:
        lines += ["", ("🔇 Meta a rendu muet ou bloqué ce reel après sa publication (revendication "
                       "d'un ayant droit, détail ci-dessus) : il est retiré de Facebook et "
                       "d'Instagram (sauf mention « À RETIRER À LA MAIN »), **ne publie pas le "
                       "brouillon TikTok**. Le récitateur est écarté pour de bon (branche `state`, "
                       "`claimed`) et le passage sera republié au prochain créneau de sa file avec "
                       "un autre récitateur.")]
    lines += ["", ("Un créneau en échec est réessayé à chaque passage du workflow pendant 3 h "
                   "(une fois par heure). Ce ticket se ferme tout seul à la prochaine "
                   "publication réussie.")]
    return "\n".join(lines)


def missed_text(missed: list[str], run_url: str) -> str:
    """Slots no run ever took (daily: calendar.missed_slots), seen by a later run."""
    def when(key: str) -> str:
        day, slot = key.split("/")
        d = date.fromisoformat(day)
        return f"{_DAYS[d.weekday()]} {d.day} {_MONTHS[d.month - 1]} · {slot}"

    which = "ce créneau" if len(missed) == 1 else "ces créneaux"
    head = (f"⏰ **Créneau jamais tenté : {', '.join(when(k) for k in missed)}.** Aucune "
            f"publication n'est enregistrée pour {which} : aucun run n'a tourné dans sa fenêtre "
            "de 3 h (tâche planifiée Claude non lancée, ou GitHub n'a démarré aucun job), ou sa "
            "file était vide.")
    lines = [head, "",
             ("Rien n'est perdu : le passage sort au prochain créneau de sa file. À regarder : "
              "la session « Quran Words Daily – planificateur » et ses tâches planifiées, puis "
              "les runs du workflow daily ce jour-là."), "", f"Vu par : {run_url}"]
    return "\n".join(lines)


def _uploaded(item: dict) -> dict | None:
    """YouTube's answer when the run put the Short there (platforms.youtube.upload)."""
    r = (item.get("results") or {}).get("youtube") or {}
    return r if r.get("status") == "published" else None


def _youtube(item: dict) -> list[str]:
    """What to put on YouTube when it is not this video (daily.youtube_version): its own
    reciter's version (`always`: platforms.youtube.reciter), or another reciter's when
    Content ID claims this one; or nothing at all. Nothing to do when the run uploaded it."""
    y = item.get("youtube")
    if y and "file" in y:       # a theme video's texts for YouTube: its notes say what goes where
        return []
    done = _uploaded(item)
    if done:
        by = f", récitée par {y['label']} (pas cette vidéo)" if y and y.get("label") else ""
        link = f"[mis en ligne par le run]({done['url']})" if done.get("url") else \
            "mis en ligne par le run"
        return ["", f"**YouTube : {link}**{by}. Rien à faire."]
    tried = (item.get("results") or {}).get("youtube") or {}
    note = [] if not tried else [
        "", (f"**YouTube : la mise en ligne par le run n'a pas abouti** "
             f"({tried.get('error') or tried.get('status')}) : à la main, comme avant.")]
    if not y:
        return note
    if not y.get("reciter"):
        if y.get("always"):
            return ["", (f"**YouTube : rien pour ce créneau, ne pas y mettre cette vidéo** : "
                         f"sur YouTube, toujours {y.get('wanted', '')}, et il n'est pas prêt "
                         f"pour ce passage ({y.get('error', '')}).")]
        return ["", (f"**YouTube : ne pas mettre cette vidéo** (récitateur revendiqué par "
                     f"Content ID) ; pas d'autre version : {y.get('error', '')}")]
    files = item.get("files") or {}
    where = (f"[ce MP4]({files['youtube_mp4']}), récitée par {y['label']}"
             if files.get("youtube_mp4") else
             f"`{y['video']}`, récitée par {y['label']}, dans l'artefact « reel » du run")
    reason = ("sur YouTube, sans la question du début : l'essai la laisse de côté" if y.get("plain")
              else f"sur YouTube, toujours {y['label']}" if y.get("always") else
              f"{y['instead_of']} y est revendiqué par Content ID")
    return [*note, "", f"**YouTube : pas cette vidéo** ({reason}) mais {where}. Sa légende :",
            "", "```text", y["caption"].strip(), "```"]


def _files(item: dict) -> list[str]:
    """Direct downloads (release `reels`) and the YouTube page, from ondemand.flow.daily_files.
    No YouTube page nor command when nothing goes to YouTube for this slot."""
    f = item.get("files")
    if not f:
        return []
    if not f.get("youtube_mp4") or _uploaded(item):
        return ["", f"⬇️ [MP4]({f['mp4']})"]
    return ["", (f"⬇️ [MP4]({f['mp4']}) · 📺 [YouTube : MP4, titre, description, hashtags à "
                 f"copier]({f['page']})"),
            f"Mis en ligne sur YouTube ? Commente ici `{f['command']} <lien>`"]


def _entry(item: dict, dry_run: bool) -> str:
    title = f"### {_when(item)} · {item['passage']}" + (" (dry run)" if dry_run else "")
    if item.get("label"):
        title += f" · {item['label']}"
    return "\n".join([f"<!-- entry {item['key']} -->", title, "", _results(item), *_files(item),
                      "", "```text", item["caption"].strip(), "```", *_youtube(item),
                      *(item.get("notes") or [])])


_ENTRY = re.compile(r"<!-- entry (\S+) -->")


def _has_caption(item: dict) -> bool:
    """A caption to copy, for a video that went out somewhere (not one stopped by the rights
    check)."""
    results = item["results"].values()
    return bool(item.get("caption")) and not any(r.get("status") == "removed" for r in results) \
        and any(r.get("status") in ("published", "draft", "ready") for r in results)


def merge_captions(body: str, report: dict, keep: int = KEEP_CAPTIONS) -> str:
    """The captions issue body: the report's entries first, then the previous ones."""
    old: dict[str, str] = {}
    marks = list(_ENTRY.finditer(body or ""))
    for k, m in enumerate(marks):
        end = marks[k + 1].start() if k + 1 < len(marks) else len(body)
        old[m[1]] = body[m.start():end].strip()
    new = {i["key"]: _entry(i, report.get("dry_run", False))
           for i in reversed(report.get("items", [])) if _has_caption(i)}
    entries = list(new.items()) + [(k, v) for k, v in old.items() if k not in new]
    head = (f"📱 **Tout est sur une page à lien fixe, plus simple sur le téléphone : {PAGE}** "
            "(textes à copier d'un geste, MP4, vidéos déjà vues sur YouTube). Ce ticket reste "
            "à jour en secours.\n\n"
            "Légendes des dernières vidéos, à coller sur le brouillon TikTok (il arrive dans "
            "ta boîte) : 5 hashtags, la limite de TikTok. Mis à jour à chaque publication ; "
            "les plus récentes en haut. YouTube : le run y met en ligne le Short du calendrier "
            "(« mis en ligne par le run ») ; sinon, à la main : le lien ⬇️ MP4 de chaque vidéo "
            "s'enregistre sur le téléphone, la page 📺 donne titre, description et tous les "
            "hashtags à copier ; puis commente `/youtube <jour>/<créneau> <lien>` ici.")
    return "\n\n".join([head, *(v for _, v in entries[:keep])]) + "\n"


class Issues:
    """The few gh commands needed, on $GITHUB_REPOSITORY."""

    def __init__(self, repo: str, runner: Callable[..., str] | None = None):
        self.repo = repo
        self._run = runner or self._gh

    @staticmethod
    def _gh(*args: str, stdin: str | None = None) -> str:
        done = subprocess.run(["gh", *args], input=stdin, capture_output=True, text=True,
                              check=False)
        if done.returncode:
            raise RuntimeError(f"gh {args[0]} {args[1]}: {done.stderr.strip()[:300]}")
        return done.stdout

    def find(self, title: str) -> dict | None:
        out = self._run("issue", "list", "--repo", self.repo, "--state", "open", "--limit",
                        "100", "--json", "number,title,body")
        return next((i for i in json.loads(out or "[]") if i["title"] == title), None)

    def create(self, title: str, body: str, assignee: str | None = None) -> int:
        args = ["issue", "create", "--repo", self.repo, "--title", title, "--body-file", "-"]
        if assignee:
            args += ["--assignee", assignee]
        url = self._run(*args, stdin=body).strip()
        return int(url.rstrip("/").rsplit("/", 1)[-1])

    def comment(self, number: int, body: str) -> None:
        self._run("issue", "comment", str(number), "--repo", self.repo, "--body-file", "-",
                  stdin=body)

    def edit(self, number: int, body: str) -> None:
        self._run("issue", "edit", str(number), "--repo", self.repo, "--body-file", "-",
                  stdin=body)

    def close(self, number: int) -> None:
        self._run("issue", "close", str(number), "--repo", self.repo)

    def pin(self, number: int) -> None:
        try:
            self._run("issue", "pin", str(number), "--repo", self.repo)
        except RuntimeError:
            pass                    # pinning is a convenience


def run(report_path: Path, outcome: str, run_url: str, owner: str | None,
        issues: Issues | None = None, missed: list[str] | None = None,
        alert: str = "daily") -> int:
    issues = issues or Issues(os.environ["GITHUB_REPOSITORY"])
    report = json.loads(report_path.read_text(encoding="utf-8")) if report_path.is_file() else None
    dry_run = bool(report and report.get("dry_run"))

    if report and any(_has_caption(i) for i in report.get("items", [])):
        current = issues.find(CAPTIONS_TITLE)
        if current:
            issues.edit(current["number"], merge_captions(current.get("body") or "", report))
        else:
            issues.pin(issues.create(CAPTIONS_TITLE, merge_captions("", report)))
        print("captions issue updated")

    if dry_run:
        return 0                    # a test run never opens nor closes the failure issue
    title = ALERTS[alert]
    failure = issues.find(title)
    # What the owner has to know whatever this run did: a slot no run took, a token about to
    # expire (report `notes`). Told even when this run published, and its success does not
    # close the alert it has just opened.
    notes = ([missed_text(missed, run_url)] if missed else []) + list(
        (report or {}).get("notes") or [])
    if notes and outcome != "failure":
        text = "\n\n".join(notes)
        if failure:
            issues.comment(failure["number"], text)
        else:
            mention = f"@{owner} : " if owner else ""
            issues.create(title, mention + "à regarder.\n\n" + text, assignee=owner)
        print("failure issue updated (note for the owner)")
        return 0
    if outcome == "failure":
        text = "\n\n".join([*notes, failure_text(report, run_url)])
        if failure:
            issues.comment(failure["number"], "Encore en échec.\n\n" + text)
        else:
            mention = f"@{owner} : " if owner else ""
            issues.create(title, mention + "la publication quotidienne a échoué.\n\n"
                          + text, assignee=owner)
        print("failure issue updated")
    elif outcome == "success" and failure and report and report.get("items"):
        done = "\n".join(f"- {_when(i)} · {i['passage']} — {_results(i)}"
                         for i in report["items"])
        issues.comment(failure["number"], f"✅ Réglé par {run_url}\n\n{done}")
        issues.close(failure["number"])
        print("failure issue closed")
    return 0
