"""Recitations published only as one file per surah (archive.org), split into ayahs.

No ayah timing exists for these recordings, and pauses alone do not find the ayahs: Omar
Hisham joins some ayahs without a breath and repeats others (114: ayahs 2 and 3 in one
breath, ayah 6 twice). So the split is found by speech recognition (sources/recognition.py):

1. the words recognised in the file, with their times, are aligned with the ayahs' Uthmani
   text: where each ayah's first word starts (a repetition stays with its ayah);
2. each cut goes to the quietest moment near that time: a silence, or a dip of the loudness
   envelope (reverb keeps the gaps above any silence threshold); a cut whose start was not
   recognised is placed in proportion to the reference lengths (Alafasy);
3. every segment is recognised again and compared with its ayah: one that does not match
   stops everything. Wrong text on screen is worse than no video;
4. the basmala is also checked on the recording itself, without recognition (basmala_break):
   one utterance, ending at the reciter's stop. Recognition drops the first letters of the
   next ayah left at its end («Alif» of «الم», Tawfiq As-Sayegh 29, 2026-11-11) and lets an
   isti'adha before it pass (his 78). The render asks again before it cuts (CutError).

The verified split (times only) is in config/splits/<reciter>/SSS.json (committed) or on the
state branch (splits/, written each night by the prepare workflow for the coming week), so
the daily pipeline needs neither the model nor the check: `quran-reels split` makes it.
Same interface as EveryAyah (fetch, basmala, url, seconds…); segments are cut losslessly to
FLAC, which the renderer decodes like the MP3s.
"""

from __future__ import annotations

import re
import subprocess
import sys
from collections.abc import Callable
from dataclasses import dataclass
from itertools import pairwise
from pathlib import Path
from urllib.parse import urlparse

import numpy as np

from quran_reels.arabic import normalize
from quran_reels.models import AyahRef
from quran_reels.sources.http import Http, read_json, write_json

NOISE = "-35dB"          # silence threshold
MIN_PAUSE = 0.3          # shortest silence that counts (seconds)
FRAME = 0.02             # loudness envelope: 20 ms frames, smoothed over 100 ms
MIN_DIP = 2.0            # dips at least this many dB below the speech within 1 s
WINDOW = (1.2, 0.8)      # a cut is looked for this long before / after the ayah's first word
PAD = 0.25               # quiet kept before and after each ayah
MAX_PAUSE = 2.0          # weight of a pause: its length, or its depth / 10 dB, capped
MIN_MATCH = 0.75         # a segment's recognised text must match its ayah this well
                         # (no neighbour's word either: recognition.heard_matches)
PUBLISHED_WINDOW = (0.6, 0.4)   # around a published start: cut close to it
# …and when no quiet moment there passes, further: mp3quran's starts can drift late through a surah (Tawfiq
# As-Sayegh's 94:7 starts 0.85 s and 94:8 1.46 s before their published starts, his 92:5-6 too: no YouTube version of
# 94:1-8 on 2026-12-02); every cut is still checked on both sides (check_cut).
LATE_WINDOW = (1.6, 0.8)
TRIES = 5                # quiet moments tried for one cut before giving up
CUT_WINDOW = 3.0         # seconds on each side of a cut, recognised together (check_cut)
CUT_TOLERANCE = 0.2      # a word may start this much on the wrong side (timestamp precision)
CUT_CONTEXT = 4          # words of each ayah next to a cut
LONG_WORDS = 15          # ayahs at least this long keep their word times (several screens)
FINE = 0.08             # shortest piece of silence looked for before the pieces are joined
BLIP = 0.12             # a silence broken by a click or a breath this short is one silence
EDGE = 0.15             # recitation this long after a stop is recitation, not the stop's tail
STOP_DROP = 20.0        # dB under the recitation's own level: a stop, where the recording's
                        # pauses never reach silence
STOP_FRAME = 0.01       # loudness read every 10 ms for these stops
BASMALA_MATCH = 0.9     # the basmala: four known words, never recited twice, so heard as
                        # itself (1.00 in 110 splits of 115), not after an isti'adha (0.77 when
                        # a repetition was allowed) nor without its last word (0.81)
RATE = 16000
MP3QURAN = "https://www.mp3quran.net/api/v3"


class SplitError(RuntimeError):
    pass


class CutError(SystemExit):
    """A checked cut that the recording itself contradicts: nothing is rendered with it."""


@dataclass(frozen=True)
class Pause:
    start: float
    end: float
    depth: float | None = None      # dips: dB below the speech around

    @property
    def length(self) -> float:
        return self.end - self.start

    @property
    def middle(self) -> float:
        return (self.start + self.end) / 2

    @property
    def weight(self) -> float:
        return min(self.length if self.depth is None else self.depth / 10, MAX_PAUSE)


def cut(audio: Path, a: float, b: float, dest: Path) -> Path:
    """Seconds a to b of a recording, as a FLAC. The block size is fixed: input seeking can
    start on a frame of a few samples, and the FLAC encoder of ffmpeg 9 (the static build of
    the workflows) refuses a first block under 16 samples («invalid block size: 11», Omar
    Hisham 101:2, 2026-11-06)."""
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-ss", f"{a:.3f}", "-to",
                    f"{b:.3f}", "-i", str(audio), "-c:a", "flac", "-frame_size", "4096",
                    str(dest)], check=True)
    return dest


def duration(path: Path) -> float:
    """Length of an audio or video file in seconds, from ffmpeg's header read (no ffprobe:
    the workflows use the static ffmpeg of imageio-ffmpeg, which comes without it)."""
    out = subprocess.run(["ffmpeg", "-nostdin", "-i", str(path)], capture_output=True,
                         text=True, check=False).stderr      # no output file: exit code 1
    h, m, sec = re.search(r"Duration: (\d+):(\d+):([\d.]+)", out).groups()
    return int(h) * 3600 + int(m) * 60 + float(sec)


def decode(path: Path) -> np.ndarray:
    """Mono 16 kHz samples, as the recogniser wants them."""
    raw = subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-i", str(path), "-ac", "1",
                          "-ar", str(RATE), "-f", "f32le", "-"], capture_output=True,
                         check=True).stdout
    return np.frombuffer(raw, np.float32)


def envelope(samples: np.ndarray) -> np.ndarray:
    """Loudness in dB per FRAME, smoothed over 5 frames."""
    size = int(RATE * FRAME)
    n = len(samples) // size
    rms = np.sqrt((samples[:n * size].reshape(n, size).astype(np.float64) ** 2).mean(axis=1)
                  + 1e-10)
    return np.convolve(20 * np.log10(rms), np.ones(5) / 5, mode="same")


def dips(env: np.ndarray, min_depth: float, window: float = 0.4,
         context: float = 1.0) -> list[Pause]:
    """Local minima of the envelope at least min_depth dB below the loudest point within
    `context` seconds on both sides; each spans the frames within 3 dB of its minimum."""
    w, c, n = int(window / FRAME), int(context / FRAME), len(env)
    found: list[Pause] = []
    last = -1
    for i in range(c, n - c):
        if i <= last or env[i] > env[max(0, i - w):i + w + 1].min():
            continue
        depth = min(env[i - c:i + 1].max(), env[i:i + c + 1].max()) - env[i]
        if depth < min_depth:
            continue
        a, b = i, i
        while a > 0 and env[a - 1] <= env[i] + 3:
            a -= 1
        while b < n - 1 and env[b + 1] <= env[i] + 3:
            b += 1
        found.append(Pause(a * FRAME, (b + 1) * FRAME, depth=round(float(depth), 1)))
        last = b
    return found


def pauses(path: Path, noise: str = NOISE, min_pause: float = MIN_PAUSE,
           until: float | None = None) -> tuple[list[Pause], float]:
    """Silences of an audio file (of its first `until` seconds), and the length read."""
    head = ["-t", f"{until:.3f}"] if until else []
    out = subprocess.run(["ffmpeg", "-nostdin", "-v", "info", *head, "-i", str(path), "-af",
                          f"silencedetect=noise={noise}:d={min_pause}", "-f", "null", "-"],
                         capture_output=True, text=True, check=True).stderr
    starts = [float(x) for x in re.findall(r"silence_start: (-?[\d.]+)", out)]
    ends = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", out)]
    times = re.findall(r"time=(\d+):(\d+):([\d.]+)", out)
    h, m, s = times[-1]
    total = int(h) * 3600 + int(m) * 60 + float(s)
    if len(ends) < len(starts):              # silence until the end of the file
        ends.append(total)
    return [Pause(max(a, 0.0), b) for a, b in zip(starts, ends)], total


def quiet_runs(path: Path, until: float) -> list[Pause]:
    """The stretches of the first `until` seconds at least STOP_DROP dB under the recitation's
    own level (the 90th percentile of its loudness, read every STOP_FRAME): the stops of a
    recording whose pauses never reach silence. The 0.4 s between the isti'adha and the
    basmala of Tawfiq As-Sayegh's surahs 6 and 40 stays above -35 dB at its peaks."""
    raw = subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-t", f"{until:.3f}", "-i",
                          str(path), "-ac", "1", "-ar", str(RATE), "-f", "f32le", "-"],
                         capture_output=True, check=True).stdout
    samples = np.frombuffer(raw, np.float32)
    size = int(RATE * STOP_FRAME)
    n = len(samples) // size
    if not n:
        return []
    level = 20 * np.log10(np.sqrt((samples[:n * size].reshape(n, size).astype(np.float64) ** 2)
                                  .mean(axis=1)) + 1e-9)
    heard = level[level > -50]
    if not len(heard):
        return []
    quiet = level <= np.percentile(heard, 90) - STOP_DROP
    runs, start = [], None
    for i, q in enumerate([*quiet, False]):
        if q and start is None:
            start = i
        elif not q and start is not None:
            runs.append(Pause(round(start * STOP_FRAME, 3), round(i * STOP_FRAME, 3)))
            start = None
    return runs


def stops(path: Path, until: float) -> list[Pause]:
    """The reciter's real stops in the first `until` seconds of a recording: MIN_PAUSE or more
    of silence (silencedetect) or of quiet under his own level (quiet_runs), where a click or
    a breath shorter than BLIP does not end a stop. silencedetect alone wants MIN_PAUSE
    without a break: the 0.65 s after the basmala of Tawfiq As-Sayegh's surah 29 came out as
    0.15 + 0.17 + 0.23 s, none long enough, so the cut fell on the published start of 29:1,
    0.7 s into «الم», and the reel 29:60 said «Alif» after its basmala (2026-11-11)."""
    pieces, _ = pauses(path, min_pause=FINE, until=until)
    joined: list[Pause] = []
    for p in sorted([*pieces, *quiet_runs(path, until)], key=lambda p: p.start):
        if joined and p.start - joined[-1].end <= BLIP:
            joined[-1] = Pause(joined[-1].start, max(joined[-1].end, p.end))
        else:
            joined.append(p)
    return [p for p in joined if p.length >= MIN_PAUSE]


def enough(label: str, match: float) -> bool:
    """Is a segment recognised well enough to count as checked? MIN_MATCH for an ayah,
    BASMALA_MATCH for the basmala."""
    return match >= (BASMALA_MATCH if label == "basmala" else MIN_MATCH)


def estimates(starts: list[float | None], speech: tuple[float, float],
              expected: list[float]) -> list[float]:
    """Where each cut should be (before segments 1..n-1): the recognised start of the
    segment when plausible (increasing, inside the speech, not at its very start: a first word
    can swallow the basmala), otherwise in proportion to the reference lengths between the
    known cuts around it."""
    n = len(expected)
    known, last = {0: speech[0]}, speech[0]
    for k in range(1, n):
        t = starts[k]
        if t is not None and last + 0.5 < t < speech[1] - 0.5:
            known[k], last = t, t
    known[n] = speech[1]
    keys = sorted(known)
    est = dict(known)
    for a, b in pairwise(keys):
        t, total = known[a], sum(expected[a:b])
        for k in range(a + 1, b):
            t += (known[b] - known[a]) * expected[k - 1] / total
            est[k] = t
    return [est[k] for k in range(1, n)]


def ranked(e: float, candidates: list[Pause], after: float,
           window: tuple[float, float] = WINDOW, scale: float = 0.4) -> list[Pause]:
    """Quiet moments for a cut expected at e, best first (strong and close), then e itself."""
    near = [p for p in candidates if p.middle > after and e - window[0] <= p.middle <= e + window[1]]
    near.sort(key=lambda p: -(p.weight - abs(p.middle - e) / scale))
    e = max(e, after + 0.1)            # never before the previous cut
    return near + [Pause(e, e)]


def snap(cuts: list[float], candidates: list[Pause], speech: tuple[float, float]) -> list[Pause]:
    """The quiet moment chosen for each cut: the strongest pause near it, in order."""
    chosen, after = [], speech[0]
    for e in cuts:
        p = ranked(e, candidates, after)[0]
        chosen.append(p)
        after = p.middle
    return chosen


def bounds(chosen: list[Pause], speech: tuple[float, float], total: float
           ) -> list[tuple[float, float]]:
    start = max(speech[0] - PAD, 0.0)
    out = []
    for p in chosen:
        out.append((start, min(p.start + PAD, p.middle)))
        start = max(p.end - PAD, p.middle)
    out.append((start, min(speech[1] + PAD, total)))
    return [(round(a, 3), round(b, 3)) for a, b in out]


def speech_span(silences: list[Pause], total: float) -> tuple[float, float]:
    start = silences[0].end if silences and silences[0].start <= 0.05 else 0.0
    end = silences[-1].start if silences and silences[-1].end >= total - 0.05 else total
    return start, end


def _heard(recognizer, samples: np.ndarray, lo: float, hi: float) -> list:
    """Words recognised between lo and hi (seconds), with times in the recording."""
    from quran_reels.sources.recognition import Word

    return [Word(w.text, w.start + lo, w.end + lo)
            for w in recognizer.words(samples[int(lo * RATE):int(hi * RATE)])]


def check_cut(recognizer, samples: np.ndarray, end: float, start: float, left: str,
              right: str) -> str:
    """'' when a cut keeps each ayah's words on its side (the left segment ends at `end`, the
    right one starts at `start`), else what is wrong. The CUT_WINDOW seconds just before the
    cut and just after it are recognised apart, and their edge words compared with the ayahs':
    - the last word heard before the cut must not be one of the next ayah's first words
      («Alif» of 2:1 at the end of Budair's basmala, 2026-11-05);
    - the first word heard after it must be the next ayah's first word, not a later one (its
      first word left before the cut: «لا» of 2:256 at the end of his 2:255, heard as «ذكراه»
      after the cut) nor one of the previous ayah's last words.
    Word timestamps are not used: around a silence they were off by seconds."""
    from quran_reels.sources.recognition import similarity

    total = len(samples) / RATE
    before = recognizer.text(samples[int(max(0.0, end - CUT_WINDOW) * RATE):int(end * RATE)])
    after = recognizer.text(samples[int(start * RATE):int(min(total, start + CUT_WINDOW) * RATE)])
    lw = [w for w in left.split() if normalize(w)][-CUT_CONTEXT:]
    rw = [w for w in right.split() if normalize(w)][:CUT_CONTEXT]
    heard_before = [w for w in before.split() if normalize(w)]
    heard_after = [w for w in after.split() if normalize(w)]

    def best(word: str, among: list[str]) -> float:
        return max((similarity(word, w) for w in among), default=0.0)

    problems = []
    if heard_before and rw and lw:
        tail = heard_before[-1]
        if best(tail, rw) >= 0.6 and best(tail, rw) > best(tail, lw) + 0.1:
            problems.append(f"«{tail}» of the next ayah is before the cut")
    if heard_after and rw:
        head = heard_after[0]
        own, later, prev = similarity(head, rw[0]), best(head, rw[1:]), best(head, lw)
        if prev >= 0.6 and prev > own + 0.1:
            problems.append(f"«{head}» of the previous ayah is after the cut")
        elif later >= 0.6 and later > own + 0.1:
            problems.append(f"«{rw[0]}» is not after the cut (heard first: «{head}»)")
    return "; ".join(problems)


def word_times(recognizer, samples: np.ndarray, a: float, b: float, text: str
               ) -> list[float | None]:
    """When each word of the ayah starts in its segment (seconds from a), None if unheard."""
    from quran_reels.sources.recognition import align_words

    return [None if w is None else round(max(w.start - a, 0.0), 2)
            for w in align_words(text.split(), _heard(recognizer, samples, a, b))]


BASMALA_MIN = 1.5         # seconds: no basmala is shorter (Tawfiq As-Sayegh 2.0, Budair 3.7)


def basmala_stop(silences: list[Pause], speech_start: float, before: float) -> Pause | None:
    """The stop after the basmala: the last real stop (`stops`) before ayah 1's estimated
    start. Reciters always stop there, while the published start of ayah 1 can be late:
    Budair's 2:1 on mp3quran starts after «Alif», and the cut near it left «A» at the end of
    the basmala, heard before every passage of Al-Baqarah (2:255, 2026-11-05); Tawfiq
    As-Sayegh's 29:1 starts 0.7 s into «الم» (29:60, 2026-11-11)."""
    found = [p for p in silences
             if speech_start + BASMALA_MIN <= p.middle <= before and p.length >= MIN_PAUSE]
    return found[-1] if found else None


def basmala_lead(silences: list[Pause], speech_start: float, stop: Pause) -> Pause | None:
    """The stop before the basmala, when the recording says something else first: the
    isti'adha, which starts Tawfiq As-Sayegh's surah 78 (the first of its juz'): «أعوذ بالله
    من الشيطان الرجيم», 0.5 s, the basmala, and both were the basmala's segment (recognised
    0.77, 2026-11-11). The last real stop with at least BASMALA_MIN of recitation on each
    side, before `stop` (the basmala's own). None: the recording starts with the basmala."""
    leads = [p for p in silences if p.length >= MIN_PAUSE
             and speech_start + BASMALA_MIN <= p.start and p.end + BASMALA_MIN <= stop.start]
    return leads[-1] if leads else None


def basmala_break(silences: list[Pause], a: float, b: float) -> str:
    """'' when the basmala's segment (a, b) is one utterance; else what is wrong: a real stop
    (`stops`) inside it with recitation on both sides. A basmala is recited in one breath:
    what follows a stop is the start of ayah 1, and recognition does not hear it («Alif» and
    the start of «Lām» at the end of the basmala of 29 changed nothing to what it heard);
    what comes before one is not the basmala (the isti'adha). Read on the recording itself,
    so it needs no model: the split, its audit, the nightly run and the render all ask."""
    for p in silences:
        if p.length >= MIN_PAUSE and p.start - a >= 0.5 and b - p.end >= EDGE:
            return (f"{b - p.end:.2f} s recited after a stop of {p.length:.2f} s "
                    f"({p.start:.2f}-{p.end:.2f}) inside the basmala")
    return ""


def find_split(audio: Path, labels: list[str], texts: list[str], expected: list[float],
               recognizer, starts: list[float | None] | None = None,
               check: set[str] | None = None, end: float | None = None
               ) -> tuple[dict[str, tuple[float, float]], dict[str, float]]:
    """Segments {label: (start, end)} and how well each checked one's recognised text
    matches (check: these labels only, e.g. one passage of a long surah; None: all).
    starts: where each segment starts when published (mp3quran's timings), otherwise found
    from the recognised words. end: where the last ayah ends when published: the recording
    may go on with words that are not the surah («صدق الله العظيم»)."""
    from quran_reels.sources.recognition import ayah_starts, heard_matches

    samples = decode(audio)
    total = len(samples) / RATE
    silences, _ = pauses(audio)
    speech = speech_span(silences, total)
    published = starts is not None
    if starts is None:
        starts = ayah_starts([t.split() for t in texts], recognizer.words(samples))
    candidates = sorted([p for p in silences if speech[0] < p.middle < speech[1]]
                        + dips(envelope(samples), MIN_DIP), key=lambda p: p.start)
    recited = speech[1]                    # where the voice stops, whatever the published end says
    if end is not None and end < speech[1] - 0.5:
        near = [p for p in candidates if end - WINDOW[1] <= p.middle <= end + WINDOW[0]]
        stop = max(near, key=lambda p: p.weight - abs(p.middle - end) / 0.4) if near else None
        speech = (speech[0], stop.start + min(PAD, stop.length / 2) - PAD if stop else end)
    window, scale = (PUBLISHED_WINDOW, 0.25) if published else (WINDOW, 0.4)
    heard: dict[tuple[str, float, float], float] = {}

    def score(i: int, a: float, b: float) -> float:
        key = (labels[i], round(a, 3), round(b, 3))
        if key not in heard:
            text = recognizer.text(samples[int(a * RATE):int(b * RATE)])
            heard[key] = round(heard_matches(text, texts[i], texts[i - 1] if i else "",
                                             texts[i + 1] if i + 1 < len(texts) else "",
                                             repeat=labels[i] != "basmala"), 2)
        return heard[key]

    def wanted(i: int) -> bool:
        return check is None or labels[i] in check

    expected_cuts = estimates(starts, speech, expected)
    basmala = labels[0] == "basmala" and bool(expected_cuts)
    # The reciter's real stops around the basmala (`stops`), for where it ends and starts.
    head = stops(audio, expected_cuts[0] + window[1] + 2.0) if basmala else []

    def begins(k: int, p: Pause, default: float) -> float:
        """Where segment k starts when its cut is p: the basmala after what the recording
        says before it (basmala_lead), any other where the cut before it left off."""
        if k == 0 and basmala:
            lead = basmala_lead(head, speech[0], p)
            if lead is not None:
                return max(lead.end - PAD, lead.middle)
        return default

    cuts: dict[tuple[int, float, float], str] = {}

    def cut_problem(k: int, p: Pause, begin: float) -> str:
        """For the quiet moment p between labels k and k+1: the basmala in one utterance
        (basmala_break, on the recording), then check_cut (what is heard on each side)."""
        end, start = min(p.start + PAD, p.middle), max(p.end - PAD, p.middle)
        key = (k, round(end, 3), round(start, 3))
        if key not in cuts:
            broken = basmala_break(head, begin, end) if k == 0 and basmala else ""
            cuts[key] = broken or check_cut(recognizer, samples, end, start, texts[k],
                                            texts[k + 1])
        return cuts[key]

    # Left to right: each cut at the best quiet moment near its estimate whose segment before
    # it is recognised as its ayah (no word of the next one, none of its own missing).
    chosen, after = [], speech[0]
    seg_start = first = max(speech[0] - PAD, 0.0)
    for k, e in enumerate(expected_cuts):
        options = ranked(e, candidates, after, window, scale)
        if k == 0 and basmala:
            stop = basmala_stop(head, speech[0], e + window[1])
            if stop is not None:
                options = [stop, *[o for o in options if o is not stop]]
        p = options[0]
        if wanted(k) or wanted(k + 1):
            tries = options[:TRIES]
            if published:                       # further when none near the published start passes
                tried = {round(o.middle, 3) for o in tries}
                tries += [o for o in ranked(e, candidates, after, LATE_WINDOW, 0.4)
                          if round(o.middle, 3) not in tried][:TRIES]
            for option in tries:
                begin = begins(k, option, seg_start)
                if enough(labels[k], score(k, begin, min(option.start + PAD, option.middle))) \
                        and not cut_problem(k, option, begin):
                    p = option
                    break
        if k == 0:
            first = begins(0, p, seg_start)
        chosen.append(p)
        after = p.middle
        seg_start = max(p.end - PAD, p.middle)
    cut = bounds(chosen, speech, total)
    cut[0] = (round(first, 3), cut[0][1])
    # The published end may cut the last ayah short (mp3quran ends Tawfiq As-Sayegh's 97:5 at 34.32 s, his voice goes on
    # to 35.2 s: the cut fell in a breath of « الفجر » and the ayah was heard at 0.62, 2026-11-21). The end of the
    # recitation is tried too, and kept only when the last segment is heard as its ayah better than the trimmed one: words
    # that are not the surah after it (« صدق الله العظيم ») make it heard worse, so they stay out.
    last = len(cut) - 1
    whole = round(min(recited + PAD, total), 3)
    if wanted(last) and whole - cut[last][1] > 0.3 and score(last, cut[last][0], whole) > score(last, *cut[last]):
        cut[last] = (cut[last][0], whole)
    edges: dict[int, str] = {}           # a cut that moves words of one ayah to the other
    for k, p in enumerate(chosen):
        if wanted(k) or wanted(k + 1):
            problem = cut_problem(k, p, cut[k][0])
            if problem:
                edges[k] = edges[k + 1] = f"cut {labels[k]}|{labels[k + 1]}: {problem}"
    scores, wrong = {}, []
    for i, (a, b) in enumerate(cut):
        if not wanted(i):
            continue
        scores[labels[i]] = 0.0 if i in edges else score(i, a, b)
        if not enough(labels[i], scores[labels[i]]):
            wrong.append(f"{labels[i]} ({edges.get(i) or f'{scores[labels[i]]:.2f}'})")
    if wrong and len(wrong) == len(scores):
        raise SplitError(f"segments not recognised as their ayah: {', '.join(wrong)}")
    if wrong:       # the others stay usable: a passage needs all of its own ayahs checked
        print(f"not recognised as their ayah: {', '.join(wrong)} (left unchecked)",
              file=sys.stderr)
    return dict(zip(labels, cut)), {k: v for k, v in scores.items() if enough(k, v)}


def kept_scores(before: dict, segments: dict, scores: dict[str, float],
                check: set[str] | None, labels: list[str]) -> dict[str, float]:
    """The new split's checked segments: those just recognised (`scores`), and those of the
    previous split left out of `check` whose cuts did not move. A segment checked again and
    refused stays refused, even with the same cuts (an audit that finds no better cut)."""
    old_segments = {k: tuple(v) for k, v in before.get("segments", {}).items()}
    out = dict(scores)
    for k, score in before.get("match", {}).items():
        if (k not in out and check is not None and k not in check
                and k in segments and old_segments.get(k) == tuple(segments[k])):
            out[k] = score
    return {k: out[k] for k in labels if k in out}


def kept_cuts(before: dict, segments: dict, scores: dict[str, float],
              check: set[str] | None, labels: list[str]
              ) -> tuple[dict[str, tuple[float, float]], dict[str, float]]:
    """The new split with the previous split's checked segments put back where their cuts moved
    without being checked again: checking one passage of a surah must not lose another one's
    checks. Not where such a segment would overlap its neighbour of the new split.
    (Tawfiq As-Sayegh's 87, 2026-12-30: each night 87:19 was checked at last, but the cuts of
    87:1, 10 and 11 moved; with 17 checked ayahs against the committed split's 19, the new split
    was never read (split_path), 87:19 stayed « not checked » and YouTube had nothing.)"""
    segments = {k: tuple(v) for k, v in segments.items()}
    if check is None:
        return segments, scores
    old = {k: tuple(v) for k, v in before.get("segments", {}).items()}
    back = {k for k, score in before.get("match", {}).items()
            if k not in scores and k not in check and k in segments and k in old
            and enough(k, score)}
    order = [k for k in labels if k in segments]
    while True:
        out = {k: old[k] if k in back else segments[k] for k in segments}
        clash = {k for left, right in pairwise(order) if out[left][1] > out[right][0] + 1e-6
                 for k in (left, right) if k in back}
        if not clash:
            break
        back -= clash
    kept = {**scores, **{k: before["match"][k] for k in back}}
    return out, {k: kept[k] for k in labels if k in kept}


class SurahFiles:
    """One file per surah ({surah:03d} in `url`), split into the basmala and the ayahs.

    The file of every surah but 1 and 9 starts with the basmala; Al-Fatiha's is its first
    ayah. reference(surah) gives Alafasy's ayah lengths (reference(1)[1] the basmala's), and
    texts(surah) the Uthmani text of {"basmala" | "<ayah>"}. Splits are read from the
    folders `splits` (the one with the most checked ayahs wins) and written to the last one.
    """

    def __init__(self, cache: Path, http: Http, reciter: str, url: str, splits: list[Path],
                 reference: Callable[[int], dict[int, float]],
                 texts: Callable[[int], dict[str, str]], mp3quran: int | None = None,
                 max_minutes: float | None = None):
        self.dir = cache / "surah-audio" / reciter
        self.splits = splits
        self.http = http
        self.reciter = reciter
        self.template = url
        self.reference = reference
        self.texts = texts
        self.mp3quran = mp3quran      # read id of mp3quran.net's ayah timings, if published
        self.max_minutes = max_minutes  # longer surah files are not split (word pass too long)
        self._recognizer = None

    def published_timing(self, surah: int) -> dict[int, tuple[float, float]]:
        """mp3quran.net's (start, end) of each ayah, in seconds (cached): volunteers' marks,
        a good first estimate that the split still snaps and checks."""
        path = self.dir / f"timing-{surah:03d}.json"
        if not path.is_file():
            url = f"{MP3QURAN}/ayat_timing"
            rows = self.http.json(url, surah=surah, read=self.mp3quran)
            write_json(path, {"source": f"{url}?surah={surah}&read={self.mp3quran}",
                              "ayahs": {str(r["ayah"]): [r["start_time"] / 1000, r["end_time"] / 1000]
                                        for r in rows if int(r["ayah"]) > 0}})
        return {int(a): tuple(t) for a, t in read_json(path)["ayahs"].items()}

    def planned_seconds(self, surah: int) -> dict[str, float]:
        """Length of the basmala and of each ayah, for choosing a reciter: the committed
        split, or else mp3quran's timings (no download)."""
        if self.split_path(surah).is_file():
            return {k: b - a for k, (a, b) in self.segments(surah).items()}
        if self.mp3quran is None:
            raise SystemExit(f"{self.reciter}: surah {surah} not split yet (quran-reels split)")
        timing = self.published_timing(surah)
        out = {str(a): t[1] - t[0] for a, t in timing.items()}
        if surah not in (1, 9):
            out = {"basmala": max(timing[1][0] - 0.3, 0.0), **out}
        return out

    @property
    def base_url(self) -> str:
        return self.template.rsplit("/", 1)[0] + "/"

    def surah_url(self, surah: int) -> str:
        return self.template.format(surah=surah)

    def url(self, ref: AyahRef) -> str:
        return self.surah_url(ref.surah)

    def file_url(self, stem: str) -> str:
        return self.url(self._ref(stem))

    @staticmethod
    def _ref(stem: str) -> AyahRef:
        if not re.fullmatch(r"\d{6}", stem):
            raise SystemExit(f"reciter with one file per surah: basmala must be an ayah like "
                             f"'001001', not {stem!r}")
        return AyahRef(int(stem[:3]), int(stem[3:]))

    def audio(self, surah: int) -> Path:
        path = self.dir / f"{surah:03d}.mp3"
        if not path.is_file():
            self.http.download(self.surah_url(surah), path, min_bytes=20_000)
        return path

    def recording(self, surah: int) -> Path:
        """`audio`, a recording that cannot be had being a passage not ready (SystemExit with
        one line: the reciter, the surah, the host, the HTTP status), not a crash that stops
        every later passage of the reciter (Omar Hisham has no surah 35, 2026-11-21)."""
        import requests

        try:
            return self.audio(surah)
        except requests.RequestException as e:
            status = getattr(getattr(e, "response", None), "status_code", None)
            host = urlparse(self.surah_url(surah)).netloc
            raise SystemExit(f"{self.reciter}, surah {surah}: no recording of surah {surah} at "
                             f"{host} ({status if status else type(e).__name__}); "
                             f"nothing rendered") from e
        except RuntimeError as e:           # too short a file (http.download)
            raise SystemExit(f"{self.reciter}, surah {surah}: no usable recording: {e}; "
                             f"nothing rendered") from e

    def split_path(self, surah: int) -> Path:
        """The split file to read: one whose basmala counts as checked (`enough`) before one
        where it does not, then the one with the most checked ayahs (the first folder when
        they are as many); or where to write."""
        found = [d / f"{surah:03d}.json" for d in self.splits if (d / f"{surah:03d}.json").is_file()]
        if not found:
            return self.splits[-1] / f"{surah:03d}.json"

        def rank(f: Path) -> tuple[bool, int]:
            match = read_json(f).get("match", {})
            return "basmala" not in match or enough("basmala", match["basmala"]), len(match)
        return max(found, key=rank)

    def segments(self, surah: int) -> dict[str, tuple[float, float]]:
        """{"basmala" | "<ayah>": (start, end)} for a surah, from its committed split."""
        path = self.split_path(surah)
        if not path.is_file():
            self.make_split(surah)
        return {k: tuple(v) for k, v in read_json(path)["segments"].items()}

    def matches(self, surah: int) -> dict[str, float]:
        """How well each checked segment was recognised as its ayah (unchecked: absent). A
        basmala recognised under BASMALA_MATCH is not checked, whatever the split says: the
        splits made before 2026-11-11 passed it at MIN_MATCH with a repetition allowed, and
        an isti'adha before it was 0.77 (Tawfiq As-Sayegh 6, 40, 78)."""
        path = self.split_path(surah)
        found = read_json(path).get("match", {}) if path.is_file() else {}
        return {k: v for k, v in found.items() if k != "basmala" or enough(k, v)}

    def word_starts(self, surah: int, ayah: int) -> list[float | None] | None:
        """When each word (arabic.words) of a long ayah starts in its segment, if known."""
        path = self.split_path(surah)
        return read_json(path).get("words", {}).get(str(ayah)) if path.is_file() else None

    def checked(self, surah: int, label: str) -> None:
        if self.matches(surah).get(label, 0.0) < MIN_MATCH:
            what = "the basmala" if label == "basmala" else f"{surah}:{label}"
            raise SystemExit(f"{self.reciter}: {what} is not checked; nothing rendered "
                             f"(quran-reels split {surah}" + ("" if label == "basmala" else
                                                              f":{label}") + ")")

    def make_split(self, surah: int, check: set[str] | None = None) -> dict:
        """Find the split, check its segments by speech recognition (`check`: these only;
        those already checked with the same cuts are kept), write it to `splits`."""
        recording = self.recording(surah)       # before the model: no recording, nothing to load
        if self.max_minutes and duration(recording) > self.max_minutes * 60:
            raise SystemExit(f"{self.reciter}, surah {surah}: recording longer than "
                             f"{self.max_minutes:g} min, not split")
        from quran_reels.sources.recognition import MODEL, Recognizer

        texts = self.texts(surah)
        labels = list(texts)
        ref = self.reference(surah)
        expected = [self.reference(1)[1] if k == "basmala" else ref[int(k)] for k in labels]
        starts, timing = None, {}
        if self.mp3quran is not None:
            # An ayah missing from the published timing (Al-Minshawi's 9:129) is placed like
            # an unrecognised one: in proportion, its length from the reference at this pace.
            timing = self.published_timing(surah)
            timed = [a for a in map(int, (k for k in labels if k != "basmala")) if a in timing]
            pace = (sum(timing[a][1] - timing[a][0] for a in timed)
                    / max(sum(ref[a] for a in timed), 1e-6)) if timed else 1.0
            starts = [timing[int(k)][0] if k != "basmala" and int(k) in timing else None
                      for k in labels]
            expected = [(timing[1][0] if 1 in timing else expected[i]) if k == "basmala"
                        else timing[int(k)][1] - timing[int(k)][0] if int(k) in timing
                        else ref[int(k)] * pace
                        for i, k in enumerate(labels)]
        if self._recognizer is None:
            self._recognizer = Recognizer()
        before = read_json(self.split_path(surah)) if self.split_path(surah).is_file() else {}
        try:
            segments, scores = find_split(recording, labels, list(texts.values()),
                                          expected, self._recognizer, starts, check,
                                          end=timing[int(labels[-1])][1]
                                          if starts and int(labels[-1]) in timing else None)
        except SplitError as e:
            raise SystemExit(f"{self.reciter}, surah {surah}: {e}; nothing rendered") from e
        scores = kept_scores(before, segments, scores, check, labels)
        segments, scores = kept_cuts(before, segments, scores, check, labels)
        print(f"{self.reciter} {surah}: " + ", ".join(
            f"{k} {b - a:.1f} s ({scores[k]:.2f})" for k, (a, b) in segments.items()
            if k in scores), file=sys.stderr)
        data = {"source": self.surah_url(surah),
                "method": (f"ayah starts from mp3quran.net (read {self.mp3quran})"
                           if self.mp3quran is not None else
                           f"word times recognised by {MODEL}, aligned on the Uthmani text")
                + f", cut at the quietest moment nearby; each segment recognised by {MODEL}",
                "segments": segments, "match": scores}
        words = self._long_words(surah, texts, segments, scores, before)
        if words:
            data["words"] = words
        write_json(self.splits[-1] / f"{surah:03d}.json", data)
        return data

    def _long_words(self, surah: int, texts: dict[str, str], segments: dict, scores: dict,
                    before: dict) -> dict[str, list[float | None]]:
        """Word times of the checked ayahs of LONG_WORDS words or more (shown on several
        screens, render/): kept from `before` when the segment did not move."""
        old_words = before.get("words", {})
        old_segments = {k: tuple(v) for k, v in before.get("segments", {}).items()}
        samples, out = None, {}
        for k in scores:
            if k == "basmala" or len(texts[k].split()) < LONG_WORDS:
                continue
            if k in old_words and old_segments.get(k) == tuple(segments[k]):
                out[k] = old_words[k]
                continue
            samples = decode(self.audio(surah)) if samples is None else samples
            a, b = segments[k]
            out[k] = word_times(self._recognizer, samples, a, b, texts[k])
        return out

    def basmala_problem(self, surah: int) -> str:
        """'' when the split's basmala is one utterance (basmala_break, read on the recording:
        no model needed), else what is wrong with it. '' too when the surah has none (1, 9)
        or is not split."""
        path = self.split_path(surah)
        if surah in (1, 9) or not path.is_file():
            return ""
        segment = read_json(path)["segments"].get("basmala")
        if not segment:
            return ""
        a, b = segment
        return basmala_break(stops(self.audio(surah), b + 1.0), a, b)

    def audit(self, surah: int) -> dict[str, str]:
        """Check the cuts of the committed split next to a checked segment (check_cut), its
        basmala on the recording (basmala_problem), and add the word times of its long ayahs.
        {label: problem} for the segments to split again (quran-reels split --audit --fix)."""
        from quran_reels.sources.recognition import Recognizer

        path = self.split_path(surah)
        data = read_json(path)
        seg, match = data["segments"], data.get("match", {})
        texts = self.texts(surah)
        labels = [k for k in texts if k in seg]
        if self._recognizer is None:
            self._recognizer = Recognizer()
        samples = decode(self.audio(surah))
        problems: dict[str, str] = {}
        if "basmala" in match and "basmala" in seg:
            broken = self.basmala_problem(surah) or (
                "" if enough("basmala", match["basmala"]) else
                f"recognised {match['basmala']:.2f}, under {BASMALA_MATCH} (an isti'adha "
                f"before it, or a word missing)")
            if broken:
                problems["basmala"] = f"basmala: {broken}"
        for left, right in pairwise(labels):
            if match.get(left, 0) < MIN_MATCH and match.get(right, 0) < MIN_MATCH:
                continue
            problem = check_cut(self._recognizer, samples, seg[left][1], seg[right][0],
                                texts[left], texts[right])
            if problem:
                problems.setdefault(left, f"cut {left}|{right}: {problem}")
                problems[right] = f"cut {left}|{right}: {problem}"
        words = self._long_words(surah, texts, seg, {k: v for k, v in match.items()
                                                     if k not in problems}, data)
        if words != data.get("words", {}):
            data["words"] = words
            write_json(path, data)
        return problems

    def _cut(self, surah: int, label: str) -> Path:
        """The segment as a FLAC, named after its cut times: a split made again (the basmala
        of Budair's surah 2, 2026-11-05) never reuses an old cut from the Actions cache.
        CutError for a basmala that the recording contradicts (basmala_problem): a split
        checked before that rule existed, or one whose recording changed."""
        self.checked(surah, label)
        if label == "basmala":      # the last look before a render: the recording itself
            problem = self.basmala_problem(surah)
            if problem:
                raise CutError(f"{self.reciter}: the basmala of surah {surah} is cut wrong "
                               f"({problem}); nothing rendered with it (quran-reels split "
                               f"--audit --fix {surah})")
        a, b = self.segments(surah)[label]
        name = label.zfill(3) if label != "basmala" else "bsm"
        dest = self.dir / f"{surah:03d}{name}-{round(a * 1000)}-{round(b * 1000)}.flac"
        if not dest.is_file():
            cut(self.audio(surah), a, b, dest)
        return dest

    def fetch(self, ref: AyahRef) -> Path:
        return self._cut(ref.surah, str(ref.ayah))

    def fetch_file(self, stem: str) -> Path:
        return self.fetch(self._ref(stem))

    def basmala(self, surah: int, stem: str) -> Path:
        """The basmala at the start of the surah's own file (same recording, and no
        isti'adha, which Al-Fatiha's file may start with); `stem` for surahs 1 and 9."""
        if surah in (1, 9):
            return self.fetch_file(stem)
        return self._cut(surah, "basmala")

    def basmala_url(self, surah: int, stem: str) -> str:
        return self.file_url(stem) if surah in (1, 9) else self.surah_url(surah)

    def seconds(self, surah: int, ayahs: int, kbps: float = 0) -> dict[int, float]:
        segs = self.segments(surah)
        return {a: segs[str(a)][1] - segs[str(a)][0] for a in range(1, ayahs + 1)}

    def file_seconds(self, stem: str, kbps: float = 0) -> float:
        ref = self._ref(stem)
        return self.seconds(ref.surah, ref.ayah)[ref.ayah]
