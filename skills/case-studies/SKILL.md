# Case studies

Produce long-form, academic case-study videos on the user's
configured subject area, from a ranked backlog of real incidents:
fact-check each episode from primary/reliable sources, script and
narrate it, render designed slides with per-slide citations, verify,
and package it for USER REVIEW. Production is review-gated: an
episode is produced for the user's review first, and only after the
user clears it is its short version produced and the pair released,
in strict ranked order. Nothing is produced ahead beyond the pair
awaiting review.

Nothing about the subject area is baked in: the user chooses it at
setup (see the interview below), together with any reference
framework, and both are saved to config.

## First run: setup interview (no config yet)

If `config.yaml` does not exist next to this skill (or in the user's
project directory), interview before doing anything else, offer
sensible defaults, and save answers to `config.yaml`. Never invent
brand, subject or framework answers. Ask for:

1. **Brand** — parent name, series/division label, exact
   capitalisation, and spoken pronunciation (phonetic respelling for
   narration/TTS if the written form would be misread). Display uses
   the written brand; narration scripts use the pronunciation form.
2. **Subject area / topic** — chosen by the user, never preset. The
   user names the field the case studies cover (for example, a user
   might choose "Cybersecurity" — that is their choice to
   make; record exactly what they answer). Also: international or
   region-focused scope; sectors/eras to include or exclude; any
   incident allowed only as a normal episode rather than a local
   angle.
3. **Reference framework — dynamic suggestion step.** There is NO
   preset framework list. After the user enters their subject area,
   infer which reference frameworks are commonly used for THAT
   subject and offer them as suggestions for the user to confirm,
   add to, or decline entirely. Example of the mechanism: a user who
   enters the subject "cybersecurity" would be offered options such
   as MITRE ATT&CK and the Cyber Kill Chain; a user who enters a
   different subject gets that subject's own relevant options,
   inferred the same way. Only frameworks the user confirms (or
   names themselves) are saved to config — name plus the framework
   publisher's authority URL.
4. **Backlog size and ranking** — how many candidates (e.g. 365 for
   a year of daily releases), ranked by source quality/availability,
   teaching value, audience hook, and uniqueness of lesson; penalise
   thin sourcing and sector/era clustering near the top. Each row:
   rank, incident, year, sector, vague one-line hook (no spoiler
   figure), primary source types to chase, lesson theme, score, and
   a thin-sources flag.
5. **Look** — background/accent/text colours, fonts. Sample-first:
   show stills/short sample for approval before the first full build
   and before any later design/audio change.
6. **Voice** — TTS provider/voice ID, speed, optional fallback.
   Report any fallback use the same day.
7. **Disclaimer wording** — research-based framing, not invalidating
   content because of how it was produced. Default on-screen:
   `RESEARCHED FROM CITED SOURCES • SUMMARISED BY AI — PLEASE VERIFY THE INFORMATION` (the 'summarised by AI' element is not optional: the framing is researched-from-sources, not invalidated-because-AI);
   spoken/caption equivalents set by the user.
8. **Sting** — licensed royalty-free sting path + attribution line,
   or none. Never a copyrighted broadcast theme.
9. **Cadence and review rule** — production times that avoid other
   work; episodes are produced one at a time (or one pair, if the
   user runs two series) for user review, in strict ranked order
   (never skip ahead if the next rank is not ready — report the
   gap). Release happens only after the user clears an episode.
10. **Release** — user-configured and generic: how a cleared episode
    and its short version are handed over or released is the user's
    own configured step. This skill itself contains no platform,
    account or publishing specifics; if unset, it ends at the
    verified review package.
11. **Output directory**, file slug, hashtags/tags conventions,
    outro call to action.

## Episode standard

- **Academic structure:** opening research/disclaimer card, vague
  hook, learning objectives, incident/discovery, reported/confirmed
  methodology, timeline, impact, root-cause analysis
  (people/process/technology/governance), lessons, discussion
  questions, conclusion. No episode number label on screen unless
  the user asks.
- **Every fact cited:** primary sources preferred (regulator/court/
  government reports, filings, official postmortems), reputable
  reporting otherwise. Per-slide source bar with a claim-type chip:
  Confirmed / Reported / Analysis. Attribution, payment, and damage
  figures that are not officially confirmed stay labelled reported
  or estimated, with source and as-of date. Unverifiable claims are
  hedged or removed — never presented as settled.
- **Framework / root-cause / lessons writing standard:** examine
  the case's system step by step AND state the general point each
  step implies — the framework mapping, the root-cause analysis and
  the lessons each carry both the case finding and the general point
  it implies for any organisation / any comparable system. Do this
  WITHOUT signposting: never announce "the general point/lesson
  is…" — write the general point as part of the analysis itself.
  And WITHOUT padding: if the general point is already covered by
  the case text, do not add a separate general sentence.
- **Frameworks:** the user's confirmed framework (item 3), only when
  verified against source reporting (see `verify-framework-codes`);
  never infer a code from an organisation, victim, or product name
  alone. Omit unverified lines; never write "unmapped" in public
  copy. Mapping is evidenced only: a code/phase is shown only when
  source reporting describes behaviour matching the framework
  publisher's entry for it (evidenced, framework-publisher-checked
  mapping in the style of a NIST framework mapping); if the user
  configured no framework at setup, no mapping lines appear at all.
- **Title/thumbnail hook:** vague and impactful; do not spoil the
  exact figure or key number in title/first card if an in-video
  number reveal is the climax. Numbers fade in as their final value
  exactly when narration begins speaking the number — not on
  arrival; they never count and never pulse. Estimated figures
  shown per the Figure rules below.
- **Visuals:** generated or properly licensed imagery/icons only
  (no copyrighted photos, logos, real people, or text baked into
  generated images); padded text boxes/icon badges; no blank side;
  framework/mapping tables use FIXED COLUMNS — the standard
  layout other channels use: every row's spans sit in the same
  fixed columns and every row box spans the full shared table
  width (`fixed_columns_table` in scripts/video_common.py);
  record the box width + column offsets as gate evidence. Fixed
  columns legitimately leave space inside shorter cells, so the
  blank-gap hard-fail does NOT apply inside mapping-table cells
  (it still applies to number cards and other layouts); the gated
  check inside a table is column fit — no span may overflow its
  fixed column;
  slow zoom/pan (Ken Burns), sequential reveals synced to narration,
  crossfades. Merge related impact cards rather than splitting thin
  content. Disclaimer band on every slide.
- **Narration:** professional documentary/newscaster style, key
  points, not reading slides. Per-section clips; slide held for
  measured clip duration plus a short silent pause. Within a
  segment, a ~0.6s pause sits between POINTS (see Point pauses in
  the template guards below). Reject TTS clips
  whose reported voice ID differs from requested (silent
  substitution is a failed attempt).
- **Frame rate:** episodes encode at 30 fps and their vertical
  Shorts at 30 fps; the value is config-pinned at setup and
  verified with ffprobe in the gate below.
- **Package per episode:** fact-check pack (claims table, hedges,
  framework audit), script, video, thumbnail, and a package file
  with exact title, description (≤5,000 characters, counted and recorded in the package; chapters, references, disclaimer,
  sting attribution, hashtags), tags, and verification results.

## Review-gated production flow

- Keep a backlog/queue state file: rank, incident, status
  (pending / in production / awaiting review / cleared / released /
  flagged), title. Seed already-released episodes; the rest stay
  pending in ranked order.
- Produce the next pending rank fully, verify it, and present it to
  the user for REVIEW. Report every generated episode to the user
  as it lands. Then STOP: no short version, no release, and no
  further episode is produced until the user clears this one.
- Only after the user clears an episode: produce its short version,
  gate the short separately, and release the pair (episode + short)
  in strict ranked order, by whatever user-configured handover the
  user set at setup. Only then is the next rank produced.
- A material update to a cleared episode returns it for
  re-clearance before release; a material update to a released
  episode is noted in its package/description per the user's
  configured convention.
- Thin-sourced rows get extra fact-checking; if an episode cannot
  meet the citation standard, flag it, report it, and do not lower
  the standard — production of the next rank still waits for the
  user's direction under the review gate.
- An owner objection/hold at any point leaves the episode
  unreleased. If a step needs the user (e.g. a sign-in only they
  can complete), stop that step and report plainly; no fallback
  route unless the user configured one.

## Verification gate (before presenting for review)

- ffprobe: resolution/fps/duration as configured (episodes and
  their vertical Shorts at 30 fps; e.g. 1920×1080, ~8–10 minutes).
- User-review gate: watch through the rendered video as a viewer via
  frames extracted at 1fps across EVERY segment (contact sheets per
  segment, actually inspected; one frame per section is not enough —
  it misses reveal-order glitches). Points must reveal in displayed
  order with no gap-then-fill, overlap, clipping, flicker or blank
  slide held too long; numbers fade in (final value) when spoken; sources
  legible, claim chips, padding, disclaimer every slide;
  title/thumbnail/description read as a viewer. Any reveal timed to
  a narration phrase must assert the phrase exists in the narration
  text (never silently fall back to mid-segment timing), and reveal
  times must assert sorted order. Record the gate result in the
  episode package.
- Human-eye aesthetic review: watch the finished episode as a
  viewer and judge how it LOOKS, per segment. Anything cluttered,
  messy or ugly (crowded layout, unbalanced spacing, clashing
  elements, hard to look at) is a gate FAIL even when every measured
  check passes. Record per-segment aesthetic verdicts with frame
  evidence (`aesthetic_review_evidence()`); a FAIL verdict fails
  the build.
- Silent pauses between sections at/below −50 dBFS.
- Sting low under opening only; attribution in description.
- Outro call to action actually spoken: waveform correlation
  against that build's fresh outro clip (threshold 0.9, small lag
  search) plus speech presence. Never claim transcription that was
  not done.
- Title/hook contains no spoiled exact figure; estimates hedged;
  framework codes verified; no "unmapped" in public copy.

Thresholds/helpers: `scripts/video_common.py`.

## Template timing, lockup and overlap guards

Use `scripts/video_common.py`; do not re-implement these per build.

- **Numbers fade in as their final value** (`Counter`): counting
  animations and emphasis flashes are BANNED — never count, never
  pulse. A number appears exactly like every other reveal: the FINAL
  value fades in over `FADE_SECS` (0.6s) starting when the number
  phrase begins to be spoken (measured sentence timing), opacity 0
  before, 1 at fade end; call `assert_sync()`, which checks fade
  timing/opacity only. Never show a number before its phrase is
  spoken.
- **Reveal timing from sentence-level measured TTS** (`SentenceTiming`):
  synthesise per sentence, measure each clip with ffprobe, interpolate
  only inside the containing sentence. Whole-section character-position
  (proportional) estimates drift seconds and are banned: the
  proportional timing helper raises instead of estimating, and
  `assert_no_proportional_timing()` fails any build that defines or
  calls one under any name — timing helpers must raise rather than
  silently fall back. Phrase-exists and sorted-reveal asserts stay
  mandatory.
- **Point pauses:** within a segment, insert ~0.6s of silence at
  each POINT boundary — where a new point's first sentence begins —
  and nowhere else: not between ordinary sentences inside a point,
  and not at segment starts/ends (the longer inter-segment pause is
  unchanged). Assemble the segment audio with the pauses inserted
  and build the sentence timing with the SAME per-boundary gaps
  (`point_boundary_gaps` / `SentenceTiming(..., gaps=...)`), so
  every measured onset after a boundary already includes the pause
  and each point still reveals at its own first word.
- **Approved lockup only** (`draw_lockup`): render the lockup
  exclusively from the config-pinned parameters captured from the
  user's approved sample at setup; never redraw or re-derive it
  per build. The gate keeps the mechanic generic: the lockup is
  used as-is and hash/compared against the approved sample
  (checklist item 4).
- **Overlap assert**: `assert_no_overlap(boxes, padding=8,
  canvas=(W,H))` over every badge/chip/card/source-bar box before
  rendering.
- **Spacing gates**: box padding, title-to-content gap and stacked-box
  gap come only from the shared spacing constants
  (`BOX_PAD`/`MIN_BOX_PAD`, `TITLE_CONTENT_GAP` bounds,
  `MIN_STACK_GAP`) and their asserts — builds never invent their own
  spacing values.
- User-review gate addition: number invisible before its phrase
  starts, final value fading in from phrase start and fully visible
  at fade end; lockup matches the approved sample.

## Mandatory viewer-evidence checklist

The 1fps contact sheet is necessary but not sufficient: it cannot see
sub-second audio sync, number fade timing, or flicker between frames, and a
bare "gate passed" note proves nothing. Every item is pass/fail with
evidence recorded in the package (item | PASS/FAIL/N-A+reason |
timestamps, frame files, measured values, hashes). No evidence =
FAIL. Any FAIL = do not deliver/upload/publish until fixed,
re-rendered and re-gated in full.

1. Audio-sync source: sentence-level measured TTS only (interpolation
   inside the containing sentence); whole-section character-position
   timing estimates banned (grep the build script for `frac(` and any character-proportion timing helper: zero hits recorded; a timing helper that estimates a phrase position from character counts within a section is banned under any name);
   phrase-exists and sorted-reveal asserts recorded, no silent
   mid-section fallback.
2. Number fade sync: `assert_sync()` per number; package lists
   target, phrase, phrase start/end, fade-in timestamp, fade-complete
   timestamp (phrase start + 0.6s), opacity before the phrase (0) and
   at fade complete (1), and the final displayed value; frames at
   phrase start and fade end inspected. Numbers never count and
   never pulse — the final value fades in like every other reveal.
3. Reveal instants: frames at every reveal instant (±0.1s) plus
   phrase start/end — absent before, present after, narration order,
   no gap-then-fill — on top of 1fps contact sheets per section.
4. Lockup: approved file/hash compare, never redraw. Render only via
   the shared helper from config-pinned approved parameters; record
   helper hash; verify the approved sample file's sha256 before
   building; compare rendered title/outro/mini lockup crops against
   the approved sample per placement and record the result.
5. Overlap/clipping: `assert_no_overlap(boxes, padding=8,
   canvas=(W,H))` over every badge/chip/card/source-bar/header/
   footer/disclaimer box on every card/slide before rendering, output recorded in the package;
   content-bottom and text-fit asserted, never silently dropped;
   densest-card frames inspected.
6. Source/disclaimer legibility at full resolution and phone-size
   downscale, over any background imagery at zoom start/middle/end;
   background contains no text/logos/people or fallback recorded.
7. Reveal order, blank holds and flicker checked across 1fps and
   reveal-instant frames; hooks complete, no mid-sentence truncation.
8. Thumbnail/title/description/caption read exactly as published, as
   a viewer: title length/case, vague hook (no spoiled figure),
   thumbnail legible at small size or failure recorded, caption
   structure, sources, chapters matching measured durations,
   hashtags, music attribution. Short-form cuts gated separately. Only after the user clears an episode is one vertical short-form cut of it produced (vague hook, link to the full episode in its description, same disclaimer); the short is gated separately and is NEVER added to the case-studies collection, which holds full episodes only. Corrections supersede the section they fix; dated fix appendices may narrate what changed but the canonical values live in exactly one place.
9. Sting/outro/pauses measured: sting intro-only, pause gaps silent,
   closing cue exact, call to action and spoken disclaimer verified
   (waveform correlation vs the fresh outro clip; never claim a
   transcription that was not done).
10. Brand pronunciation: spoken form from config used in narration
    scripts, display form on screen; grep recorded.
11. Package evidence table + verdict mandatory. Missing evidence or
    any FAIL stops delivery/release; release steps proceed only on
    a recorded PASS, and rebuilds are re-gated in full.
12. Human-eye aesthetic review: per-segment verdicts with frame
    evidence recorded (`aesthetic_review_evidence()`); any segment
    that looks cluttered, messy or ugly FAILS, even when every
    measured check passes.

## Short forms and acronym pronunciation

Applies to narration scripts, card text, titles and captions/
descriptions.

- **Short forms:** use established short forms for well-known terms
  instead of spelling them out in full. Organisations: full name on
  first mention, short form afterwards. Technical/domain terms: use
  the established short form directly, from the first mention. Do
  not coin new abbreviations.
- **Pronunciation:** write every acronym as it is conventionally
  pronounced. If standard professional usage pronounces it as a
  word, write it plain so the voice reads it as a word. If it is
  pronounced letter by letter, it is an initialism — write it in
  dotted form in narration where the voice needs it. This applies
  to ANY acronym, judged by conventional pronunciation, not by
  whether it appears on a list.
- **IF UNSURE** how an acronym is pronounced, whether a short form
  is established, or which convention applies: **STOP and ask the
  user.** Never guess, never coin a short form, and never fall back
  to spelling a term out in full just to be safe.
## Single geometry standard

One geometry for every series and every element type, held only in
the shared `STD_*` constants in `scripts/video_common.py`: icon
rows, root-cause quads, framework/mapping tables and source bars
share it. State variants (lit / greyed / active) differ ONLY in
colour/alpha — never in position. Builds consume the shared
constants and run the geometry gates (`assert_std_text_x`,
`check_text_x_standard`); a build whose recorded positions drift
from the standard FAILS. Never maintain a divergent variant of an
element for one series or element type — make the element standard,
and if unsure which geometry is the standard, ask the user.

## Figure rules — estimates, exact and dated figures

Standing rules for every figure in an episode (number display,
slide, thumbnail, caption, narration). They exist because an audit
found estimate figures displayed bare and dated figures with no
as-of dating in caption or narration.

- **Estimates = "~" + named currency + abbreviated magnitude.** A
  figure that is an estimate per its source (assessed, modelled,
  "about/approximately", tallied-so-far, reported-but-unconfirmed)
  MUST display as "~" + currency + ABBREVIATED magnitude (K/M/B/T):
  "~US$100M", "~SG$2M", "~€40M", "~18K". NEVER combine "<" or ">"
  with "~" ("~<18,000" is banned — the bound marker is redundant
  next to "~"); never show a full comma-grouped or written-out
  number for an estimate ("~526,000" is banned — abbreviate it);
  never a bare "$" — dollar currencies are NAMED ("US$", "SG$",
  "A$"); "€"/"£" are used as-is. The word "about/roughly" does not
  replace "~" either. Narration keeps the spoken full form; the
  format rule governs cards, captions and descriptions.
- **Exact figures are used exactly.** When a source provides an
  EXACT number, display it exactly — full comma-grouped digits, no
  abbreviation, no rounding, no "~". Abbreviation + "~" is for
  estimates ONLY.
- **Dated figures carry "reported as of [date]" in caption AND
  narration.** Any figure tied to a reporting date (a tally as of a
  date, a quarter's results, a settlement/count announced on a date)
  must carry "reported as of [date]" next to it in BOTH the
  caption/description and the spoken narration (spoken form: full
  month name). Other datings ("announced on…", "(reported Dec
  2014)", "as reported in…") do not satisfy this rule.
- **Unsourced figures are excluded.** A figure with no identified
  source in the fact-check pack must not be shown or narrated; it
  may enter the episode only once a source for it is cited. No
  source = no figure, however plausible it looks.
- **Text case.** All card text follows the title-case convention:
  capitalise each word except linking words (articles a/an/the,
  short prepositions of up to 3 letters — to/of/in/on/at/for — and
  conjunctions and/or/but), which stay lowercase; verbs are always
  capitalised, even short ones; both parts of a hyphenated word are
  capitalised; established acronyms and brand names keep their
  approved capitalisation. Normalise with `title_case()` and gate
  every text-box string with `check_box_text_case()`.
- **Enforcement.** Number displays use `Counter(..., estimate=True,
  currency=...)` and render via `counter.display()` — the final
  value, faded in (see the timing guards above; numbers never
  count). `assert_sync()` fails an estimate display violating the
  format. Slide/thumbnail estimate strings pass
  `assert_estimate_display(display, currency)`; exact strings pass
  `assert_exact_display(display, value)`. Register every figure
  (label, display, estimate?, currency, dated?, as-of, and the
  source value for exact figures) IN THE SAME compliant form it is
  displayed, and run `check_figures(figures, caption_text,
  vo_text)` before rendering; any violation stops the build.
- **Gate evidence.** The package evidence table lists each figure:
  label | displayed as | estimate? | Rule A PASS/N-A | dated? |
  as-of in caption? | as-of in VO? | Rule B PASS/N-A — and for every
  number display the fade-in timestamp and fade-complete timestamp
  vs the number-phrase timing (see `Counter.gate_evidence()`, which
  records `fade_in_timestamp` and `fade_complete_timestamp`).
  No figure table = FAIL = do not deliver.

The two repo copies of this skill and of `scripts/video_common.py`'s shared sections must stay identical in the sections they share; diff them at every sync.
