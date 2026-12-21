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

## Compact overlay

The default window is a frameless, translucent, click-through keyboard-only overlay with a small manual or estimated layer label. Startup arguments specify size, mode, opacity, position, monitor, device and initial layer. In live modes the overlay fades to transparent after three seconds of idle time and restores its configured opacity on the next keypress. Holding a key keeps it visible; the countdown begins again after release. Key size is an integer percentage (50–100) of the original configuration preview. The default `--size=50` is half-size and `--size=100` restores the original dimensions. A tray menu provides pause, resume, starting-layer resynchronization and exit. Tray Exit explicitly ends the Qt event loop; Ctrl+C also exits, including from WSL via a parent-lifetime token watched by the Windows child. `--configure` retains the full interactive setup window. Updating a keymap in Vial requires a refreshed local export and application restart.

## Configuration file

`config.toml` in the repository root contains all persistent launch defaults. Create it from `config.example.toml` on a fresh clone. Edit the file and run `uv run main.py`; paths in the config are relative to its directory. The local file stays out of Git. All command-line arguments override the corresponding file values, including `--no-interactive` and `--no-configure`. An empty `keymap` uses the synthetic demo, an empty `device` selects the default W-CORNE in matrix mode, and `monitor = 0` selects the primary monitor. `fade_after` is the idle delay in seconds (0 disables fading) and `fade_duration` is the animation duration in milliseconds. WSL resolves configuration before forwarding launch options to native Windows, preventing duplicate configuration loading.

## Command-line arguments

Run from the repository root in Windows PowerShell or WSL. Live input uses native Windows Python. When invoked from WSL, `main.py` delegates to Windows `uv.exe`, translates file paths, forwards arguments, and uses the separate `%LOCALAPPDATA%/CorneLive/venv` environment. Both Windows and WSL need uv installed for WSL invocation; native Windows clones need only Windows uv.

```sh
uv run main.py [keymaps/layout.vil] [options]
```

| Argument | Accepted values | Default | Purpose |
| --- | --- | --- | --- |
| `keymap.vil` | Path to a local Vial export | Synthetic demo | Load the keyboard assignments |
| `--mode` | `preview`, `input`, `matrix` | `preview` | Static preview, Windows output-key detection, or physical matrix detection with estimated layer switching |
| `--device` | Keyboard number or USB `VID:PID` | `55D4:0461` in matrix mode | Select the receiver; required for input mode |
| `--size` | Integer `50`–`100` | `50` | Percentage of original key dimensions (29–58 pixels per key unit) |
| `--font-size` | Integer `50`–`100` | `80` | Key legend size as a percentage of maximum |
| `--opacity` | `0.1`–`1.0` | `0.85` | Set overall window opacity |
| `--position` | `top-left`, `top-center`, `top-right`, `center`, `bottom-left`, `bottom-center`, `bottom-right` | `bottom-center` | Anchor the overlay on the screen |
| `--monitor` | Display number from `--list-monitors` | Primary display | Choose the monitor for the overlay |
| `--list-monitors` | Flag | Off | List connected monitors and exit |
| `--layer` | Valid layer number in the keymap | `0` | Choose the manual or initial inferred layer |
| `--interactive`, `--no-interactive` | Flag | Off | Allow or disable mouse interaction with the overlay |
| `--configure`, `--no-configure` | Flag | Off | Open or disable the full configuration window |
| `--fade-after` | Nonnegative seconds | `3.0` | Idle delay before fading (0 disables fading) |
| `--fade-duration` | Nonnegative milliseconds | `250` | Duration of fade animation |
| `--light-show`, `--no-light-show` | Flag | Off | Enable or disable the color spectrum |
| `--config` | TOML path | `config.toml` | Use alternate defaults |
| `--no-config` | Flag | Off | Ignore the local config file |
| `--list-keyboards` | Flag | Off | List Windows keyboard interfaces and exit |
| `--help`, `-h` | Flag | Off | Show all arguments and exit |

Examples:

```sh
uv run main.py
uv run main.py --no-config
uv run main.py keymaps/layout.vil --mode matrix
uv run main.py keymaps/layout.vil --mode matrix --size=100 --opacity=0.7 --position=bottom-right
uv run main.py keymaps/layout.vil --mode input --device=55D4:0461 --layer=2
uv run main.py keymaps/layout.vil --configure
uv run main.py --list-keyboards
uv run main.py --list-monitors
uv run main.py keymaps/layout.vil --mode matrix --monitor=2 --position=bottom-center
uv run main.py --help
```

Matrix mode requires a local Vial export and one connected W-CORNE receiver. Close Vial before starting matrix polling. After changing Vial assignments, export the updated `.vil` file into `keymaps/` and restart Corne Live using that file.

## Overlay colors

The overlay uses translucent neutral keycaps with distinct colors for recognized modifiers, layer actions, navigation, media, numbers, editing actions and symbols. Transparent assignments inherited from lower layers appear dimmer. Live pressed positions brighten and glow in their assigned color. Light show mode uses a position-based color spectrum and retains bold key legends, current-key highlights and the layer confidence indicator. Toggle it in the tray menu or configuration window, or set `light_show = true` in the local configuration (CLI override `--light-show` or `--no-light-show`). Unknown keycodes retain their fallback labels. The `font_size` setting controls bold key legend size independently of overlay size, from 50 to 100 percent of the maximum (default 80). Long labels shrink further if necessary to fit.
