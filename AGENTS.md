# AGENTS.md

## Project mission

Build Corne Live, an original Windows visualization overlay for a 42-key wireless Corne configured through Vial. Read CONTEXT.md before making architectural decisions and update it when decisions or hardware findings change.

Use the below project as the reference especially with the UI.

https://www.reddit.com/r/zsaVoyager/comments/1xu9t8f/i_vibecoded_a_seethrough_ghost_overlay_of_my/

## Constraints

- Target Windows 10/11, normal user privileges and offline use.
- Do not flash, reset, reconfigure or write to the keyboard without explicit owner approval. Begin with read-only discovery.
- Capture events only from the explicitly selected keyboard/receiver where possible. Do not record text, retain keystroke history, transmit events, or add telemetry. Provide a visible pause/exit control.
- Never claim inferred layer state is confirmed. Do not invent hardware IDs or protocol support.
- Use an original visual style, not proprietary assets or interface copies.
- This repository is public. Do not commit private Vial exports, secrets, serial numbers or sensitive logs. Use sanitized synthetic fixtures.

## Implementation guidelines

- Proposed stack: Python 3.12+, uv, PySide6, Windows Raw Input, HIDAPI where verified, pytest, PyInstaller.
- Separate UI, keymap parsing, device adapters and state logic. Favor simple typed Python, dataclasses and explicit interfaces.
- Suggested layout: src/corne_live/{ui,keymap,devices,state}, tests/, docs/, pyproject.toml.
- Parse Vial exports defensively; retain unknown keycodes with fallback labels. Use matrix coordinates as physical identity. Resolve transparent keys through active lower layers where known.
- Preserve normal typing and window focus. Do not block or inject keys by default.
- Test parsing, layer resolution, mapping, repeats, disconnect/reconnect, unknown state and synthetic press/release events. Hardware tests require the actual device.
- Make incremental changes, run relevant tests and report untested Windows or hardware behavior honestly.

## Next task

Obtain a sanitized .vil export and Vial screenshot from the owner. Inspect the format and layout, then implement an independent preview with a synthetic 42-key fixture. Investigate receiver capabilities separately before attempting live layer synchronization.
