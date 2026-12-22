# Case Study Video

Generic agent skill for producing long-form, academic case-study videos from a ranked backlog of real incidents — bring your own brand, subject area, colours and voice. Nothing about the subject is baked in: on first run the skill asks you to choose your subject area and any reference framework (frameworks are suggested dynamically from the subject you enter, for you to confirm, add to, or decline), and saves the answers to a config.

## Skill

- **case-studies** (`skills/case-studies/SKILL.md`) — fact-check each episode from primary/reliable sources, script and narrate it, render designed slides with per-slide citations and claim-type labels (confirmed / reported / analysis), timeline, framework mapping (using whichever framework you confirmed at setup — for example MITRE ATT&CK if that is the one you picked), root-cause analysis, lessons and discussion questions. Verify, then package title/description/chapters/references/thumbnail ready to publish.

## Review-gated production

Episodes are produced for USER REVIEW first, in strict ranked order. Only after the user clears an episode is its short version produced and the pair released — nothing is produced ahead beyond the pair awaiting review.

## Principles

- Every fact from a reliable source, cited in the video
- Confirmed vs reported vs analysis kept visibly separate; estimates labelled with source and date
- Vague hook titles — exact figures revealed in the episode, not spoiled up front
- Researched from cited sources — verify before acting

## Related

Daily news bulletins live in the companion news-video-skills repo.

MIT licensed.
