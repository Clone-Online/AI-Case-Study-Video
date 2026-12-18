# Case studies

Produce long-form, academic case-study videos on the user's
configured subject area, from a ranked backlog of real incidents:
fact-check each episode from primary/reliable sources, script and
narrate it, render designed slides with per-slide citations, verify,
and package it ready to publish. Optionally, keep a produce-ahead
queue: build episodes in ranked order when idle, hold them
unlisted/private, and release exactly one per day at a fixed time in
strict ranked order.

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
9. **Cadence and release rule** — produce-ahead buffer target (e.g.
   14 unlisted), production times that avoid other work, one release
   per day at a fixed time/timezone, strict ranked order (never skip
   ahead if the next rank is not ready — report the gap).
10. **Publishing** — optional and user-configured: platform, account,
    playlist/collection, visibility while queued (unlisted/private).
    If unset, this skill ends at verified file + package.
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
  counter/reveal is the climax. Counters land, and text pulses,
  exactly when narration speaks the number — not on arrival.
  Estimated figures shown with currency and "~" where applicable
  (see Figure rules below).
- **Visuals:** generated or properly licensed imagery/icons only
  (no copyrighted photos, logos, real people, or text baked into
  generated images); padded text boxes/icon badges; no blank side;
  slow zoom/pan (Ken Burns), sequential reveals synced to narration,
  crossfades. Merge related impact cards rather than splitting thin
  content. Disclaimer band on every slide.
- **Narration:** professional documentary/newscaster style, key
  points, not reading slides. Per-section clips; slide held for
  measured clip duration plus a short silent pause. Reject TTS clips
  whose reported voice ID differs from requested (silent
  substitution is a failed attempt).
- **Frame rate:** episodes encode at 30 fps and their vertical
  Shorts at 30 fps; the value is config-pinned at setup and
  verified with ffprobe in the gate below.
- **Package per episode:** fact-check pack (claims table, hedges,
  framework audit), script, video, thumbnail, and a package file
  with exact title, description (≤5,000 characters, counted and recorded in the package; chapters, references, disclaimer,
  sting attribution, hashtags), tags, and verification results.

## Produce-ahead queue (optional)

- Keep a queue state file: rank, incident, status
  (public/unlisted/produced/pending/flagged), title, video URL,
  publish date. Seed already-published episodes; rest pending in
  ranked order.
- Production runs at configured idle times, avoiding other scheduled
  work. Each run: if another build/upload is in flight, or the
  unlisted buffer is at target, skip quietly. Otherwise produce the
  next pending rank fully, verify, upload unlisted/private with
  thumbnail/collection/description if publishing is configured
  (duplicate-check by exact title first; never public from a
  production run), and record the queue.
- Thin-sourced rows get extra fact-checking; if an episode cannot
  meet the citation standard, flag it in the queue, move to the next
  rank for production, and report — do not lower the standard.
- Release run at the fixed daily time: flip only the next rank in
  strict order, one per day. If it is not ready, do not skip ahead;
  report the gap. An owner objection/hold seen before release
  counts and leaves the episode unlisted. Verify the public URL and
  title, record the queue, report title + link.
- Platform sign-in failure: stop that step and report plainly; no
  scheduler/platform fallback unless the user configured one.

## Verification gate (before queueing/releasing)

- ffprobe: resolution/fps/duration as configured (episodes and
  their vertical Shorts at 30 fps; e.g. 1920×1080, ~8–10 minutes).
- User-review gate: watch through the rendered video as a viewer via
  frames extracted at 1fps across EVERY segment (contact sheets per
  segment, actually inspected; one frame per section is not enough —
  it misses reveal-order glitches). Points must reveal in displayed
  order with no gap-then-fill, overlap, clipping, flicker or blank
  slide held too long; counters land/pulse when spoken; sources
  legible, claim chips, padding, disclaimer every slide;
  title/thumbnail/description read as a viewer. Any reveal timed to
  a narration phrase must assert the phrase exists in the narration
  text (never silently fall back to mid-segment timing), and reveal
  times must assert sorted order. Record the gate result in the
  episode package.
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

- **Counters count only during the spoken number phrase** (`Counter`):
  counting occupies the last min(phrase duration, 1.5s) of the phrase
  window, value <10% at phrase start, lands exactly at phrase end,
  pulse peaks at land; call `assert_sync()`. Never start counting at
  card appearance and never use front-loaded ease-out — that shows
  most of the figure before narration speaks it.
- **Reveal timing from sentence-level measured TTS** (`SentenceTiming`):
  synthesise per sentence, measure each clip with ffprobe, interpolate
  only inside the containing sentence. Whole-section character-position
  estimates drift seconds and are banned. Phrase-exists and
  sorted-reveal asserts stay mandatory.
- **Approved lockup only** (`draw_lockup`): render the lockup
  exclusively from the config-pinned parameters captured from the
  user's approved sample at setup; never redraw or re-derive it
  per build. The gate keeps the mechanic generic: the lockup is
  used as-is and hash/compared against the approved sample
  (checklist item 4).
- **Overlap assert**: `assert_no_overlap(boxes, padding=8,
  canvas=(W,H))` over every badge/chip/card/source-bar box before
  rendering.
- User-review gate addition: counter near-zero at phrase start and
  landed+pulsing at phrase end; lockup matches the approved sample.

## Mandatory viewer-evidence checklist

The 1fps contact sheet is necessary but not sufficient: it cannot see
sub-second audio sync, pulse landing, or flicker between frames, and a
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
2. Counter sync: `assert_sync()` per counter; package lists target,
   phrase, phrase start/end, fraction at phrase start (<10%) and at
   phrase end (landed, ~100%, pulse peaks at land); frames at phrase
   start and end inspected. Never count from card appearance; no
   front-loaded ease-out.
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
   hashtags, music attribution. Short-form cuts gated separately. On release day, also produce and publish one vertical short-form cut of the episode (vague hook, link to the full episode in its description, same disclaimer); the short is gated separately and is NEVER added to the case-studies playlist/collection, which holds full episodes only. A failed short does not block the episode release; retry it the next day. Corrections supersede the section they fix; dated fix appendices may narrate what changed but the canonical values live in exactly one place.
9. Sting/outro/pauses measured: sting intro-only, pause gaps silent,
   closing cue exact, call to action and spoken disclaimer verified
   (waveform correlation vs the fresh outro clip; never claim a
   transcription that was not done).
10. Brand pronunciation: spoken form from config used in narration
    scripts, display form on screen; grep recorded.
11. Package evidence table + verdict mandatory. Missing evidence or
    any FAIL stops delivery/upload/publish; publishing steps proceed
    only on a recorded PASS, and rebuilds are re-gated in full.

## Figure rules — estimates and dated figures

Two standing rules for every figure in an episode (counter, slide,
thumbnail, caption, narration). They exist because a catalogue audit
found estimate counters displayed bare and dated figures with no
as-of dating in caption or narration.

- **Estimates carry "~" + currency.** A figure that is an estimate
  per its source (assessed, modelled, "about/approximately",
  tallied-so-far, reported-but-unconfirmed) MUST display "~"
  immediately before it everywhere it is shown, and money estimates
  MUST carry their currency ("~US$100M", "~£1.9bn"). A bound marker
  does not replace "~" ("~>19,000", "~<1,500", "~200+"); the word
  "about/roughly" does not replace "~" either. Exact figures
  (court-recorded counts, audited amounts, exact sums) carry NO "~".
- **Dated figures carry "reported as of [date]" in caption AND
  narration.** Any figure tied to a reporting date (a tally as of a
  date, a quarter's results, a settlement/count announced on a date)
  must carry "reported as of [date]" next to it in BOTH the
  caption/description and the spoken narration (spoken form: full
  month name). Other datings ("announced on…", "(reported Dec
  2014)", "as reported in…") do not satisfy this rule.
- **Unsourced figures are excluded.** A figure with no identified
  source in the fact-check pack must not be shown, counted or
  narrated; it may enter the episode only once a source for it is
  cited. No source = no figure, however plausible it looks.
- **Enforcement.** Counters use `Counter(..., estimate=True,
  currency=...)` and render via `counter.display(t)`;
  `assert_sync()` fails an estimate counter lacking "~"/currency.
  Slide/thumbnail estimate strings pass
  `assert_estimate_display(display, currency)`. Register every
  figure (label, display, estimate?, currency, dated?, as-of) and
  run `check_figures(figures, caption_text, vo_text)` before
  rendering; any violation stops the build.
- **Gate evidence.** The package evidence table lists each figure:
  label | displayed as | estimate? | Rule A PASS/N-A | dated? |
  as-of in caption? | as-of in VO? | Rule B PASS/N-A — and for every
  counter the pulse PEAK timestamp vs the phrase-end timestamp:
  the pulse must PEAK exactly at phrase end, when the counter
  lands — an envelope that merely starts at land peaks ~0.46s
  late and is a FAIL (see `Counter.gate_evidence()`, which records
  `pulse_peak_timestamp` and `pulse_peak_equals_land`, and
  `assert_sync()`, which scans for the peak). No figure table =
  FAIL = do not deliver/upload/publish.

The two repo copies of this skill and of `scripts/video_common.py`'s case-study helpers must stay byte-identical in the sections they share; diff them at every sync.
