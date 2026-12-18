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
    estimate: bool = False
    currency: str = ""
    suffix: str = ""
    decimals: int = 0

    def display(self, t):
        """On-screen value at t. Estimate figures (estimate=True) MUST
        display "~" and, for money, their currency — see the figure
        rules in the skill; assert_sync() enforces it."""
        v = self.value(t)
        num = f"{v:,.{self.decimals}f}" if self.decimals else f"{v:,.0f}"
        return ("~" if self.estimate else "") + self.currency + num + self.suffix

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
        # Pulse PEAK must equal land: an envelope that merely STARTS
        # at land peaks ~0.46s late (a real fault found in production).
        for dt in (0.02, 0.1, 0.23, 0.46):
            assert self.pulse(self.phrase_end + dt) < 1.0, (
                "pulse still at peak after land — late pulse")
        scan = [self.phrase_end - 0.5 + i * 0.01 for i in range(141)]
        peak_t = max(scan, key=self.pulse)
        assert abs(peak_t - self.phrase_end) < 0.011, (
            f"pulse peak at {peak_t:.2f}, not at land {self.phrase_end:.2f}")
        if self.estimate:
            landed = self.display(self.phrase_end)
            assert landed.startswith("~"), (
                f"estimate counter display {landed!r} lacks '~'")
            if self.currency:
                assert self.currency in landed, (
                    f"estimate money counter display {landed!r} lacks "
                    f"currency {self.currency!r}")
        return True

    def gate_evidence(self):
        """Package evidence row: pulse timestamp vs phrase-end
        timestamp (pulse fires AT phrase end, when the counter
        lands — never at phrase start), plus the landed display."""
        return {
            "target": self.target,
            "phrase_start": round(self.phrase_start, 3),
            "phrase_end": round(self.phrase_end, 3),
            "count_start": round(self.count_start, 3),
            "fraction_at_phrase_start": round(self.fraction(self.phrase_start), 4),
            "fraction_at_phrase_end": round(self.fraction(self.phrase_end), 4),
            "pulse_timestamp": round(self.phrase_end, 3),
            "pulse_peak_timestamp": round(
                max([self.phrase_end - 0.5 + i * 0.01 for i in range(141)],
                    key=self.pulse), 3),
            "pulse_peak_equals_land": abs(
                max([self.phrase_end - 0.5 + i * 0.01 for i in range(141)],
                    key=self.pulse) - self.phrase_end) < 0.011,
            "pulse_at_phrase_end": self.pulse(self.phrase_end),
            "pulse_before_land": self.pulse(self.phrase_end - 0.01),
            "estimate": self.estimate,
            "currency": self.currency,
            "landed_display": self.display(self.phrase_end),
        }


def assert_estimate_display(display, currency=""):
    """An estimate figure's display string MUST start with '~' and,
    for money, contain its currency. Raises AssertionError otherwise."""
    assert display.startswith("~"), (
        f"estimate figure display {display!r} lacks '~'")
    if currency:
        assert currency in display, (
            f"estimate money display {display!r} lacks currency {currency!r}")
    return True


_MONTHS = {
    "jan": "january", "feb": "february", "mar": "march", "apr": "april",
    "may": "may", "jun": "june", "jul": "july", "aug": "august",
    "sep": "september", "sept": "september", "oct": "october",
    "nov": "november", "dec": "december",
}


def _norm_dates(text):
    out = text.lower()
    for abbr, full in sorted(_MONTHS.items(), key=lambda kv: -len(kv[0])):
        out = _re.sub(rf"\b{abbr}\b", full, out)
    return out


def check_figures(figures, caption_text, vo_text):
    """Figure-rule gate. figures: dicts {label, display, estimate,
    currency, dated, as_of}. Estimates must satisfy
    assert_estimate_display(); dated figures must carry
    "reported as of [as_of]" in BOTH caption_text and vo_text
    (month abbreviations/full names normalised). Returns evidence
    rows; raises AssertionError on the first violation."""
    evidence = []
    cap = _norm_dates(caption_text)
    vo = _norm_dates(vo_text)
    for f in figures:
        row = {"label": f["label"], "display": f["display"],
               "estimate": bool(f.get("estimate")),
               "dated": bool(f.get("dated")), "as_of": f.get("as_of", "")}
        if f.get("estimate"):
            assert_estimate_display(f["display"], f.get("currency", ""))
            row["rule_a"] = "PASS"
        else:
            row["rule_a"] = "N/A"
        if f.get("dated"):
            date = _norm_dates(f["as_of"])
            assert "reported as of" in cap and date in cap, (
                f"dated figure {f['label']!r}: caption lacks "
                f"'reported as of {f['as_of']}'")
            assert "reported as of" in vo and date in vo, (
                f"dated figure {f['label']!r}: VO lacks "
                f"'reported as of {f['as_of']}'")
            row["rule_b"] = "PASS"
        else:
            row["rule_b"] = "N/A"
        evidence.append(row)
    return evidence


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


# Approved-lockup rendering: render the lockup exclusively from the
# config-pinned parameters captured from the user's approved sample
# at setup; never redraw or re-derive it per build. The `geometry`
# argument is that pinned parameter set — this module bakes in no
# lockup geometry of its own. The verification gate hash/compares
# the rendered lockup against the approved sample, per placement.


def draw_lockup(img, x, y, w, parent, division, accent,
                font_bold, font_light, geometry,
                parent_color=(255, 255, 255), hierarchy_division=None):
    """Draw the approved lockup into PIL image img using ONLY the
    config-pinned `geometry` captured from the user's approved
    sample at setup. Required geometry keys: `box_height` (lockup
    box height in px at this width), `parent_tracking`,
    `division_tracking`, and `ink_gap_ratio` (ink gap as a fraction
    of the parent cap-height). parent e.g. "Brand-Name" (hyphen
    drawn in accent), division e.g. "DIVISION LABEL".
    hierarchy_division: optional shorter reference label whose
    width-fit size caps the division size (keeps long division
    labels subordinate). Returns (w, h)."""
    from PIL import Image, ImageDraw, ImageFont

    for key in ("box_height", "parent_tracking", "division_tracking",
                "ink_gap_ratio"):
        assert key in geometry, f"lockup geometry missing pinned key {key!r}"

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
        return (segs, geometry["parent_tracking"])

    def division_line(size, text):
        return ([(text, font_light, size, accent)],
                geometry["division_tracking"])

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
    gap = geometry["ink_gap_ratio"] * (cap[3] - cap[1])
    h = int(round(geometry["box_height"]))
    stack = p_h + gap + d_h
    assert stack <= h, "lockup ink stack exceeds pinned box height"
    pad_top = (h - stack) / 2.0
    p_crop = p_layer.crop(p_box)
    img.paste(p_crop, (int(round(x)), int(round(y + pad_top))), p_crop)
    d_crop = d_layer.crop(d_box)
    img.paste(d_crop, (int(round(x)),
                       int(round(y + pad_top + p_h + gap))), d_crop)
    return w, h
