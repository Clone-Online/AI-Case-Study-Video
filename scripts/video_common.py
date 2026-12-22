"""Generic helpers for case-study video builds: fade-in number
displays, sentence-level TTS timing, box-overlap asserts and
approved-lockup rendering. Brand/topic values come from
config; no brand specifics live here."""
import subprocess


def ffprobe_duration(path):
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries",
         "format=duration", "-of", "csv=p=0", str(path)],
        check=True, capture_output=True, text=True).stdout.strip()
    return float(out)

# --- fade-in numbers, sentence timing, overlap, lockup ----------------
# Measured defects these fix: (1) animated numbers ran ahead of the
# voice (counting is removed — numbers fade in as their final value);
# (2) reveal times estimated by character position over a whole
# section drifted 0.5-3.9s (measured sentence timing only; the
# proportional helper raises); (3) brand lockups redrawn ad hoc
# drifted from the approved mark; (4) badges overlapped cards.
import os as _os
import re as _re
from dataclasses import dataclass as _dataclass

# --- number display: fade-in only --------------------------------------
# Numbers are NEVER animated by counting and NEVER emphasised with an
# emphasis flash: syncing a count to the spoken number phrase repeatedly
# failed in practice (values ran ahead of the voice). A number appears
# exactly like every other reveal: its FINAL value fades in over
# FADE_SECS starting when the number phrase begins to be spoken
# (measured sentence timing). No counting, no pulse, ever.
FADE_SECS = 0.6        # fade-in duration for a number display
POINT_PAUSE_SECS = 0.6  # silence between POINTS within a segment;
# the longer inter-segment pause (1.5s by default) is unchanged


def _clamp01(v):
    return 0.0 if v < 0.0 else 1.0 if v > 1.0 else v


@_dataclass(frozen=True)
class Counter:
    """A number shown as a fade-in of its final value.

    The class name is kept for call-site compatibility — it does NOT
    count. phrase_start/phrase_end: the measured (sentence-timing)
    window in which narration says the number phrase, in seconds
    within the segment. The final value fades in from phrase_start
    over fade_secs (opacity 0 before, 1 after fade_end); the
    displayed text is the final value at every instant.

    FIGURE RULES:
    - estimate=True: the on-screen display MUST be "~" + currency +
      ABBREVIATED magnitude (K/M/B/T) via display() — "~US$100M",
      "~SG$2M", "~€40M", "~18K". For money figures currency= is
      required and must NAME the currency ("US$", "SG$", "A$" —
      never a bare "$"; "€"/"£" are used as-is). "<" / ">" are
      NEVER combined with "~". assert_sync() fails on violations.
    - exact figures (estimate=False): the source's number is used
      exactly — full comma-grouped digits, no abbreviation, no
      rounding, no "~".
    - dated figures: not a display concern — the caption AND the
      narration must carry "reported as of [date]"; gate-check with
      check_figures() below.
    """
    target: float
    phrase_start: float
    phrase_end: float
    fade_secs: float = FADE_SECS
    estimate: bool = False
    currency: str = ""
    money: bool = False
    suffix: str = ""
    decimals: int = 0

    def __post_init__(self):
        # Validation at CONSTRUCTION: combinations that can never
        # pass the figure gate fail here, at the call site.
        assert self.phrase_end > self.phrase_start >= 0, (
            f"number phrase window invalid: {self.phrase_start}.."
            f"{self.phrase_end}")
        assert self.fade_secs > 0, "fade_secs must be > 0"
        assert not (self.money and not self.currency), (
            "money figure requires currency= — a bare number or a "
            "bare '$' is banned (figure rule)")
        assert not (self.estimate and self.suffix), (
            "estimate displays are '~' + currency + abbreviated "
            "magnitude only; a suffix can never pass "
            "assert_estimate_display — register the figure as exact "
            "or drop the suffix")

    def display(self, t=None):
        """The final formatted on-screen value (same at every t).
        Estimates: "~" + currency + ABBREVIATED magnitude (K/M/B/T)
        — "~US$100M", "~18K"; never "</>" with "~", never a full
        comma-grouped number. Exact figures keep the full grouped
        format ("2,773")."""
        if self.estimate:
            return "~" + self.currency + abbreviate_magnitude(self.target) + self.suffix
        if self.decimals:
            num = f"{self.target:,.{self.decimals}f}"
        else:
            num = f"{self.target:,.0f}"
        return self.currency + num + self.suffix

    @property
    def fade_start(self):
        return self.phrase_start

    @property
    def fade_end(self):
        return self.phrase_start + self.fade_secs

    @property
    def count_start(self):
        """Legacy alias for fade_start (counting is removed)."""
        return self.fade_start

    def opacity(self, t):
        """Fade-in opacity at time t: 0 before the number phrase is
        spoken, smooth ramp over fade_secs, 1 afterwards."""
        if t <= self.fade_start:
            return 0.0
        if t >= self.fade_end:
            return 1.0
        u = (t - self.fade_start) / self.fade_secs
        return u * u * (3 - 2 * u)  # smoothstep

    def fraction(self, t):
        """Legacy alias: now the fade opacity (was a counting
        fraction before counting was removed)."""
        return self.opacity(t)

    def value(self, t=None):
        """The final value at every instant — no counting."""
        return self.target

    def assert_sync(self):
        assert self.phrase_end > self.phrase_start >= 0, (
            f"number phrase window invalid: {self.phrase_start}..{self.phrase_end}")
        assert self.fade_secs > 0, "fade_secs must be > 0"
        assert self.opacity(self.phrase_start - 0.01) == 0.0, (
            "number visible before its phrase is spoken")
        assert self.opacity(self.phrase_start) == 0.0, (
            "number must start its fade exactly at phrase start")
        assert 0.0 < self.opacity(self.phrase_start + self.fade_secs / 2) < 1.0, (
            "fade not in progress mid-fade")
        assert self.opacity(self.fade_end) == 1.0, "fade not complete at fade_end"
        if self.phrase_end >= self.fade_end:
            assert self.opacity(self.phrase_end) == 1.0, (
                "opacity regressed after fade")
        # A phrase SHORTER than the fade is legitimate (the fade
        # simply completes after the phrase ends).
        assert self.value() == self.target, (
            "counting behaviour present — numbers never count; "
            "they fade in as their final value")
        if self.estimate:
            assert not (self.money and not self.currency), (
                "estimate money display requires currency=")
            assert_estimate_display(self.display(), self.currency)
        return True

    def gate_evidence(self):
        """Evidence row for the package gate table: fade-in
        timestamp vs the number-phrase timing, plus the estimate
        display. (Fade timing/opacity only — there is no count and
        no emphasis flash to evidence.)"""
        return {
            "target": self.target,
            "number_phrase_start": round(self.phrase_start, 3),
            "number_phrase_end": round(self.phrase_end, 3),
            "fade_in_timestamp": round(self.fade_start, 3),
            "fade_complete_timestamp": round(self.fade_end, 3),
            "fade_secs": self.fade_secs,
            "opacity_before_phrase": self.opacity(self.phrase_start - 0.01),
            "opacity_at_fade_complete": self.opacity(self.fade_end),
            "display_final": self.display(),
            "estimate": self.estimate,
            "currency": self.currency,
        }


def aesthetic_review_evidence(segment, verdict, frame_file, notes=""):
    """Evidence row for the HUMAN-EYE AESTHETIC REVIEW. The review
    itself is a viewer judgement and cannot be automated: watch the
    finished video as a viewer and record, PER SEGMENT, whether it
    looks clean or cluttered/messy/ugly (crowded layout, unbalanced
    spacing, clashing elements, hard to look at). Any segment
    verdict other than "PASS" is a gate FAIL — a "FAIL" verdict
    raises AssertionError instead of returning a row."""
    assert verdict in ("PASS", "FAIL"), f"aesthetic verdict {verdict!r} invalid"
    assert segment and frame_file, "aesthetic evidence needs segment + frame file"
    assert verdict == "PASS", (
        f"aesthetic review FAIL for segment {segment!r} "
        f"(frame {frame_file}): {notes or 'looks cluttered/messy/ugly'} "
        f"— a FAIL verdict fails the build")
    return {
        "gate_item": "aesthetic_review",
        "segment": segment,
        "aesthetic_verdict": verdict,
        "frame_evidence": frame_file,
        "notes": notes,
    }


def assert_description(text, max_chars=5000):
    """Description-length gate: the assembled description must be
    <= max_chars (the usual platform limit). Trim order when over:
    hashtags, chapter detail, reference formatting — never the
    disclaimer, attribution, or 'reported as of' lines."""
    assert len(text) <= max_chars, (
        f"description is {len(text)} chars > {max_chars} "
        "(trim per assert_description docstring)")
    return len(text)


def counter_label_x(draw, display, font, num_x, pad=48):
    """X position for a counter card's side label: immediately right of
    the number with normal padding — NEVER pinned to a fixed column,
    which leaves a large blank gap after short numbers."""
    return int(round(num_x + draw.textlength(display, font=font) + pad))


MAX_CARD_GAP = 120  # px at 1920 wide


def measure_card_gaps(number_end_x, label_start_x=None,
                      content_end_x=None, box_right_x=None):
    """Blank-gap measurements for a number card: (a) number text end ->
    side-label start, (b) last content end -> box right edge."""
    gaps = {}
    if label_start_x is not None:
        gaps["number_to_label_gap_px"] = round(label_start_x - number_end_x, 1)
    if content_end_x is not None and box_right_x is not None:
        gaps["content_to_box_right_gap_px"] = round(box_right_x - content_end_x, 1)
    return gaps


def assert_no_blank_gap(number_end_x, label_start_x=None,
                        content_end_x=None, box_right_x=None,
                        max_gap=MAX_CARD_GAP, label="counter card"):
    """HARD GATE: a number card must not strand its side label across a
    blank gap, nor pad the box far past its content. Call with the
    actual draw geometry on every render; a gap over max_gap FAILS the
    build. Returns the measured gaps dict for gate evidence."""
    gaps = measure_card_gaps(number_end_x, label_start_x,
                             content_end_x, box_right_x)
    assert gaps, "assert_no_blank_gap: nothing to measure"
    for key, val in gaps.items():
        assert val <= max_gap, (
            f"{label}: blank gap {key} = {val:.0f}px exceeds "
            f"{max_gap}px — group the label with the number "
            f"(counter_label_x) and shrink the box to fit its content")
    return gaps


def measure_row_gaps(spans, box_right_x=None):
    """Blank-gap measurement for ANY single-row layout: `spans` is an
    ordered iterable of (start_x, end_x) content spans on one row
    inside a box. Returns consecutive span-to-span gaps and, if
    box_right_x is given, the trailing gap to the box right edge."""
    spans = [(float(s), float(e)) for s, e in spans]
    assert spans and all(e > s for s, e in spans), "row spans invalid"
    assert all(b[0] >= a[1] for a, b in zip(spans, spans[1:])), (
        f"row spans overlap or out of order: {spans}")
    gaps = {"row_gap_%d_px" % i: round(b[0] - a[1], 1)
            for i, (a, b) in enumerate(zip(spans, spans[1:]))}
    if box_right_x is not None:
        gaps["content_to_box_right_gap_px"] = round(box_right_x - spans[-1][1], 1)
    return gaps


def assert_row_no_blank_gap(spans, box_right_x=None, max_gap=MAX_CARD_GAP,
                              label="row"):
    """HARD GATE: no consecutive pair of content spans on a row may be
    separated by more than max_gap of blank, and the box must not pad
    more than max_gap past the last span. Returns the gaps dict."""
    gaps = measure_row_gaps(spans, box_right_x)
    assert gaps, "assert_row_no_blank_gap: nothing to measure"
    for key, val in gaps.items():
        assert val <= max_gap, (
            f"{label}: blank gap {key} = {val:.0f}px exceeds "
            f"{max_gap}px — group the content and shrink the box to fit")
    return gaps


# --- spacing standards ----------------------------------------------------
# Spacing lives HERE only; build scripts consume these constants and
# gates, never their own ad-hoc spacing numbers. Gaps are bounded BOTH
# ways: too close hard-fails below, too far hard-fails at MAX_CARD_GAP.
BOX_PAD = 14                # standard internal padding, text ink to box edge (px)
MIN_BOX_PAD = 12            # hard minimum internal padding, all sides (px)
MIN_TITLE_CONTENT_GAP = 40  # hard minimum title-block -> first content gap (px)
MAX_TITLE_CONTENT_GAP = MAX_CARD_GAP  # 120px — same too-far bound as blank-gap rule
TITLE_CONTENT_GAP = 56      # draw-space standard: title block-end y -> first content draw y
MIN_STACK_GAP = 10          # hard minimum gap between stacked boxes (px)


def measure_title_content_gap(title_bottom, content_top):
    """Gap (px) between a card's title block ink bottom and its first
    content element's ink/box top. Negative means overlap."""
    return round(float(content_top) - float(title_bottom), 1)


def assert_title_content_gap(title_bottom, content_top,
                             min_gap=MIN_TITLE_CONTENT_GAP,
                             max_gap=MAX_TITLE_CONTENT_GAP,
                             label="card"):
    """HARD GATE: the title-to-content gap is bounded both ways.
    Too close (< min_gap) crowds/touches; too far (> max_gap)
    strands content across a blank gap. Call with MEASURED ink
    geometry. Returns the gap."""
    gap = measure_title_content_gap(title_bottom, content_top)
    assert gap >= min_gap, (
        f"{label}: title-to-content gap = {gap:.0f}px is below the "
        f"{min_gap}px minimum — title and content are too close "
        f"(space content from the template: title block end + "
        f"TITLE_CONTENT_GAP={TITLE_CONTENT_GAP})")
    assert gap <= max_gap, (
        f"{label}: title-to-content gap = {gap:.0f}px exceeds "
        f"{max_gap}px — content stranded across a blank gap")
    return gap


def assert_box_padding(text_bbox, box_rect, min_pad=MIN_BOX_PAD,
                       label="text box"):
    """HARD GATE: text inside a box keeps at least min_pad of
    internal padding on ALL four sides (ink to box edge). The
    standard pad is BOX_PAD=14px. text_bbox / box_rect are
    (x0, y0, x1, y1). Returns the pads dict for gate evidence."""
    tx0, ty0, tx1, ty1 = (float(v) for v in text_bbox)
    bx0, by0, bx1, by1 = (float(v) for v in box_rect)
    pads = {"left": round(tx0 - bx0, 1), "top": round(ty0 - by0, 1),
            "right": round(bx1 - tx1, 1), "bottom": round(by1 - ty1, 1)}
    for side, val in pads.items():
        assert val >= min_pad, (
            f"{label}: text-to-edge padding ({side}) = {val:.0f}px is "
            f"below the {min_pad}px minimum (standard BOX_PAD="
            f"{BOX_PAD}px) — text sits too close to its box edge")
    return pads


def assert_stack_gap(upper_bottom, lower_top, min_gap=MIN_STACK_GAP,
                     label="stacked boxes"):
    """HARD GATE: stacked boxes keep at least min_gap between the
    upper box's bottom edge and the next box's top edge. Returns
    the measured gap."""
    gap = round(float(lower_top) - float(upper_bottom), 1)
    assert gap >= min_gap, (
        f"{label}: stacked-box gap = {gap:.0f}px is below the "
        f"{min_gap}px minimum — boxes are too close together")
    return gap


# --- single geometry standard ----------------------------------------------
# ONE geometry for every series and every element type, held in the
# STD_* constants below (1920-wide canvas): icon rows, root-cause
# quads, framework/mapping tables and source bars share it, and
# state variants (lit / greyed / active) differ ONLY in colour/alpha
# — NEVER in position. Builds consume these constants and the gates
# below, never their own geometry numbers; a build-time geometry
# gate fails on any drift from the standard.
STD_ROW_BOX_X = 92                 # icon-row box left edge
STD_ROW_BOX_RIGHT = 1828           # icon-row box right edge
STD_ROW_ICON_DX = (28, 112)        # icon ellipse offsets inside the box
STD_ROW_ICON_CENTRE_DX = 70        # icon centre offset (= slot centre)
STD_ROW_TEXT_DX = 148              # heading/body text offset in the box
STD_ROW_TEXT_X = STD_ROW_BOX_X + STD_ROW_TEXT_DX   # 240, absolute
STD_ROW_HEAD_DY = 14               # heading text y offset in the row
STD_ROW_BODY_DY = 56               # body text y offset in the row
STD_ROW_H = 104                    # icon-row height
STD_ROW_GAP = MIN_STACK_GAP        # 10 — stacked-row gap
STD_ROW_PITCH = STD_ROW_H + STD_ROW_GAP            # 114
STD_QUAD_GRID_Y = 310              # root-cause quad grid y-start
STD_QUAD_PITCH = 252               # quad row pitch (box 238 + 14 gap)
STD_QUAD_BOX_W, STD_QUAD_BOX_H = 848, 238
STD_QUAD_COL_DX = 888              # second quad column x offset
STD_QUAD_ICON_DX = (28, 112)       # same slot as the rows
STD_QUAD_ICON_CENTRE = (70, 72)    # (dx, dy) of the icon centre
STD_QUAD_HEAD_DX = 148             # same heading offset as the rows
STD_QUAD_HEAD_DY = 48
STD_QUAD_TEXT_X = (STD_ROW_TEXT_X,
                   STD_ROW_BOX_X + STD_QUAD_COL_DX + STD_QUAD_HEAD_DX)  # (240, 1128)
STD_FRAMEWORK_ROW_H = 104          # mapping/framework tables
STD_FRAMEWORK_PITCH = 114
STD_SOURCE_CHIP_X = 130            # source-bar chip left edge
STD_SOURCE_WIDEST_LABEL = "CONFIRMED + REPORTED"
STD_SOURCE_CHIP_SLOT = 491         # widest label at template font + padding; FIXED on every slide
STD_SOURCE_TEXT_X = 657            # 130 + 491 + 36 — source text starts here on EVERY slide


def assert_std_text_x(actual_x, expected_x, label="text"):
    """HARD GATE: one geometry everywhere. A text element drawn off
    its standard x fails the build on the spot — this stops a
    state-dependent offset (e.g. greyed rows shifted) from ever
    rendering. Returns the measured x."""
    assert round(float(actual_x), 1) == round(float(expected_x), 1), (
        f"{label}: text-start x = {actual_x} != standard "
        f"{expected_x} — one geometry everywhere; states may change "
        f"colour/alpha only, never position")
    return float(actual_x)


def check_text_x_standard(records, label="slide"):
    """HARD GATE: text-start x identical across all rows and states
    on a slide, and equal to the standard for that element kind.

    `records` is an iterable of (kind, state, actual_x, expected_x):
      kind     "row" | "quad" | "framework" | "source"
      state    free label of the reveal state ("active", "greyed",
               "lit", ...)
      expected the standard x for that element (STD_ROW_TEXT_X,
               STD_QUAD_TEXT_X[col], a fixed-columns table x, or
               STD_SOURCE_TEXT_X)
    Fails if any actual != its standard, or if one kind+column
    shows more than one distinct actual x across states. Returns
    evidence: per-kind sorted distinct xs and the record count."""
    recs = [(str(k), str(s), float(a), float(e)) for k, s, a, e in records]
    assert recs, f"{label}: no text-x records — geometry gate has no evidence"
    for kind, state, actual, expected in recs:
        assert round(actual, 1) == round(expected, 1), (
            f"{label}: {kind} text in state {state!r} starts at "
            f"x={actual:.0f}, standard is {expected:.0f} — one "
            f"geometry everywhere")
    kinds = {}
    for kind, state, actual, expected in recs:
        kinds.setdefault((kind, round(expected, 1)), set()).add(round(actual, 1))
    for key, xs in kinds.items():
        assert len(xs) == 1, (
            f"{label}: {key[0]} text (standard x={key[1]:.0f}) recorded "
            f"at multiple x positions across states: {sorted(xs)}")
    return {"label": label, "records": len(recs),
            "kinds": {f"{k[0]}@{k[1]:.0f}": sorted(v) for k, v in
                      sorted(kinds.items())},
            "states": sorted({s for _k, s, _a, _e in recs})}


GROUPED_ROW_PAD = 48  # px between grouped table-row spans


def _grouped_spans(draw, spans_spec, x, pad, inner_pad):
    """Grouped-span geometry: every span follows the previous span's
    actual end with `pad` px (never a pinned column). Returns
    (xs, spans, natural_box_right) — the right edge of a box shrunk
    to fit THIS row's own content."""
    spans = []
    cursor = x + inner_pad
    xs = []
    for text, fnt in spans_spec:
        w = draw.textlength(text, font=fnt)
        xs.append(int(round(cursor)))
        spans.append((cursor, cursor + w))
        cursor += w + pad
    return xs, spans, int(round(spans[-1][1] + pad))


def uniform_grouped_table(draw, rows_spec, x, row_height=None,
                          pad=GROUPED_ROW_PAD, inner_pad=44,
                          label="grouped table"):
    """UNIFORM grouped-table geometry — SUPERSEDED by the
    fixed-columns rule (fixed_columns_table below): mapping tables
    use fixed columns, the standard layout. Kept for reference;
    do not use for new mapping tables.
    (Original rule: all boxes in a table are ONE UNIFORM SIZE.) Within one table, every row box uses the
    SAME width and the SAME height — sized to the largest row's
    content in that table. Spans inside each row stay GROUPED (each
    span follows the previous span's actual end with `pad` px), so
    the span-to-span blank-gap gate (<= MAX_CARD_GAP) is unchanged;
    the shared box width is the widest row's natural grouped width,
    and the widest row's trailing gap must also be <= MAX_CARD_GAP.
    Shorter rows' trailing space inside the shared box is the
    uniformity allowance, recorded per row as trailing_gap_px.

    `rows_spec` is a list of rows, each an ordered list of
    (text, font) spans starting at the same `x`. Returns per-row
    layouts (xs, spans, shared box_right_x, span gaps,
    trailing_gap_px) plus the uniform dimensions
    (uniform_box_width_px, uniform_box_height_px) and the
    widest-row basis (widest_row_index, widest_row_basis) — record
    those in the package gate evidence."""
    assert rows_spec, "uniform_grouped_table: no rows"
    layouts = []
    for i, spans_spec in enumerate(rows_spec):
        xs, spans, natural_right = _grouped_spans(draw, spans_spec, x,
                                                  pad, inner_pad)
        layouts.append({"xs": xs, "spans": spans,
                        "natural_box_right_x": natural_right,
                        "row_index": i})
    widest = max(layouts, key=lambda r: r["natural_box_right_x"])
    uniform_right = widest["natural_box_right_x"]
    widest_trailing = round(uniform_right - widest["spans"][-1][1], 1)
    assert widest_trailing <= MAX_CARD_GAP, (
        f"{label}: uniform box pads {widest_trailing:.0f}px past the "
        f"widest row's content (max {MAX_CARD_GAP}px)")
    rows = []
    for lay in layouts:
        gaps = measure_row_gaps(lay["spans"])
        for key, val in gaps.items():
            assert val <= MAX_CARD_GAP, (
                f"{label} row {lay['row_index']}: blank gap {key} = "
                f"{val:.0f}px exceeds {MAX_CARD_GAP}px — spans must "
                f"stay grouped")
        rows.append({
            "xs": lay["xs"], "spans": lay["spans"],
            "box_right_x": uniform_right, "gaps": gaps,
            "trailing_gap_px": round(uniform_right - lay["spans"][-1][1], 1),
        })
    return {"rows": rows,
            "uniform_box_width_px": int(round(uniform_right - x)),
            "uniform_box_height_px": row_height,
            "uniform_box_right_x": uniform_right,
            "widest_row_index": widest["row_index"],
            "widest_row_basis": {
                "natural_box_right_x": widest["natural_box_right_x"],
                "content_end_x": round(widest["spans"][-1][1], 1),
                "trailing_gap_px": widest_trailing}}


FIXED_TABLE_BOX_WIDTH = 1736  # full-width table box at x=92 (92 -> 1828)
# FIXED mapping-table columns: offsets from the box left edge —
# (id_x, name_x, tactic_x). The SAME columns for every row of every
# mapping table. Shorter cells legitimately leave space inside their
# column: the blank-gap hard-fail does NOT apply inside mapping-table
# cells (it still applies to number cards and other layouts).
FIXED_TABLE_COLUMNS = (44, 344, 1300)


def fixed_columns_table(draw, rows_spec, x,
                        box_width=FIXED_TABLE_BOX_WIDTH,
                        columns=FIXED_TABLE_COLUMNS,
                        row_height=None, label="mapping table"):
    """FIXED-COLUMNS mapping-table geometry (the standard layout
    other channels use). Every row is drawn in the SAME fixed
    columns (span j starts at x+columns[j]) and every row box spans
    the full shared `box_width`. The blank-gap hard-fail does NOT
    apply inside table cells — fixed columns legitimately leave
    space in shorter cells. HARD GATE kept: each span's text must
    FIT inside its column (no overflow into the next column).
    `rows_spec` rows are ordered lists of exactly 3 (text, font)
    spans. Returns per-row {xs, spans, box_right_x,
    cell_trailing_px (evidence only, not gated)}, the shared
    box_width / box_right_x and the column offsets."""
    assert rows_spec, "fixed_columns_table: no rows"
    offs = list(columns)
    assert len(offs) == 3 and 0 < offs[0] < offs[1] < offs[2] < box_width
    col_rights = [x + offs[1], x + offs[2], x + box_width - 24]
    rows = []
    for i, spans_spec in enumerate(rows_spec):
        assert len(spans_spec) == 3, (
            f"{label} row {i}: fixed-columns rows need exactly 3 spans")
        xs = [x + o for o in offs]
        spans = []
        for j, ((text, fnt), sx) in enumerate(zip(spans_spec, xs)):
            w = draw.textlength(text, font=fnt)
            end = sx + w
            assert end <= col_rights[j], (
                f"{label} row {i} span {j} ({text!r}) overflows its "
                f"fixed column (ends {end:.0f} > {col_rights[j]}) — "
                f"shorten the text or use a smaller font")
            spans.append((float(sx), float(end)))
        rows.append({"xs": xs, "spans": spans,
                     "box_right_x": x + box_width,
                     "cell_trailing_px": [round(col_rights[j] - spans[j][1], 1)
                                          for j in range(3)]})
    return {"rows": rows, "box_width_px": box_width,
            "box_height_px": row_height, "box_right_x": x + box_width,
            "columns": tuple(offs),
            "basis": "fixed columns; blank-gap gate not applied "
                     "inside mapping-table cells"}


# --- figure rules: estimates, exact figures, text case -------------------
# Estimates display as "~" + NAMED currency + ABBREVIATED magnitude
# (K / M / B / T): "~US$100M", "~SG$2M", "~€40M", "~18K". NEVER
# combine "<" or ">" with "~" (the bound marker is redundant next to
# "~"), never show a full comma-grouped or written-out number for an
# estimate, and never a bare "$": dollar currencies are NAMED
# ("US$", "SG$", "A$" — not "$"); "€" / "£" are used as-is.
# Narration keeps the spoken full form ("fewer than eighteen
# thousand"); the format rule governs cards, captions and
# descriptions. EXACT figures are used exactly — full comma-grouped
# digits, no abbreviation, no rounding, no "~": abbreviation + "~"
# is for estimates ONLY.
_CURRENCY_TOKEN = _re.compile(r"(?:[A-Z]{1,3}\$|€|£|¥|₹)")
_MAGNITUDE_UNITS = ((1e12, "T"), (1e9, "B"), (1e6, "M"), (1e3, "K"))


def abbreviate_magnitude(value):
    """Abbreviate a magnitude with K / M / B / T:
    18000 -> "18K", 526000 -> "526K", 2000000 -> "2M",
    100000000 -> "100M", 1200000000 -> "1.2B". Values under 1000
    stay plain ("100", "16"). Rounding never strands a value at a
    unit boundary: 999500 -> "1M", not "1000K"."""
    v = float(value)
    units = _MAGNITUDE_UNITS
    for idx, (unit, suffix) in enumerate(units):
        if abs(v) >= unit:
            x = v / unit
            s = f"{x:.1f}" if x < 100 and x != int(x) else f"{x:.0f}"
            if float(s) >= 1000 and idx > 0:
                big_unit, big_suffix = units[idx - 1]
                xb = v / big_unit
                sb = f"{xb:.1f}" if xb < 100 and xb != int(xb) \
                    else f"{xb:.0f}"
                if "." in sb and float(sb) == int(float(sb)):
                    sb = str(int(float(sb)))
                return sb + big_suffix
            if "." in s and float(s) == int(float(s)):
                s = str(int(float(s)))  # "100.0" -> "100"
            return s + suffix
    return str(int(v)) if v == int(v) else str(v)


def format_estimate(value, currency=""):
    """Canonical estimate display: "~" + currency + abbreviated
    magnitude — "~US$100M", "~SG$2M", "~€40M", "~18K"."""
    if currency == "$":
        raise AssertionError(
            "bare '$' is not a currency — name it: US$, SG$, A$")
    return "~" + currency + abbreviate_magnitude(value)


def assert_estimate_display(display, currency=""):
    """Gate helper for figure strings. An estimate display MUST be
    "~" + currency + ABBREVIATED magnitude:
    - starts with "~";
    - NEVER combines "<" or ">" (or "+") with "~" — redundant;
    - NO full numbers: no comma-grouped digits ("18,000") and no
      plain magnitude >= 1000 without a K/M/B/T suffix;
    - currency, where applicable, is NAMED immediately after "~"
      ("~US$100M", "~SG$2M", "~€40M") — a bare "$" anywhere fails.
    Returns True or raises AssertionError."""
    assert display.startswith("~"), (
        f"estimate figure display {display!r} lacks '~'")
    assert "<" not in display and ">" not in display, (
        f"estimate display {display!r} combines '<'/'>' with '~' — "
        "redundant, banned")
    assert "+" not in display, (
        f"estimate display {display!r} carries '+' — estimates are "
        "'~' + abbreviated magnitude only")
    assert "," not in display, (
        f"estimate display {display!r} shows a full comma-grouped "
        "number — abbreviate with K/M/B/T")
    for i, ch in enumerate(display):
        if ch == "$":
            assert _re.search(r"[A-Z]{1,3}$", display[:i]), (
                f"estimate display {display!r} uses a bare '$' — name "
                "the currency: US$, SG$, A$")
    if currency:
        assert currency != "$", (
            "bare '$' is not a currency — name it: US$, SG$, A$")
        assert display.startswith("~" + currency), (
            f"estimate money display {display!r} must be '~' + currency "
            f"{currency!r} + abbreviated magnitude, e.g. '~{currency}100M'")
    rest = display[1:]
    mcur = _CURRENCY_TOKEN.match(rest)
    if mcur:
        rest = rest[mcur.end():]
    m = _re.fullmatch(r"(\d+(?:\.\d+)?)([KMBT]?)", rest)
    assert m, (
        f"estimate display {display!r}: magnitude {rest!r} is not an "
        "abbreviated number (digits + optional K/M/B/T)")
    assert not (float(m.group(1)) >= 1000 and not m.group(2)), (
        f"estimate display {display!r} shows a full number >= 1000 "
        "with no K/M/B/T suffix — abbreviate")
    return True


def assert_exact_display(display, value=None):
    """Gate helper for EXACT figures: when a source provides an
    exact number, it is used EXACTLY — full comma-grouped digits,
    no abbreviation, no rounding, no "~". If the numeric value is
    registered, the display must carry its full grouped form
    ("300,000" in "300,000 customers"). Returns True or raises."""
    assert "~" not in display, (
        f"exact figure display {display!r} carries '~' — exact "
        "figures are used exactly, no '~'")
    if value is not None:
        full = f"{float(value):,.0f}" if float(value) == int(float(value)) \
            else f"{float(value):,}"
        assert full in display, (
            f"exact figure display {display!r} does not show the "
            f"source's exact number {full} — no abbreviation or "
            "rounding for exact figures")
    return True


# --- text case ---------------------------------------------------------------
# Card text follows the title-case convention: every word is
# capitalised EXCEPT linking words (articles a/an/the, short
# prepositions of up to 3 letters — to/of/in/on/at/for — and
# conjunctions and/or/but), which stay lowercase; verbs are always
# capitalised, even short ones; both parts of a hyphenated word are
# capitalised; established acronyms and brand names keep their
# approved capitalisation. title_case() is the normaliser;
# check_box_text_case() is the gate — run it over every head/body
# string drawn inside a text box. Figure-led strings (a digit
# before the first letter) keep their authored case. Reveal phrases
# are timing-search strings, not box text, and are exempt.
LINKING_WORDS = frozenset({
    "a", "an", "the",
    "to", "of", "in", "on", "at", "for",
    "and", "or", "but",
})

_CASE_WORD_RE = _re.compile(r"[A-Za-z][A-Za-z'’]*")
_CASE_SENTENCE_END = ".!?:;"


def _figure_led(text):
    """True when a digit comes before the first letter — the string
    is a figure + label ("~16 hours later", "300,000 customers")
    and keeps its authored case."""
    first_alpha = next((i for i, c in enumerate(text) if c.isalpha()), None)
    first_digit = next((i for i, c in enumerate(text) if c.isdigit()), None)
    return first_digit is not None and \
        (first_alpha is None or first_digit < first_alpha)


def _title_case_word(word, capitalise):
    """Apply the rule to one hyphen-part: linking words stay
    lowercase (unless capitalise is forced — string/sentence
    start); every other word gets its first letter capitalised and
    the rest left exactly as authored, so established acronyms and
    mixed-case brand names keep their approved capitalisation."""
    if not capitalise and word.lower() in LINKING_WORDS:
        return word.lower()
    return word[0].upper() + word[1:]


def title_case(text):
    """Normalise a card-text string to the title-case convention:
    capitalise each word other than linking words; the first word
    of the string and of each sentence is always capitalised;
    verbs are always capitalised; both parts of a hyphenated word
    are capitalised. Rest-of-word case is left as authored.
    FIGURE-LED strings are exempt and returned unchanged."""
    if not text or _figure_led(text):
        return text
    out = []
    pos = 0
    seen_word = False
    cap_next = True  # first word of the string is always capitalised
    for m in _CASE_WORD_RE.finditer(text):
        gap = text[pos:m.start()]
        out.append(gap)
        if seen_word and any(c in _CASE_SENTENCE_END for c in gap):
            cap_next = True
        word = m.group(0)
        parts = word.split("-")
        out.append("-".join(
            _title_case_word(p, cap_next or i > 0) if p else p
            for i, p in enumerate(parts)))
        seen_word = True
        cap_next = False
        pos = m.end()
    out.append(text[pos:])
    return "".join(out)


def sentence_case(text):
    """Backwards-compatible alias: older build scripts call
    sentence_case(); the current rule is title_case(), so this
    delegates to it."""
    return title_case(text)


def _case_violations(text):
    """Return the list of words in `text` that break the
    capitalisation rule (used by check_box_text_case)."""
    bad = []
    cap_next = True
    pos = 0
    for m in _CASE_WORD_RE.finditer(text):
        gap = text[pos:m.start()]
        if cap_next is False and any(c in _CASE_SENTENCE_END for c in gap):
            cap_next = True
        word = m.group(0)
        for i, part in enumerate(word.split("-")):
            if not part:
                continue
            forced = cap_next or i > 0
            if not forced and part.lower() in LINKING_WORDS:
                if part != part.lower():
                    bad.append(part)
            elif part[0].islower() and not any(
                    c.isupper() for c in part[1:]):
                bad.append(part)
        cap_next = False
        pos = m.end()
    return bad


def check_box_text_case(texts, label="text box"):
    """Gate: every string drawn INSIDE a text box (row heads/bodies,
    quad bodies, number-card labels) must follow the capitalisation
    rule — each word capitalised other than linking words
    (LINKING_WORDS stay lowercase; verbs always capitalised;
    hyphenated parts both capitalised). A word with authored mixed
    case after its first letter (a brand form) is exempt from the
    first-letter rule. Figure-led strings are exempt. Raises
    AssertionError listing every offender. Reveal phrases are
    timing strings, not box text — do not pass them here."""
    bad = []
    for s in texts:
        if not s or _figure_led(s):
            continue
        if _case_violations(s):
            bad.append(s)
    assert not bad, (
        f"{label}: text violating the capitalisation rule "
        f"(capitalise each word other than linking words — "
        f"a/an/the, to/of/in/on/at/for, and/or/but stay lowercase): "
        f"{bad!r}")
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
    currency, dated, as_of} (exact figures may also carry "value").

    For every estimate figure: display must satisfy
    assert_estimate_display() ("~" + named currency + abbreviated
    K/M/B/T magnitude; "</>" never combined with "~"). The
    caption/description text is also scanned: any "~<", "<~", "~>",
    ">~" combination, a "~" next to a full comma-grouped number, a
    spaced estimate, or a full plain number after "~" fails. For
    every exact figure: assert_exact_display() (no "~"; the full
    grouped number when "value" is registered). For every dated
    figure: BOTH caption_text and vo_text must contain "reported
    as of" together with the figure's as_of date (adjacent — an
    optional day number may sit between "of" and the date;
    month abbreviations/full names normalised). Returns evidence
    rows; raises AssertionError on the first violation."""
    for _name, _text in (("caption/description", caption_text),
                         ("VO", vo_text)):
        assert not _re.search(r"~[<>]|[<>]~", _text), (
            f"{_name} combines '<'/'>' with '~' — redundant, banned")
    assert not _re.search(r"~\S{0,14}\d,\d", caption_text), (
        "caption/description shows an estimate as a full comma-grouped "
        "number — abbreviate with K/M/B/T")
    assert not _re.search(r"~\s+\d", caption_text), (
        "caption/description shows a SPACED estimate ('~ 18,000') — "
        "the display form is '~' + currency + abbreviated magnitude "
        "with no space")
    assert not _re.search(r"~\d{5,}", caption_text), (
        "caption/description shows an estimate as a full plain "
        "number ('~18000') — abbreviate with K/M/B/T")
    evidence = []
    cap = _norm_dates(caption_text)
    vo = _norm_dates(vo_text)
    for f in figures:
        assert isinstance(f, dict) and "label" in f and "display" in f, (
            f"figure registry entry malformed — every entry needs at "
            f"least 'label' and 'display' keys: {f!r}")
        row = {"label": f["label"], "display": f["display"],
               "estimate": bool(f.get("estimate")),
               "dated": bool(f.get("dated")), "as_of": f.get("as_of", "")}
        if "~" in f["display"]:
            assert "<" not in f["display"] and ">" not in f["display"], (
                f"figure {f['label']!r} display {f['display']!r} combines "
                "'<'/'>' with '~'")
        if f.get("estimate"):
            assert_estimate_display(f["display"], f.get("currency", ""))
            row["rule_a"] = "PASS"
        else:
            assert_exact_display(f["display"], f.get("value"))
            row["rule_a"] = "PASS (exact)"
        if f.get("dated"):
            needle_re = _re.compile(
                r"reported as of\s+(?:\d{1,2}(?:st|nd|rd|th)?\s+)?"
                + _re.escape(_norm_dates(f["as_of"])))
            assert needle_re.search(cap), (
                f"dated figure {f['label']!r}: caption lacks "
                f"'reported as of {f['as_of']}'")
            assert needle_re.search(vo), (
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
    interpolate only inside the containing sentence. When the
    segment audio was assembled with point pauses inserted, pass
    the per-boundary `gaps` (point_boundary_gaps) so sentence
    onsets include every inserted pause and each point still
    reveals exactly at its own first word."""
    sentences: tuple
    durations: tuple
    gap: float = 0.0  # inserted silence between sentence clips, if any
    gaps: tuple = ()  # per-boundary silence (len == n-1); point pauses

    @classmethod
    def from_measured(cls, sentences, durations, gap=0.0, gaps=()):
        assert len(sentences) == len(durations) and sentences
        assert all(d > 0 for d in durations)
        gaps = tuple(float(g) for g in gaps)
        if gaps:
            assert len(gaps) == len(sentences) - 1, (
                "gaps must have one entry per sentence boundary")
            assert all(g >= 0 for g in gaps), "gaps must be >= 0"
        return cls(tuple(sentences), tuple(float(d) for d in durations),
                   float(gap), gaps)

    @property
    def total(self):
        return (sum(self.durations)
                + self.gap * (len(self.durations) - 1)
                + sum(self.gaps))

    def _locate(self, phrase):
        needle = phrase.lower()
        for i, s in enumerate(self.sentences):
            j = s.lower().find(needle)
            if j >= 0:
                return i, (sum(self.durations[:i]) + self.gap * i
                           + sum(self.gaps[:i])), j
        raise AssertionError(f"reveal phrase not in narration: {phrase!r}")

    def reveal_time(self, phrase):
        i, start, j = self._locate(phrase)
        return start + self.durations[i] * (j / len(self.sentences[i]))

    def phrase_window(self, phrase):
        i, start, j = self._locate(phrase)
        s, d = self.sentences[i], self.durations[i]
        return (start + d * (j / len(s)),
                start + d * ((j + len(phrase)) / len(s)))


def point_start_indices(sentences, point_first_phrases):
    """Sentence indices at which each POINT after the first begins.

    `point_first_phrases` holds the opening words of points 2..N
    (the same phrases passed to reveal_time() for each point's
    first-word onset). Returns the sorted sentence index of each —
    the boundaries where a POINT_PAUSE_SECS pause is inserted in
    the segment audio and where point_boundary_gaps() places the
    matching timing gaps. The first point's start (sentence 0 in
    the usual layout) is never a boundary: no pause at a segment
    start."""
    starts = []
    for phrase in point_first_phrases:
        needle = phrase.lower()
        for i, s in enumerate(sentences):
            if needle in s.lower():
                assert i > 0, (
                    f"point phrase {phrase!r} is in sentence 0 — a point "
                    "boundary cannot be at the segment start")
                starts.append(i)
                break
        else:
            raise AssertionError(
                f"point phrase not in narration sentences: {phrase!r}")
    assert starts == sorted(set(starts)), (
        f"point start indices must be strictly increasing: {starts}")
    return starts


def point_boundary_gaps(n_sentences, point_starts, pause=POINT_PAUSE_SECS):
    """Per-boundary silence tuple for SentenceTiming: `pause` after
    the sentence just before each point start, 0.0 elsewhere.
    Length is n_sentences - 1 (gap k sits between sentences k, k+1).
    Pass the same gaps used when assembling the segment audio, so
    every measured onset after a boundary already includes the
    inserted pause and each point still reveals at its own first
    word."""
    gaps = [0.0] * max(n_sentences - 1, 0)
    for i in point_starts:
        assert 1 <= i <= n_sentences - 1, f"bad point start index {i}"
        gaps[i - 1] = float(pause)
    return tuple(gaps)


def frac(*args, **kwargs):
    """BANNED — proportional reveal timing.

    The old frac(text, phrase, dur) estimated when a phrase is
    spoken as dur * char_offset / len(section_text). TTS rate is
    not uniform across a section, so reveals drifted by seconds
    against the actual narration. Any build calling frac() — this
    stub, or a local copy in a build script — is defective by
    definition. Timing helpers must RAISE rather than silently
    fall back to an estimate.

    Use measured sentence timing instead:
        timing = SentenceTiming.from_measured(sentences, durations)
        at = timing.reveal_time(phrase)          # phrase start
        start, end = timing.phrase_window(phrase)
    """
    raise RuntimeError(
        "frac() proportional timing is BANNED: it estimates reveal "
        "times from character position over a whole section and "
        "drifts against the actual narration. Use measured sentence "
        "timing: SentenceTiming.from_measured(sentences, durations), "
        "then timing.reveal_time(phrase) / timing.phrase_window(phrase).")


# Patterns that mark proportional (frac-style) timing in a build
# script: a local frac() definition, any frac() call, and the
# proportional formula itself (duration * offset / len(text)).
_PROPORTIONAL_TIMING_PATTERNS = (
    (_re.compile(r"def\s+frac\s*\("), "local frac() definition"),
    (_re.compile(r"\bfrac\s*\("), "frac() call"),
    (_re.compile(r"\*\s*\(?\s*[A-Za-z_]\w*\s*/\s*len\s*\("),
     "proportional formula (offset / len(text))"),
)


def assert_no_proportional_timing(source=None):
    """Build-time guard: reject proportional (frac) reveal timing.

    Scans a build script's source for frac() definitions/calls and
    the offset/len(text) proportional formula, and raises
    AssertionError on any hit. `source` may be a file path or raw
    source text; when omitted, the nearest caller file outside this
    module is scanned automatically (assert_sorted_reveals calls it
    this way, so every build that runs the shared reveal gate is
    guarded without code changes). Comment-only lines are ignored.
    Returns True when the source is clean."""
    import inspect
    import pathlib
    if source is None:
        here = pathlib.Path(__file__).resolve()
        for frame in inspect.stack()[1:]:
            candidate = pathlib.Path(frame.filename)
            if candidate.suffix == ".py" and candidate.resolve() != here:
                source = candidate
                break
        if source is None:
            return True
    if isinstance(source, (str, _os.PathLike)) and _os.path.exists(str(source)):
        text = pathlib.Path(source).read_text(encoding="utf-8",
                                              errors="replace")
        origin = str(source)
    else:
        text = str(source)
        origin = "<source text>"
    hits = []
    for lineno, line in enumerate(text.splitlines(), 1):
        if line.lstrip().startswith("#"):
            continue
        for pattern, label in _PROPORTIONAL_TIMING_PATTERNS:
            if pattern.search(line):
                hits.append(f"{origin}:{lineno}: {label}: {line.strip()}")
    assert not hits, (
        "proportional timing (frac) is BANNED; measured "
        "SentenceTiming only. Hits:\n" + "\n".join(hits))
    return True

def assert_sorted_reveals(times, labels=None):
    # The shared reveal gate also rejects any build still using
    # proportional frac() timing.
    assert_no_proportional_timing()
    times = list(times)
    assert all(b >= a for a, b in zip(times, times[1:])), \
        f"reveal times out of order: {times} {labels or ''}"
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


# --- self-test ---------------------------------------------------------------
if __name__ == "__main__":
    # Fade-in Counter: final value at every instant, opacity 0
    # before the phrase, 1 at fade_end; never counts.
    _c = Counter(target=100_000_000.0, phrase_start=2.0, phrase_end=3.4,
                 estimate=True, currency="US$", money=True)
    _c.assert_sync()
    assert _c.display() == "~US$100M"
    assert _c.value() == 100_000_000.0 and _c.value(2.1) == 100_000_000.0
    assert _c.opacity(1.99) == 0.0 and _c.opacity(2.6) == 1.0
    assert _c.gate_evidence()["display_final"] == "~US$100M"
    # Figure gates: estimates abbreviated + named currency; exact
    # figures full digits; violations raise.
    assert format_estimate(526_000) == "~526K"
    assert format_estimate(18_000) == "~18K"
    assert_estimate_display("~US$100M", "US$")
    assert_exact_display("2,773 customers", 2773)
    for _bad in ("~<18,000", "~526,000", "~$100M", "~18000", "US$100M"):
        try:
            assert_estimate_display(_bad)
        except AssertionError:
            pass
        else:
            raise SystemExit(f"estimate gate accepted {_bad!r}")
    _ev = check_figures(
        [{"label": "affected", "display": "~18K", "estimate": True,
          "dated": True, "as_of": "Sep 2023"},
         {"label": "count", "display": "2,773", "estimate": False,
          "value": 2773}],
        "About ~18K affected, reported as of September 2023; 2,773 total.",
        "About eighteen thousand affected, reported as of September 2023.")
    assert len(_ev) == 2
    # Text-case gate.
    assert title_case("the update was signed and shipped to the vendor") == \
        "The Update Was Signed and Shipped to the Vendor"
    check_box_text_case(["Attackers Exploited the Flaw and Stole Data"])
    # Measured sentence timing only, with point-pause gaps; the
    # proportional helper raises instead of estimating.
    _st = SentenceTiming.from_measured(
        ["First point opens here.", "Second point follows now."],
        [2.0, 2.0], gaps=point_boundary_gaps(2, [1]))
    assert abs(_st.total - 4.6) < 1e-9
    assert _st.reveal_time("Second point") >= 2.6 - 1e-9
    try:
        frac("text", "phrase", 10.0)
    except RuntimeError:
        pass
    else:
        raise SystemExit("frac() did not raise")
    assert_no_proportional_timing(
        "timing = SentenceTiming.from_measured(sentences, durations)\n")
    # Geometry standard: state variants share one x.
    _geo = check_text_x_standard([
        ("row", "lit", STD_ROW_TEXT_X, STD_ROW_TEXT_X),
        ("row", "greyed", STD_ROW_TEXT_X, STD_ROW_TEXT_X),
        ("source", "lit", STD_SOURCE_TEXT_X, STD_SOURCE_TEXT_X)])
    assert _geo["records"] == 3
    # Spacing gates.
    assert assert_title_content_gap(100, 156) == 56.0
    assert assert_box_padding((106, 114, 500, 200), (92, 100, 600, 214))
    assert assert_stack_gap(200, 214) == 14.0
    assert assert_description("x" * 100) == 100
    _ae = aesthetic_review_evidence("segment 1", "PASS", "frame.png")
    assert _ae["aesthetic_verdict"] == "PASS"
    print("video_common self-test: ALL PASS")
