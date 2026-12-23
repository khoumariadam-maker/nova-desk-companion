# Recovery point
From the NOVA directory, `git show --stat nova-v1` identifies 136 tracked files at 621a76a. Branch v1 and tag nova-v1 point there. Work continues on v2/awakening. To recover without overwriting any files use `git worktree add --detach ../NOVA-V1-review nova-v1` into an unused directory. Ignored compiler caches are reproducible and excluded. No remote configured.

## Fresh pre-change run · 2026-12-20
- `python firmware/test/run.py` on g++ 16.2 passed all five groups including rollover, motion, BME compensation and 10 frames (Face 1108 B).
- `node tests/compare.cjs` matched 56 references and 50/50 transitions. `python tests/package.py` matched DRC input hashes, nine Gerbers, two drill terminators, 43 placements, drawings and 153 links.
- `python hardware/simulation/check.py` passed nine parts, 27 connections and binary checks. No runtime session.
- `python -u tests/ui.py` passed the ten expressions, interactions, galleries, all 24 layout checks, no resource or JS errors. [New capture](../1360x850.png) from `python tests/preview.py 1360x850`. [Original desktop](../1440x900.png) and [phone](../390x844.png).
- From firmware, `pio run -e nova -e wokwi -j 4` initially hit a denied platforms.lock in the user cache. Authorized build retry succeeded, 2/2 in 23.847 s. nova 20,820 static RAM / 303,077 application bytes. wokwi 20,748 / 315,505. No flashing or active device detection.
