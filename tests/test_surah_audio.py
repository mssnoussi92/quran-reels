"""Recitations published one file per surah: where each ayah starts, and where to cut."""

import shutil
import subprocess
from pathlib import Path

import numpy as np
import pytest

from quran_reels.sources.recognition import Word, ayah_starts, heard_matches
from quran_reels.sources.surah_audio import FRAME, PAD, Pause, bounds, dips, estimates, pauses, snap

AN_NAS = ["بِسْمِ ٱللَّهِ ٱلرَّحْمَـٰنِ ٱلرَّحِيمِ", "قُلْ أَعُوذُ بِرَبِّ ٱلنَّاسِ", "مَلِكِ ٱلنَّاسِ",
          "إِلَـٰهِ ٱلنَّاسِ"]


def heard(*pairs):
    return [Word(w, t, t + 0.5) for w, t in pairs]


def test_each_ayah_starts_at_its_first_recognised_word():
    # Omar Hisham's 114: the first word swallows the basmala, ayahs 2 and 3 in one breath.
    words = heard(("قل", 0.0), ("اعوذ", 5.3), ("برب", 6.0), ("الناس", 6.6), ("ملك", 8.6),
                  ("الناس", 9.7), ("اله", 12.7), ("الناس", 13.4))
    assert ayah_starts([t.split() for t in AN_NAS], words) == [None, 0.0, 8.6, 12.7]


def test_a_repeated_ayah_starts_at_its_first_recitation():
    words = heard(("ملك", 1.0), ("الناس", 1.5), ("ملك", 3.0), ("الناس", 3.5), ("اله", 5.0),
                  ("الناس", 5.5), ("اله", 7.0), ("الناس", 7.5))
    assert ayah_starts([t.split() for t in AN_NAS[2:]], words) == [1.0, 5.0]


def test_unknown_or_implausible_starts_are_placed_in_proportion():
    # cut 1 recognised at the very start of the speech (swallowed basmala): proportional
    est = estimates([None, 0.1, 8.6, 12.7], (0.2, 16.0), [6.1, 6.1, 5.3, 5.4])
    assert est[0] == pytest.approx(0.2 + 8.4 * 0.5) and est[1:] == [8.6, 12.7]


def test_cuts_snap_to_the_strongest_quiet_moment_nearby():
    candidates = [Pause(4.0, 4.2, depth=4), Pause(4.8, 5.1, depth=12), Pause(12.5, 12.6, depth=3)]
    chosen = snap([4.4, 12.7, 14.0], candidates, (0.2, 16.0))
    assert chosen[:2] == [candidates[1], candidates[2]]
    assert chosen[2] == Pause(14.0, 14.0)            # nothing near: the estimate itself
    segs = bounds(chosen, (0.2, 16.0), 16.5)
    assert segs[0] == (0.0, round(5.1 - 0.15, 3)) and segs[1][0] == round(4.8 + 0.15, 3)
    assert segs[-1] == (14.0, 16.0 + PAD)


def test_a_segment_must_be_heard_as_its_ayah_a_repetition_allowed():
    assert heard_matches("مَلِكِ ٱلنَّاسِ", AN_NAS[2]) == 1.0
    assert heard_matches("ملك الناس ملك الناس", AN_NAS[2]) == 1.0
    assert heard_matches("ملك الناس اله الناس", AN_NAS[2], AN_NAS[1], AN_NAS[3]) == 0
    assert heard_matches("قل اعوذ برب الناس ملك الناس", AN_NAS[2], AN_NAS[1], AN_NAS[3]) == 0
    # one word of the next ayah is enough to refuse the cut (Al-Ghamdi's 112, «ولم»)
    assert heard_matches("بسم الله الرحمن الرحيم قل هو", AN_NAS[0], "", "قُلْ هُوَ ٱللَّهُ أَحَدٌ") == 0
    assert heard_matches("لم يلد ولم يولد ولم", "لَمْ يَلِدْ وَلَمْ يُولَدْ",
                         "", "وَلَمْ يَكُن لَّهُۥ كُفُوًا أَحَدٌۢ") == 0


def test_dips_find_the_quiet_moments_that_reverb_keeps_above_silence():
    env = np.full(int(6 / FRAME), -20.0)            # 6 s of speech at -20 dB
    env[int(2 / FRAME):int(2.3 / FRAME)] = -34      # a 14 dB dip at 2 s (reverb, not silence)
    env[int(4 / FRAME):int(4.1 / FRAME)] = -24      # a shallow one at 4 s
    [d] = dips(env, 8.0)
    assert d.start == pytest.approx(2, abs=FRAME) and d.end == pytest.approx(2.3, abs=FRAME)
    assert d.depth == 14 and d.weight == pytest.approx(1.4)
    assert len(dips(env, 3.0)) == 2


def test_pauses_read_from_ffmpeg(tmp_path: Path):
    wav = tmp_path / "a.wav"
    tone = "sine=f=440:d=2"
    subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", tone, "-f", "lavfi", "-i",
                    "anullsrc=r=44100:cl=mono:d=1", "-f", "lavfi", "-i", tone, "-filter_complex",
                    "[0][1][2]concat=n=3:v=0:a=1", "-ar", "44100", "-ac", "1", str(wav)],
                   check=True)
    found, total = pauses(wav)
    assert total == pytest.approx(5, abs=0.05)
    assert len(found) == 1 and found[0].start == pytest.approx(2, abs=0.05)
    assert found[0].length == pytest.approx(1, abs=0.05)


def test_the_committed_splits_are_complete():
    from quran_reels.sources.http import read_json

    root = Path(__file__).resolve().parents[1] / "config" / "splits"
    for path in root.glob("*/*.json"):
        data = read_json(path)      # what rendering uses: the checked segments, in order
        times = [t for k, seg in data["segments"].items() if k in data["match"] for t in seg]
        assert times == sorted(times), path
        from quran_reels.sources.surah_audio import BASMALA_MATCH, MIN_MATCH
        assert min(data["match"].values()) >= MIN_MATCH, path
        # heard as itself: 0.77 was an isti'adha before it (Tawfiq As-Sayegh 78, 2026-11-11)
        assert data["match"].get("basmala", 1.0) >= BASMALA_MATCH, path


def test_the_basmala_ends_at_the_reciters_stop_not_at_a_late_published_start():
    from quran_reels.sources.surah_audio import Pause, basmala_stop
    # Budair, surah 2: basmala, silence 3.9-4.64, «Alif» 4.68-5.12, mp3quran's 2:1 at 5.2
    silences = [Pause(0.0, 0.19), Pause(1.6, 1.62), Pause(3.9, 4.64)]
    assert basmala_stop(silences, 0.19, 5.2 + 0.4) == Pause(3.9, 4.64)
    assert basmala_stop([Pause(0.0, 0.19)], 0.19, 5.6) is None      # no stop heard: as before


class HeardAround:
    """A recogniser for check_cut: each sample holds its own time, so a clip says where it is;
    it answers what a reciter says just before or just after the cut."""

    def __init__(self, cut, before, after):
        self.cut, self.before, self.after = cut, before, after

    def text(self, samples):
        return self.after if samples[0] >= self.cut - 0.01 else self.before


def timed(seconds):
    import numpy as np
    return (np.arange(int(seconds * 16000), dtype=np.float64) / 16000).astype(np.float32)


LEFT = "وَلَا يَـُٔودُهُۥ حِفْظُهُمَا ۚ وَهُوَ ٱلْعَلِىُّ ٱلْعَظِيمُ"
RIGHT = "لَآ إِكْرَاهَ فِى ٱلدِّينِ ۖ قَد تَّبَيَّنَ"


def test_a_cut_that_leaves_the_next_ayahs_first_word_before_it_is_refused():
    from quran_reels.sources.surah_audio import check_cut
    # Budair's old 2:255|2:256 cut, as recognised: «لا» lost before, «ذكراه» first after
    rec = HeardAround(10.0, "وَهُوَ الْعَلِيُّ الْعَظِيمُ", "ذَكْرَاهَ فِي الدِّينِ")
    assert "is not after the cut" in check_cut(rec, timed(20), 10.0, 10.0, LEFT, RIGHT)
    rec = HeardAround(10.0, "وَهُوَ الْعَلِيُّ الْعَظِيمُ", "لَا إِكْرَاهَ فِي الدِّينِ")
    assert check_cut(rec, timed(20), 10.0, 10.0, LEFT, RIGHT) == ""


def test_a_basmala_that_ends_with_the_first_ayahs_word_is_refused():
    from quran_reels.sources.surah_audio import check_cut
    basmala = "بِسْمِ ٱللَّهِ ٱلرَّحْمَـٰنِ ٱلرَّحِيمِ"
    rec = HeardAround(5.0, "الرَّحِيمِ الم", "الم ذَلِكَ")           # «Alif» kept before the cut
    assert "of the next ayah is before the cut" in check_cut(rec, timed(12), 5.0, 5.0, basmala,
                                                             "الٓمٓ")


def test_a_segment_refused_again_with_the_same_cuts_is_not_kept_as_checked():
    from quran_reels.sources.surah_audio import kept_scores
    before = {"segments": {"2": [1.0, 4.0], "3": [4.0, 9.0], "4": [9.0, 15.0]},
              "match": {"2": 0.96, "3": 1.0, "4": 1.0}}
    segments = {"2": [1.0, 4.0], "3": [4.0, 9.0], "4": [9.0, 15.0]}
    labels = ["2", "3", "4"]
    # the audit re-checks 2-4: 3 and 4 refused (bad cut 3|4), the same cuts found again
    assert kept_scores(before, segments, {"2": 0.96}, {"2", "3", "4"}, labels) == {"2": 0.96}
    # one passage re-checked (2): 3 and 4, left out and not moved, stay checked
    assert kept_scores(before, segments, {"2": 0.9}, {"2"}, labels) == {
        "2": 0.9, "3": 1.0, "4": 1.0}
    # a cut that moved is not kept; everything re-checked (None) keeps nothing old
    moved = {**segments, "4": [9.5, 15.0]}
    assert kept_scores(before, moved, {"2": 0.9}, {"2"}, labels) == {"2": 0.9, "3": 1.0}
    assert kept_scores(before, segments, {"2": 0.9}, None, labels) == {"2": 0.9}


def test_checking_one_passage_never_loses_the_checks_of_another(tmp_path, monkeypatch):
    """Tawfiq As-Sayegh's 87 (2026-12-30): 87:19 checked every night in a split that had lost 87:1, 10 and 11, their cuts
    having moved a little; the committed split, with more ayahs checked, was read instead, and YouTube had no 87:14-19."""
    from quran_reels.sources import recognition, surah_audio
    from quran_reels.sources.http import write_json

    committed = {"segments": {"basmala": [0.31, 3.036], "1": [4.197, 7.6], "2": [7.6, 41.53], "10": [41.53, 44.12],
                              "11": [44.12, 46.51], "18": [46.51, 76.86], "19": [76.86, 79.87]},
                 "match": {"basmala": 1.0, "1": 1.0, "2": 1.0, "10": 1.0, "11": 0.76, "18": 1.0}}
    night = {"basmala": (0.31, 2.94), "1": (4.2, 7.6), "2": (7.6, 41.53), "10": (41.53, 43.76), "11": (43.76, 46.51),
             "18": (46.51, 76.86), "19": (76.86, 82.073)}
    repo, state = tmp_path / "repo", tmp_path / "state"
    write_json(repo / "087.json", committed)
    labels = list(night)
    files = surah_audio.SurahFiles(tmp_path / "cache", None, "tawfeeq-sayegh", "https://x/{surah:03d}.mp3", [repo, state],
                                   lambda s: {1: 3.0, **{int(k): 3.0 for k in labels[1:]}},
                                   lambda s: dict.fromkeys(labels, "x"))
    monkeypatch.setattr(files, "recording", lambda surah: tmp_path / "087.mp3")
    monkeypatch.setattr(recognition, "Recognizer", lambda: None)
    monkeypatch.setattr(surah_audio, "find_split",
                        lambda *a, **k: (night, {"basmala": 1.0, "18": 1.0, "19": 0.97}))
    files.make_split(87, {"basmala", "18", "19"})
    assert files.split_path(87) == state / "087.json"
    assert files.matches(87) == {**committed["match"], "19": 0.97}
    segments = files.segments(87)
    assert segments["19"] == (76.86, 82.073) and segments["basmala"] == (0.31, 2.94)        # checked again
    assert segments["10"] == (41.53, 44.12) and segments["11"] == (44.12, 46.51)            # as they were checked


def test_a_checked_segment_is_not_put_back_over_its_neighbour():
    from quran_reels.sources.surah_audio import kept_cuts

    labels = ["1", "2", "3", "4"]
    before = {"segments": {"1": [0, 5], "2": [5, 9.6], "3": [9.6, 14], "4": [14, 20]},
              "match": {"1": 1.0, "2": 0.9, "3": 1.0}}
    night = {"1": (0, 4.9), "2": (4.9, 9.0), "3": (9.0, 14.2), "4": (14.2, 20)}
    # 3 checked again from 9.0 on: the old 2 ran to 9.6, over it, so it stays out; then the old 1, over the new 2, too
    assert kept_cuts(before, night, {"3": 1.0}, {"3"}, labels) == (
        {"1": (0, 4.9), "2": (4.9, 9.0), "3": (9.0, 14.2), "4": (14.2, 20)}, {"3": 1.0})
    # 4 checked: the three others are put back together, as they were checked
    segments, scores = kept_cuts(before, night, {"4": 0.8}, {"4"}, labels)
    assert segments == {"1": (0, 5), "2": (5, 9.6), "3": (9.6, 14), "4": (14.2, 20)}
    assert scores == {"1": 1.0, "2": 0.9, "3": 1.0, "4": 0.8}
    # a segment checked again and refused is not put back; a whole surah checked: nothing is
    assert "3" not in kept_cuts(before, night, {"4": 0.8}, {"3", "4"}, labels)[1]
    assert kept_cuts(before, night, {"4": 0.8}, None, labels) == (night, {"4": 0.8})


@pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="needs ffmpeg")
def test_a_cut_that_starts_on_a_tiny_frame(tmp_path):
    # ffmpeg 9.0.2 (the workflows' static build) refused this cut of an MP3 with «flac:
    # invalid block size: 11» (Omar Hisham 101:2, 2026-11-06): same times, generated audio.
    from quran_reels.sources.surah_audio import cut, duration

    mp3 = tmp_path / "s.mp3"
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-f", "lavfi", "-i",
                    "sine=frequency=440:sample_rate=44100:duration=12", "-ac", "2",
                    "-c:a", "libmp3lame", "-b:a", "320k", str(mp3)], check=True)
    out = cut(mp3, 7.080, 8.490, tmp_path / "c.flac")
    assert abs(duration(out) - 1.41) < 0.03


# ---- the basmala on the recording itself (Tawfiq As-Sayegh, 2026-11-11) -----------------------

BASMALA = "بِسْمِ ٱللَّهِ ٱلرَّحْمَـٰنِ ٱلرَّحِيمِ"
ISTIADHA = "أَعُوذُ بِاللَّهِ مِنَ الشَّيْطَانِ الرَّجِيمِ"


def recording(path: Path, *parts: tuple[float, bool]) -> Path:
    """A 16 kHz mono WAV: (seconds, sound?) one after the other, a tone for recitation."""
    rate = 16000
    chunks = []
    for seconds, sound in parts:
        t = np.arange(round(seconds * rate)) / rate
        chunks.append(0.3 * np.sin(2 * np.pi * 220 * t) if sound else np.zeros(len(t)))
    data = (np.concatenate(chunks) * 32767).astype("<i2")
    import wave
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(data.tobytes())
    return path


class Says:
    """A recogniser that hears each utterance whose middle is in the clip, and nothing of one
    cut short: as the real one, which heard the basmala alone in a clip that ended with the
    first 0.7 s of «الم». Each sample holds its own time (see `clock`)."""

    def __init__(self, *spans: tuple[float, float, str]):
        self.spans = spans

    def text(self, samples):
        a, b = float(samples[0]), float(samples[-1])
        return " ".join(t for s, e, t in self.spans if a <= (s + e) / 2 <= b)

    def words(self, samples):
        return []


def clock(monkeypatch, seconds: float) -> None:
    """find_split's samples say what time it is, for `Says`; the silences come from the file."""
    from quran_reels.sources import surah_audio

    monkeypatch.setattr(surah_audio, "decode",
                        lambda path: np.arange(int(seconds * 16000), dtype=np.float32) / 16000)


# Tawfiq As-Sayegh, surah 29, as measured: the basmala until 2.34, a stop of 0.65 s that two
# clicks break into 0.16 + 0.17 + 0.21 s, «الم» from 2.99 to 9.3, 29:2 from 9.7.
SAYEGH_29 = [(0.23, False), (2.11, True), (0.16, False), (0.09, True), (0.17, False),
             (0.02, True), (0.21, False), (6.31, True), (0.40, False), (5.30, True)]


@pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="needs ffmpeg")
def test_a_stop_broken_by_clicks_is_one_stop(tmp_path):
    from quran_reels.sources.surah_audio import stops

    wav = recording(tmp_path / "029.wav", *SAYEGH_29)
    plain, _ = pauses(wav)                       # silencedetect wants 0.3 s without a break
    assert [round(p.start, 1) for p in plain] == [9.3]
    [stop] = stops(wav, 6.0)
    assert stop.start == pytest.approx(2.34, abs=0.03) and stop.end == pytest.approx(2.99, abs=0.03)
    assert [round(p.start, 1) for p in stops(wav, 12.0)] == [2.3, 9.3]


def test_a_basmala_is_one_utterance():
    from quran_reels.sources.surah_audio import basmala_break, basmala_lead, basmala_stop

    stop = Pause(2.34, 2.99)
    # 29: cut on mp3quran's start of 29:1 (3.68), 0.69 s into «الم»; then at the stop
    assert "0.69 s recited after a stop of 0.65 s" in basmala_break([stop], 0.0, 3.68)
    assert basmala_break([stop], 0.0, 2.59) == ""
    assert basmala_stop([stop], 0.0, 3.68 + 0.4) == stop     # a basmala of 2.1 s is one
    assert basmala_lead([stop], 0.0, stop) is None           # nothing before it
    # 78: the isti'adha, a stop, the basmala, a stop, 78:1
    first, second = Pause(3.29, 3.79), Pause(6.60, 6.95)
    assert "inside the basmala" in basmala_break([first, second], 0.228, 6.89)
    assert basmala_stop([first, second], 0.0, 6.9 + 0.4) == second
    assert basmala_lead([first, second], 0.0, second) == first
    assert basmala_break([first, second], 3.54, 6.775) == ""
    # a silence at the very start of the file, or the stop the segment ends in, is no break
    assert basmala_break([Pause(0.0, 0.5), Pause(4.0, 4.6)], 0.25, 4.25) == ""


@pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="needs ffmpeg")
def test_the_basmala_ends_at_a_stop_that_clicks_break(tmp_path, monkeypatch):
    """The reel 29:60 said «Alif» after its basmala (YouTube, 2026-11-11): the cut was on the
    published start of 29:1, the stop before it was not seen, and recognition heard the
    basmala alone in that segment."""
    from quran_reels.sources.surah_audio import find_split

    wav = recording(tmp_path / "029.wav", *SAYEGH_29)
    clock(monkeypatch, 15.0)
    says = Says((0.23, 2.34, BASMALA), (2.99, 9.3, "الم"), (9.7, 15.0, "أَحَسِبَ النَّاسُ"))
    segments, scores = find_split(wav, ["basmala", "1", "2"],
                                  [BASMALA, "الٓمٓ", "أَحَسِبَ ٱلنَّاسُ"], [3.68, 5.82, 5.3], says,
                                  starts=[None, 3.68, 9.5], check={"basmala", "2"})
    assert segments["basmala"] == pytest.approx((0.0, 2.59), abs=0.04)     # not 3.68
    assert segments["1"][0] == pytest.approx(2.74, abs=0.04)
    assert scores == {"basmala": 1.0, "2": 1.0}


@pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="needs ffmpeg")
def test_the_basmala_starts_after_an_istiadha(tmp_path, monkeypatch):
    """Tawfiq As-Sayegh's surah 78 starts with the isti'adha: both were the basmala's segment,
    recognised 0.77."""
    from quran_reels.sources.surah_audio import find_split

    wav = recording(tmp_path / "078.wav", (0.23, False), (3.06, True), (0.50, False),
                    (2.81, True), (0.35, False), (3.65, True), (0.40, False), (3.0, True))
    clock(monkeypatch, 14.0)
    says = Says((0.23, 3.29, ISTIADHA), (3.79, 6.6, BASMALA), (6.95, 10.6, "عَمَّ يَتَسَاءَلُونَ"),
                (11.0, 14.0, "عَنِ النَّبَإِ الْعَظِيمِ"))
    segments, scores = find_split(wav, ["basmala", "1", "2"],
                                  [BASMALA, "عَمَّ يَتَسَآءَلُونَ", "عَنِ ٱلنَّبَإِ ٱلْعَظِيمِ"],
                                  [6.9, 4.0, 3.1], says, starts=[None, 6.9, 10.9])
    assert segments["basmala"] == pytest.approx((3.54, 6.775), abs=0.04)
    assert scores == {"basmala": 1.0, "1": 1.0, "2": 1.0}


@pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="needs ffmpeg")
def test_a_basmala_that_the_recording_contradicts_is_never_cut(tmp_path):
    """The render's last look: a split checked before this rule (the state branch's 29 of
    Tawfiq As-Sayegh) is refused when the reel is made, and the nightly run cuts it again."""
    from quran_reels.sources.http import write_json
    from quran_reels.sources.surah_audio import CutError, SurahFiles

    files = SurahFiles(tmp_path / "cache", None, "tawfeeq-sayegh", "https://x/{surah:03d}.mp3",
                       [tmp_path / "splits"], lambda surah: {}, lambda surah: {})
    files.dir.mkdir(parents=True)
    recording(files.dir / "029.mp3", *SAYEGH_29)
    split = {"source": "https://x/029.mp3", "match": {"basmala": 1.0, "1": 1.0},
             "segments": {"basmala": [0.0, 3.68], "1": [3.68, 9.64]}}
    write_json(tmp_path / "splits" / "029.json", split)
    assert "0.69 s recited after a stop" in files.basmala_problem(29)
    with pytest.raises(CutError, match="the basmala of surah 29 is cut wrong"):
        files.basmala(29, "001001")
    assert not list(files.dir.glob("*.flac"))
    split["segments"] = {"basmala": [0.0, 2.59], "1": [2.74, 9.64]}
    write_json(tmp_path / "splits" / "029.json", split)
    assert files.basmala_problem(29) == ""
    assert files.basmala(29, "001001").name == "029bsm-0-2590.flac"
    assert files.fetch_file("029001").is_file()                  # an ayah is not asked
    assert files.basmala_problem(9) == "" and files.basmala_problem(30) == ""    # none, no split


def test_a_basmala_is_heard_as_itself_not_after_an_istiadha():
    """Recognised 0.77 with a repetition allowed (as if recited twice), and passed at 0.75:
    Tawfiq As-Sayegh's surahs 6, 40 and 78 started their videos with the isti'adha."""
    from quran_reels.sources.surah_audio import enough

    both = f"{ISTIADHA} {BASMALA}"
    assert heard_matches(both, BASMALA, "", "الٓمٓ") == pytest.approx(0.77, abs=0.01)
    strict = heard_matches(both, BASMALA, "", "الٓمٓ", repeat=False)
    assert strict < 0.75 and not enough("basmala", strict)
    assert enough("basmala", heard_matches(BASMALA, BASMALA, "", "الٓمٓ", repeat=False))
    short = heard_matches("بِسْمِ اللَّهِ الرَّحْمَنِ", BASMALA, "", "الٓمٓ", repeat=False)
    assert enough("1", short) and not enough("basmala", short)      # its last word missing


def test_a_basmala_checked_under_the_old_rule_reads_as_not_checked(tmp_path):
    from quran_reels.sources.http import write_json
    from quran_reels.sources.surah_audio import SurahFiles

    files = SurahFiles(tmp_path / "cache", None, "tawfeeq-sayegh", "https://x/{surah:03d}.mp3",
                       [tmp_path / "splits"], lambda surah: {}, lambda surah: {})
    write_json(tmp_path / "splits" / "040.json", {
        "segments": {"basmala": [0.0, 5.914], "60": [900.0, 915.0]},
        "match": {"basmala": 0.77, "60": 0.8}})
    assert files.matches(40) == {"60": 0.8}
    with pytest.raises(SystemExit, match="the basmala is not checked"):
        files.checked(40, "basmala")
    # A split with its basmala heard as itself is read before that one, even with fewer ayahs.
    files.splits = [tmp_path / "repo", tmp_path / "splits"]
    write_json(tmp_path / "splits" / "040.json", {
        "segments": {"basmala": [0.0, 5.914], "59": [880.0, 894.6], "60": [894.6, 911.5]},
        "match": {"basmala": 0.77, "59": 1.0, "60": 1.0}})
    write_json(tmp_path / "repo" / "040.json", {
        "segments": {"basmala": [2.885, 5.48], "60": [894.63, 911.55]},
        "match": {"basmala": 1.0, "60": 1.0}})
    assert files.split_path(40) == tmp_path / "repo" / "040.json"
    assert files.matches(40) == {"basmala": 1.0, "60": 1.0}


@pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="needs ffmpeg")
def test_a_stop_that_never_reaches_silence_is_a_stop(tmp_path):
    """Tawfiq As-Sayegh, surahs 6 and 40: 0.4 s between the isti'adha and the basmala, 20 dB
    under his voice but never under -35 dB for long: silencedetect sees no stop there."""
    from quran_reels.sources.surah_audio import stops

    rate = 16000
    t = np.arange(8 * rate) / rate
    voice = 0.3 * np.sin(2 * np.pi * 220 * t)
    voice[int(2.7 * rate):int(3.1 * rate)] *= 0.07          # 23 dB down: about -36 dB, peaks -33
    voice[int(5.4 * rate):int(6.2 * rate)] = 0.0
    import wave
    wav = tmp_path / "040.wav"
    with wave.open(str(wav), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes((voice * 32767).astype("<i2").tobytes())
    plain, _ = pauses(wav, until=8.0)
    assert [round(p.start, 1) for p in plain] == [5.4]
    assert [(round(p.start, 1), round(p.end, 1)) for p in stops(wav, 8.0)] == [(2.7, 3.1),
                                                                               (5.4, 6.2)]


@pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="needs ffmpeg")
@pytest.mark.parametrize("after, kept", [("مَطْلَعِ ٱلْفَجْرِ", "whole"), ("صدق الله العظيم", "published")])
def test_a_published_end_that_cuts_the_last_ayah_short_is_not_kept(tmp_path, monkeypatch, after, kept):
    """Tawfiq As-Sayegh's 97:5 (2026-11-21): mp3quran ends it at 34.32 s, his voice goes on to 35.2 s; cut at the published
    end, the ayah lost « مطلع الفجر » and was heard at 0.62, so YouTube had nothing for 97:1-5. The end of the recitation is
    tried too and kept when the ayah is heard better; words that are not the surah after it stay out."""
    from quran_reels.sources.surah_audio import find_split

    wav = recording(tmp_path / "097.wav", (0.2, False), (4.0, True), (0.6, False), (4.0, True), (0.8, False))
    clock(monkeypatch, 9.6)
    last = "سَلَٰمٌ هِيَ حَتَّىٰ مَطْلَعِ ٱلْفَجْرِ"
    first_half = "سَلَٰمٌ هِيَ حَتَّىٰ" if kept == "whole" else last
    says = Says((0.2, 4.2, "إِنَّا أَنزَلْنَاهُ فِي لَيْلَةِ ٱلْقَدْرِ"), (4.8, 7.4, first_half), (7.4, 8.8, after))
    segments, scores = find_split(wav, ["1", "5"], ["إِنَّآ أَنزَلْنَٰهُ فِى لَيْلَةِ ٱلْقَدْرِ", last], [4.0, 4.0], says,
                                  starts=[0.2, 4.8], end=7.6)
    if kept == "whole":                       # the voice's end: the whole ayah heard
        assert segments["5"][1] == pytest.approx(9.05, abs=0.05) and scores["5"] == 1.0
    else:                                     # « صدق الله العظيم » after it: the published end stays
        assert segments["5"][1] < 8.0 and scores["5"] == 1.0


# ---- a recording that cannot be had is one passage not ready, not a crash --------------------

def _no_surah_35(tmp_path):
    import requests

    from quran_reels.sources.surah_audio import SurahFiles

    class Http404:
        def download(self, url, dest, min_bytes=1):
            if "/035.mp3" in url:
                r = requests.Response()
                r.status_code = 404
                raise requests.HTTPError("404 Client Error: Not Found for url: " + url, response=r)
            raise AssertionError("the next passages must not download in this test")

    return SurahFiles(tmp_path / "cache", Http404(), "omar-hisham-al-arabi",
                      "https://dn7.ca.archive.org/0/items/omar/{surah:03d}.mp3",
                      [tmp_path / "splits"], lambda s: {}, lambda s: {})


def test_a_missing_recording_is_said_in_one_line(tmp_path):
    with pytest.raises(SystemExit) as e:
        _no_surah_35(tmp_path).make_split(35, {"2"})
    assert str(e.value) == ("omar-hisham-al-arabi, surah 35: no recording of surah 35 at "
                            "dn7.ca.archive.org (404); nothing rendered")


def test_split_goes_on_after_a_passage_with_no_recording(tmp_path, monkeypatch, capsys):
    """2026-11-21: Omar Hisham has no surah 35 on archive.org; the 404 stopped the split of
    100, 99, 98... the same night. Now only 35:2-2 is not ready, and the exit code says so."""
    from types import SimpleNamespace

    from quran_reels import cli, config
    from quran_reels.sources import Sources

    audio = _no_surah_35(tmp_path)
    tried = []
    real = audio.make_split

    def make_split(surah, check=None):
        if surah == 35:
            return real(surah, check)
        tried.append(surah)
        return {}
    audio.make_split = make_split
    audio.matches = lambda surah: {}
    chapters = {s: {"verses_count": 11} for s in (35, 100, 99)}
    fake = SimpleNamespace(audio=audio, translation_slug="t",
                           quran=SimpleNamespace(ensure=lambda slug: None, chapters=chapters))
    monkeypatch.setattr(config, "load", lambda: SimpleNamespace(content={}))
    monkeypatch.setattr(Sources, "from_config", classmethod(lambda cls, cfg: fake))

    assert cli.main(["split", "35:2-2", "100:1-11", "99:1-8"]) == 1
    assert tried == [100, 99]
    err = capsys.readouterr().err
    assert "no recording of surah 35 at dn7.ca.archive.org (404)" in err
    assert "not ready: 35:2-2" in err
