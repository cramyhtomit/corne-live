# Project context

## Why this exists

The owner wants a Windows equivalent of the idea of a keyboard overlay: a graphical reminder of the current layer assignments and real-time key highlights while working. ZSA Ghost/Keymapp inspires the functionality, not the visual design or proprietary assets.

## Confirmed hardware and requirements

- 46-key Corne split keyboard: three rows of six keys per half, two extra inner-column keys per half and three thumb keys per half. This corrects the initial 42-key estimate.
- Wireless connection through a 2.4 GHz USB receiver.
- Configured with Vial.
- Windows reports the receiver as W-CORNE (USB VID 55D4, PID 0461). Advertised HID collections include keyboard, mouse, consumer/system controls, and vendor-defined usage page FF60 / usage 0061 (the usual Vial Raw HID collection). Manufacturer, controller, firmware implementation and report contents remain unverified.
- A local Vial export is available. Its layout contains eight layers, each with a 4×12 array of mixed integer and string keycodes. The screenshots for layers 0–4 confirm the physical mapping, with unused positions (2,6) and (3,2) and additional keys at (3,0), (3,1), (0,6), (1,6). Columns 9–11 of matrix row 3 represent the outside right column. The supplied layer 6 and 7 images duplicate layer 4; layer 5 has no screenshot. All eight layers are available in the export.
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

Ordinary keyboard reports may not reveal momentary layer switches (MO), layer-tap (LT), toggle (TG), one-shot layer (OSL), macros, duplicate mappings or combos. A .vil file alone does not solve this. The receiver supports physical matrix telemetry through Vial. Direct firmware layer-state telemetry has not been established.

Never guess the layer and present it as fact. If the receiver exposes no suitable read-only runtime data, support manual layer selection and clearly labeled output-key highlighting instead of inaccurate synchronization. Firmware changes or deliberate layer-marker designs may be explored only with owner approval, after identifying the hardware and recovery procedure.

## Roadmap

- Phase 0: collect sanitized layout and identify receiver interfaces without writing to the device.
- Phase 1: render an original overlay using a synthetic fixture and import the actual 46-key .vil layout locally.
- Phase 2: opt-in live key highlighting scoped to the selected input device; handle ambiguity and clear state on disconnect.
- Phase 3: investigate read-only runtime layer/physical key telemetry; implement verified capabilities and honest fallback behavior.
- Phase 4: test on actual hardware, package the Windows executable and document usage and limitations.

## Acceptance criteria

The overlay should not steal focus or interfere with normal typing; it should display the imported layout accurately, highlight supported events promptly, indicate unavailable layer information honestly, and support exit/pause. No typed text is stored or transmitted.

## Layer synchronization investigation

Voyager Ghost receives explicit active-layer and physical key events from ZSA's Oryx firmware through its Raw HID protocol. Vial's standard VIA command set includes a switch-matrix state query, but upstream Vial firmware restricts that query to unlocked keyboards. It reports physical switches, so layer state would still need to be inferred from the keymap and timing. The W-CORNE advertises a suitable vendor HID collection. The owner confirmed that Vial Matrix Tester detects every tested physical key, including held layer switches. A read-only matrix reader and estimated layer resolver are implemented using matrix snapshots, the exported tapping term, momentary layer actions and toggles. The owner confirmed the Corne Live matrix mode works on the W-CORNE receiver, including layer switching. Current layers are estimates based on observed switch states. The owner also confirmed ordinary Windows keypress highlighting.

## References

- Voyager Ghost protocol: https://gitlab.com/tbulva/voyager-ghost/-/raw/main/README.md
- Vial firmware query implementation: https://github.com/vial-kb/vial-qmk/blob/vial/quantum/via.c
- Vial layers: https://get.vial.today/manual/layers.html
- QMK Raw HID: https://docs.qmk.fm/features/rawhid
- Windows Raw Input: https://learn.microsoft.com/en-us/windows/win32/inputdev/raw-input

## Current status

A PySide6 preview renders a synthetic 42-key layout, with manual layer selection, mouse-driven highlighting, adjustable opacity, pause and exit. Transparency resolution for the sample layers uses base-layer fallback. The application uses the existing Python 3.14 environment and uv. The verified 46-key matrix geometry is used when a local .vil file is supplied, with all layers selectable manually. Unknown numeric keycodes have hexadecimal labels, and original assignments are available in keycap tooltips. The demo can still run without a private export. The Windows Raw Input adapter enumerates attached keyboard interfaces, registers keyboard events only after explicit device selection, filters incoming headers by device handle, and reads matching keyboard reports. The overlay holds only current scan codes, maps supported output usages to uniquely matching assignments in the manually selected layer, and clears state on stop, pause, layer change and device removal. Reconnection requires selecting the device again. The native Windows preview and enumeration have been tested through Windows Python from WSL. The W-CORNE identity, physical key highlighting, and estimated layer switching are owner-validated. Direct firmware layer state and focus behavior still require verification.
