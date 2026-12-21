# Project context

## Why this exists

The owner wants a Windows equivalent of the idea of a keyboard overlay: a graphical reminder of the current layer assignments and real-time key highlights while working. ZSA Ghost/Keymapp inspires the functionality, not the visual design or proprietary assets.

## Confirmed hardware and requirements

- 42-key Corne split keyboard: three rows of six keys per half plus three thumb keys per half.
- Wireless connection through a 2.4 GHz USB receiver.
- Configured with Vial.
- Manufacturer/model, controller, firmware, USB VID/PID and report descriptors remain unknown.
- Owner will provide a .vil export and Vial screenshot later.
- Windows desktop application; goal is a standalone .exe with no administrator privileges, internet access or keystroke storage.

## Context language / glossary

- Physical key: a position in the keyboard matrix/layout, independent of its assigned keycode.
- Keycode: an action or output assigned to a physical key on a layer.
- Layer: a set of assignments; multiple layers can be active. Transparent assignments fall through to lower active layers.
- Vial export (.vil): a configuration snapshot, not a stream of runtime layer events.
- Windows Raw Input: operating-system input events, often with device identity, but generally emitted keycodes rather than every physical switch or firmware action.
- HIDAPI / Raw HID: candidate transport for device-specific communication; the receiver and firmware must expose a compatible protocol.
- Confirmed state: obtained from a verified runtime source. Inferred state: best-effort estimate. Unknown: insufficient evidence.

## Proposed architecture

1. Vial keymap import -> validated internal layout/layer model.
2. Input adapter -> normalized press/release or device-state events.
3. State resolver -> known pressed positions and active layer set, with explicit confidence.
4. PySide6 overlay -> split-key rendering, layer indicator, adjustable opacity and size, click-through option and tray controls.

Proposed language: Python, using typed functions and straightforward modules. Tooling: uv, pytest, PySide6, Windows Raw Input; HIDAPI only if supported. Package using PyInstaller after real Windows testing.

## Critical limitation

Ordinary keyboard reports may not reveal momentary layer switches (MO), layer-tap (LT), toggle (TG), one-shot layer (OSL), macros, duplicate mappings or combos. A .vil file alone does not solve this. Even if Vial can read the keymap, live layer-state or physical matrix telemetry is not established.

Never guess the layer and present it as fact. If the receiver exposes no suitable read-only runtime data, support manual layer selection and clearly labeled output-key highlighting instead of inaccurate synchronization. Firmware changes or deliberate layer-marker designs may be explored only with owner approval, after identifying the hardware and recovery procedure.

## Roadmap

- Phase 0: collect sanitized layout and identify receiver interfaces without writing to the device.
- Phase 1: render an original 42-key overlay using a fixture and import the actual .vil layout locally.
- Phase 2: opt-in live key highlighting scoped to the selected input device; handle ambiguity and clear state on disconnect.
- Phase 3: investigate read-only runtime layer/physical key telemetry; implement verified capabilities and honest fallback behavior.
- Phase 4: test on actual hardware, package the Windows executable and document usage and limitations.

## Acceptance criteria

The overlay should not steal focus or interfere with normal typing; it should display the imported layout accurately, highlight supported events promptly, indicate unavailable layer information honestly, and support exit/pause. No typed text is stored or transmitted.

## References

- Vial layers: https://get.vial.today/manual/layers.html
- QMK Raw HID: https://docs.qmk.fm/features/rawhid
- Windows Raw Input: https://learn.microsoft.com/en-us/windows/win32/inputdev/raw-input

## Current status

Documentation and repository initialization only. Hardware validation and application implementation are pending.
