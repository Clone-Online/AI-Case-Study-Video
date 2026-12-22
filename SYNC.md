# Sync

This repo's `skills/case-studies/SKILL.md` and the shared sections of
`scripts/video_common.py` are mirrors of the same files in the
news-video-skills repo. Any edit to one copy is applied to the other
in the same change, and a diff of the shared sections is run before
either is pushed.

## Sync — 2026-12-22

Ported from the live pipeline's settled rules, in generalised form
(no brand/topic specifics, no upload/publish steps, no preset topic
or framework — first-run topic prompt + dynamic framework suggestion
unchanged):

- **Fade-in numbers (replaces counting/pulse):** `Counter` in
  `scripts/video_common.py` no longer counts and has no pulse —
  a number fades in as its final value over 0.6s from when its
  phrase begins to be spoken; `assert_sync()` checks fade
  timing/opacity only and `gate_evidence()` records fade-in /
  fade-complete timestamps. All skill/README text that taught
  counting or pulse-peak evidence rewritten to the fade-in rule
  (remaining mentions are prohibitions only).
- **Figure and text-case gates:** estimates are "~" + named
  currency + abbreviated K/M/B/T magnitude (never "</>" with "~",
  never a bare "$", never a full number); exact figures full
  digits, no "~"; dated figures carry "reported as of …" in
  caption and narration. Added `abbreviate_magnitude`,
  `format_estimate`, full `assert_estimate_display`,
  `assert_exact_display`, strengthened `check_figures`, plus the
  text-case gate (`title_case` / `check_box_text_case`: title case,
  linking words lowercase, verbs capitalised).
- **Short forms + acronym pronunciation:** organisations full name
  on first mention, short form afterwards; technical/domain terms
  use established short forms directly; acronyms written as
  conventionally pronounced (word-acronyms plain, initialisms
  dotted in narration where needed); if unsure, STOP and ask the
  user — never guess, coin, or spell out in full to be safe.
- **Framework/root-cause/lessons writing standard:** examine the
  case system step by step and state the general point each step
  implies — without signposting ("the general point/lesson is…")
  and without padding (no separate general sentence when the case
  text already covers it).
- **Point pauses:** ~0.6s between points within a segment (longer
  pause between segments), reveals still landing on first words via
  measured sentence timing (`POINT_PAUSE_SECS`,
  `point_boundary_gaps`, `SentenceTiming` per-boundary `gaps`).
- **Single geometry standard:** one geometry for all series and
  element types from shared `STD_*` constants; state variants
  differ only in colour/alpha, never position; build-time geometry
  gates (`assert_std_text_x`, `check_text_x_standard`) fail on
  drift. Spacing gates (`BOX_PAD`, title-content gap bounds,
  `MIN_STACK_GAP`) ported alongside.
- **Review-gated production flow:** episodes are produced for user
  review first; only after the user clears an episode is its short
  version produced and the pair released, in strict ranked order.
  All produce-ahead queue language replaced (including the README).
- **Measured sentence timing only:** proportional/character-position
  timing estimation is banned; the `frac()` helper raises and
  `assert_no_proportional_timing()` fails builds that use it.
- Also ported: `aesthetic_review_evidence()` (human-eye aesthetic
  review is a gate item) and `assert_description()`.
- Verified 2026-12-22: `python3 scripts/video_common.py` self-test
  passes in both repos; the shared sections of both copies of
  `scripts/video_common.py` are byte-identical, and the two
  `skills/case-studies/SKILL.md` copies are identical.

## Always excluded from this repo

- All uploading/publishing specifics: platform studio workflows,
  schedulers, visibility flips, collection management, duplicate
  handling, sign-in details. The case-studies skill describes a
  review-gated production/release workflow only in generic,
  user-configured terms.
- Brand names, channel names, account names/emails, personal names,
  private file paths, chat/delivery details.
- Any baked-in topic or framework: topics and frameworks enter only
  as user answers in the setup interview (frameworks via the dynamic
  suggestion step: infer options from the user's topic, user
  confirms/adds/declines).
- Copyrighted or licensed assets (sting audio, fonts, images) —
  document how users add their own licensed equivalents.
- Dated packages, logs, verification frames, generated media.
- Decision history/dates tied to any live channel — port the rule,
  not the anecdote (a neutral worked example is fine).

## Earlier sync

Last verified identical (except repo-specific helpers): 2026-12-18
(prompt review — the case-study helper functions
`Counter.gate_evidence()`, `assert_estimate_display()` and
`check_figures()` were ported into the news-video-skills copy of
`scripts/video_common.py`, and the shared guards sections of both
copies verified byte-identical; lockup rendering in both copies
takes its geometry exclusively from the config-pinned parameters
captured from the user's approved sample at setup).
