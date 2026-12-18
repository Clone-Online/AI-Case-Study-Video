"""Generic helpers for case-study video builds: narration-synced
counters, sentence-level TTS timing, box-overlap asserts and
approved-lockup rendering. Brand/topic values come from
config; no brand specifics live here."""
import subprocess


def ffprobe_duration(path):
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries",
         "format=duration", "-of", "csv=p=0", str(path)],
        check=True, capture_output=True, text=True).stdout.strip()
    return float(out)

# --- narration-synced counters, sentence timing, overlap, lockup -------
# Measured defects these fix: (1) counters started at card appearance
# with front-loaded ease-out, showing 83-99% of a figure before it was
# spoken; (2) reveal times estimated by character position over a whole
# section drifted 0.5-3.9s; (3) brand lockups redrawn ad hoc drifted
# from the approved mark; (4) badges overlapped cards.
import math as _math
import re as _re
from dataclasses import dataclass as _dataclass

MAX_COUNT_SECS = 1.5
PULSE_SECS = 0.9


def _clamp01(v):
    return 0.0 if v < 0.0 else 1.0 if v > 1.0 else v


def _ease_in_out(u):  # symmetric; NOT ease-out (front-loaded)
    u = _clamp01(u)
    return 4 * u ** 3 if u < 0.5 else 1 - (-2 * u + 2) ** 3 / 2


@_dataclass(frozen=True)
class Counter:
    """Counts ONLY during the spoken number phrase: last
    min(phrase duration, MAX_COUNT_SECS) of the window, <10% at phrase
    start, lands exactly at phrase_end, pulse() peaks at land."""
    target: float
    phrase_start: float
    phrase_end: float
    max_count_secs: float = MAX_COUNT_SECS

    @property
    def count_start(self):
        return self.phrase_end - min(
            self.phrase_end - self.phrase_start, self.max_count_secs)

    def fraction(self, t):
        if t <= self.count_start:
            return 0.0
        if t >= self.phrase_end:
            return 1.0
        return _ease_in_out((t - self.count_start)
                            / (self.phrase_end - self.count_start))

    def value(self, t):
        return self.target * self.fraction(t)

    def pulse(self, t):
        dt = t - self.phrase_end
        if dt < 0 or dt > PULSE_SECS:
            return 0.0
        return _math.cos(0.5 * _math.pi * dt / PULSE_SECS) ** 2

    def assert_sync(self):
        assert self.phrase_end > self.phrase_start >= 0
        assert self.count_start >= self.phrase_start
        assert self.fraction(self.phrase_start) < 0.10
        assert self.fraction(self.phrase_end) == 1.0
        assert self.pulse(self.phrase_end - 0.01) == 0.0
        assert self.pulse(self.phrase_end) == 1.0
        return True


_SENT_SPLIT = _re.compile(r"(?<=[.!?])\s+(?=[A-Z0-9\"“])")


def split_sentences(text):
    parts = [p.strip() for p in _SENT_SPLIT.split(text.strip()) if p.strip()]
    assert parts, "no sentences in narration text"
    return parts


@_dataclass(frozen=True)
class SentenceTiming:
    """Reveal timing from per-sentence MEASURED TTS durations.
    Synthesise one clip per sentence, measure each (ffprobe), then
    interpolate only inside the containing sentence."""
    sentences: tuple
    durations: tuple
    gap: float = 0.0

    @classmethod
    def from_measured(cls, sentences, durations, gap=0.0):
        assert len(sentences) == len(durations) and sentences
        assert all(d > 0 for d in durations)
        return cls(tuple(sentences), tuple(float(d) for d in durations),
                   float(gap))

    @property
    def total(self):
        return sum(self.durations) + self.gap * (len(self.durations) - 1)

    def _locate(self, phrase):
        needle = phrase.lower()
        for i, s in enumerate(self.sentences):
            j = s.lower().find(needle)
            if j >= 0:
                return i, sum(self.durations[:i]) + self.gap * i, j
        raise AssertionError(f"reveal phrase not in narration: {phrase!r}")

    def reveal_time(self, phrase):
        i, start, j = self._locate(phrase)
        return start + self.durations[i] * (j / len(self.sentences[i]))

    def phrase_window(self, phrase):
        i, start, j = self._locate(phrase)
        s, d = self.sentences[i], self.durations[i]
        return (start + d * (j / len(s)),
                start + d * ((j + len(phrase)) / len(s)))


def assert_sorted_reveals(times):
    times = list(times)
    assert all(b >= a for a, b in zip(times, times[1:])), \
        f"reveal times out of order: {times}"
    return True


@_dataclass(frozen=True)
class Box:
    name: str
    x: float
    y: float
    w: float
    h: float

    @property
    def x1(self):
        return self.x + self.w

    @property
    def y1(self):
        return self.y + self.h


def assert_no_overlap(boxes, padding=0.0, canvas=None):
    """Pairwise non-overlap (+ clearance) and inside-canvas assert for
    every badge/chip/card/source-bar box, before rendering."""
    boxes = list(boxes)
    for b in boxes:
        assert b.w > 0 and b.h > 0, f"box {b.name!r} non-positive size"
        if canvas:
            W, H = canvas
            assert 0 <= b.x and 0 <= b.y and b.x1 <= W and b.y1 <= H, \
                f"box {b.name!r} outside canvas {canvas}"
    for i, a in enumerate(boxes):
        for b in boxes[i + 1:]:
            overlap = not (a.x1 + padding <= b.x or b.x1 + padding <= a.x
                           or a.y1 + padding <= b.y or b.y1 + padding <= a.y)
            assert not overlap, f"boxes overlap: {a.name!r} vs {b.name!r}"
    return True


# Approved-lockup rendering: parameters come from config (brand,
# division label, accent, fonts) and are then FIXED — never redraw the
# logo ad hoc per build. Construction: parent Bold white with accent
# hyphen/detail, tracking -0.01em; division Light, accent, tracking
# +0.15em, single line, width-fitted (long labels stay smaller via
# min(hierarchy ratio, width-fit)); phi box w x w/phi; ink gap
# 0.25 x parent cap-height; flush-left, laid out by ink.
PHI = 1.618033988749895


def draw_lockup(img, x, y, w, parent, division, accent,
                font_bold, font_light, parent_color=(255, 255, 255),
                hierarchy_division=None):
    """Draw the configured approved lockup into PIL image img.
    parent e.g. "Brand-Name" (hyphen drawn in accent), division e.g.
    "DIVISION LABEL". hierarchy_division: optional shorter reference
    label whose width-fit size caps the division size (keeps long
    division labels subordinate). Returns (w, h)."""
    from PIL import Image, ImageDraw, ImageFont

    def font(path, size):
        return ImageFont.truetype(path, max(8, int(round(size))))

    def line_width(d, line):
        segs, tr = line
        n = sum(len(t) for t, _, _, _ in segs)
        total = sum(d.textlength(ch, font=font(p, s))
                    for t, p, s, _ in segs for ch in t)
        return total + (tr * max(s for _, _, s, _ in segs) * (n - 1)
                        if n > 1 else 0)

    def draw_line(d, line, lx, ly):
        segs, tr = line
        flat = [(ch, font(p, s), s, c) for t, p, s, c in segs for ch in t]
        cur = lx
        for i, (ch, fnt, size, color) in enumerate(flat):
            d.text((cur, ly), ch, font=fnt, fill=color)
            cur += d.textlength(ch, font=fnt)
            if i < len(flat) - 1:
                cur += tr * size

    def parent_line(size):
        segs, buf = [], ""
        for ch in parent:
            if ch == "-":
                if buf:
                    segs.append((buf, font_bold, size, parent_color)); buf = ""
                segs.append(("-", font_bold, size, accent))
            else:
                buf += ch
        if buf:
            segs.append((buf, font_bold, size, parent_color))
        return (segs, -0.01)

    def division_line(size, text):
        return ([(text, font_light, size, accent)], 0.15)

    def fit(d, fn):
        lo, hi = 10.0, 500.0
        for _ in range(28):
            mid = (lo + hi) / 2
            if line_width(d, fn(mid)) < w:
                lo = mid
            else:
                hi = mid
        return (lo + hi) / 2

    def ink(line):
        tmp = Image.new("RGBA", (max(int(w) + 80, 200), 400), (0, 0, 0, 0))
        draw_line(ImageDraw.Draw(tmp), line, 0, 0)
        bbox = tmp.split()[3].getbbox()
        assert bbox, "lockup line rendered empty"
        return bbox, tmp

    d = ImageDraw.Draw(img)
    s1 = fit(d, parent_line)
    s2 = fit(d, lambda s: division_line(s, division))
    if hierarchy_division:
        s2 = min(s2, fit(d, lambda s: division_line(s, hierarchy_division)))
    p_box, p_layer = ink(parent_line(s1))
    d_box, d_layer = ink(division_line(s2, division))
    p_h, d_h = p_box[3] - p_box[1], d_box[3] - d_box[1]
    cap = d.textbbox((0, 0), "H", font=font(font_bold, s1))
    gap = 0.25 * (cap[3] - cap[1])
    h = int(round(w / PHI))
    stack = p_h + gap + d_h
    assert stack <= h, "lockup ink stack exceeds phi box"
    pad_top = (h - stack) / 2.0
    p_crop = p_layer.crop(p_box)
    img.paste(p_crop, (int(round(x)), int(round(y + pad_top))), p_crop)
    d_crop = d_layer.crop(d_box)
    img.paste(d_crop, (int(round(x)),
                       int(round(y + pad_top + p_h + gap))), d_crop)
    return w, h
