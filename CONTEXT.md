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

## Architecture

| Component | Responsibility |
| --- | --- |
| `main.py`, `config.py`, `ui/options.py` | Resolve startup configuration, validate supported values and construct overlay options |
| `keymap/` | Import Vial assignments, validate the physical matrix, resolve transparent keys and provide fallback labels |
| `devices/windows.py` | Enumerate Windows keyboard interfaces and capture reports from the selected device |
| `devices/vial_matrix.py` | Query W-CORNE unlock status and physical switch state through verified read-only HID commands |
| `state/keypress.py`, `state/layers.py` | Match output codes to positions and estimate active layers from physical switch transitions |
| `state/double_tap.py` | Detect short, isolated double-tap shortcuts from selected-device reports |
| `ui/preview.py`, `ui/key_colors.py` | Render split-key geometry, labels, colors, highlights, configuration controls and the tray |
| `ui/runtime_config.py` | Read explicit terminal commands and apply live settings on the Qt thread |
| `ui/idle_fade.py` | Manage normal opacity, typing cooldown and idle fade without hiding the input window |
| `wsl.py` | Translate paths and forward resolved arguments to a native Windows uv environment |

The project uses Python 3.14+, uv, PySide6, Windows Raw Input, HIDAPI and pytest. Standalone packaging with PyInstaller is planned after further Windows testing.

## Critical limitation

Ordinary keyboard reports may not reveal momentary layer switches (MO), layer-tap (LT), toggle (TG), one-shot layer (OSL), macros, duplicate mappings or combos. A .vil file alone does not solve this. The receiver supports physical matrix telemetry through Vial. Direct firmware layer-state telemetry has not been established.

Never guess the layer and present it as fact. If the receiver exposes no suitable read-only runtime data, support manual layer selection and clearly labeled output-key highlighting instead of inaccurate synchronization. Firmware changes or deliberate layer-marker designs may be explored only with owner approval, after identifying the hardware and recovery procedure.

## Roadmap

- Completed initial layout discovery, physical mapping and the synthetic 42-key preview.
- Implemented local 46-key Vial imports, opt-in Windows Raw Input, read-only W-CORNE matrix polling and estimated layer switching.
- Implemented the compact overlay, persistent settings, color-coded keycaps, Light Show, adjustable legend size and dynamic opacity.
- Remaining work includes testing additional layouts and receivers, improving layer inference for complex actions, verifying Windows focus and reconnection behavior, and packaging a standalone Windows executable.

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

### Input and keymaps

- The built-in synthetic 42-key layout supports a preview without hardware. The verified 46-key physical geometry is used for local Vial exports, with all imported layers selectable.
- Raw Input captures events only after explicit device selection and filters incoming reports by device handle. It maps supported output usages to a unique assignment on the manually selected layer.
- Matrix mode uses the verified W-CORNE receiver with the current export. Physical switch highlights are available, including held layer switches. Active layers are estimated from matrix transitions, tapping term, momentary layer actions and toggles.
- Unknown numeric keycodes display hexadecimal fallback labels. Transparent keys resolve through known active layers, and keycap tooltips expose resolved assignments.
- Current pressed state is held in memory and cleared on stop, pause, layer resynchronization and disconnect. Reconnection requires refreshing and selecting the receiver again or restarting the application.

### Device discovery

`uv run main.py --list-devices` lists detected Windows keyboard interfaces, their numbered selectors and USB VID:PID when available. `--list-keyboards` is an equivalent alias. Device listing works through the native Windows launcher when invoked from WSL, ignores local launch defaults and exits without starting live capture. An empty result displays a clear message.

The latest owner-environment check detected five Windows keyboard interfaces and identified the W-CORNE receiver as Keyboard 5 (USB 55D4:0461). Interface numbers depend on the current device enumeration and may change when devices are connected or disconnected. Use the stable USB VID:PID when it uniquely identifies the receiver.

### Compact overlay and controls

The compact overlay is frameless, translucent, always on top and click-through, with a small layer indicator that identifies manual or estimated state. Key size ranges from 50–100 percent of the original dimensions. The overlay can be anchored to a selected monitor and screen position. Select `--configure` for the full interactive setup window, including manual layer selection, device controls, an opacity slider and pause.

The compact overlay always passes mouse clicks through to the underlying application. Legacy `interactive` configuration and command-line flags are accepted and ignored.

During native Windows troubleshooting, the overlay had valid bounds on the primary display and its topmost style was set, but ordinary application windows preceded it in the Windows stacking order. The owner observed the overlay disappearing even while holding a key, particularly when switching frequently between applications such as Outlook. Restoring its native topmost position succeeded without changing the foreground window. The compact overlay now reasserts its topmost position without activation at startup, after monitor movement, on the first keypress after release, when a foreground-window change is detected (checked every 250 milliseconds), and during the periodic status check while its opacity is nonzero. Synthetic Windows tests verified restoration on both connected displays while preserving focus, click-through, window geometry and the existing native window handle, including twelve simulated foreground changes. The owner's live receiver behavior after the change still requires confirmation. See [Windows overlay visibility troubleshooting](docs/overlay-visibility.md) for the incident record and repeatable diagnostic procedure.

The compact overlay cycles monitors on two short taps of `monitor_switch_key` (default `KC_LALT`). Each tap must be released within 250 ms, with at most 400 ms between releases and no other key held or pressed between taps. Matrix mode recognizes direct basic key assignments on the estimated active layer, while input mode recognizes matching output scan codes. Monitor movement retains the configured anchor and non-activating window flags. The shortcut uses only the selected device's existing capture. Empty disables it. Windows and receiver behavior still require hardware verification.

The tray provides pause, resume, starting-layer resynchronization, Light Show and exit. Tray Exit ends the Qt event loop. Ctrl+C also exits, including from WSL via the parent-lifetime token watched by the Windows child.

### Colors and typography

Standard mode uses translucent neutral keycaps and distinct colors for recognized modifiers, layer switches, navigation, media, numbers, editing and symbols. Inherited transparent assignments appear dimmer on upper layers. Pressed keys brighten and glow until released.

Light Show switches the keyboard to a position-based rainbow color spectrum while retaining key legends, pressed highlights and the layer confidence indicator. It can be toggled in the tray or configuration window, or enabled at startup through `light_show = true`.

Bold key legends are configurable independently of the overlay size through `font_size` (50–100 percent, default 80). The maximum matches the previous larger label size. Longer assignments shrink to fit their keycaps.

### Dynamic opacity

The compact overlay in live input and matrix modes uses a typing session that starts with the first held key after idle.

1. The first keypress restores the normal `opacity` setting (default 0.85).
2. As typing continues, the first held-key event at or after `typing_delay` seconds (default 1.5) animates the window to `typing_opacity` (default 0.20). This is capped at the configured normal opacity.
3. Further typing preserves the lower opacity and does not restart the dimming animation.
4. Holding a key prevents idle fade. Releasing all keys starts the `fade_after` countdown (default 3.0 seconds).
5. At the end of the idle countdown the overlay fades to transparent and resets the typing session. The next keypress restores the normal opacity.

Both dimming and idle fade use `fade_duration` (default 250 milliseconds). Set `typing_delay = 0` to disable the typing cooldown, or `fade = false` / `fade_after = 0` to disable both automatic opacity transitions. Pausing or stopping live capture restores the normal opacity.

Routine terminal output defaults to quiet (`stdout = false`) so status lines do not interrupt live command entry. Turning on `stdout` reports capture lifecycle, monitor switches, and status every five seconds with capture mode, Qt window visibility, current opacity and monitor number. Command responses and warnings/errors remain visible. The five-second topmost recovery continues regardless of the logging setting. The status `shown by Qt` indicates that Qt considers the window shown with nonzero opacity. It does not establish Windows compositor visibility. Status lines contain no key assignments, matrix positions or typed text.

## Configuration file

`config.toml` in the repository root contains all persistent launch defaults. Create it from `config.example.toml` on a fresh clone. Edit the file and run `uv run main.py`; paths in the config are relative to its directory. The local file stays out of Git. All command-line arguments override the corresponding file values, including `--no-configure` and `--no-light-show`. An empty `keymap` uses the synthetic demo, an empty `device` selects the default W-CORNE in matrix mode, and `monitor = 0` selects the primary monitor. `config.example.toml` documents all supported settings, including `font_size`, `light_show`, `typing_opacity`, `typing_delay`, `fade_after` and `fade_duration`. WSL resolves configuration before forwarding launch options to native Windows, preventing duplicate configuration loading.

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
| `--monitor-switch-key` | Basic keycode or empty | `KC_LALT` | Double-tap to cycle monitors during live capture |
| `--list-monitors` | Flag | Off | List connected monitors and exit |
| `--layer` | Valid layer number in the keymap | `0` | Choose the manual or initial inferred layer |
| `--configure`, `--no-configure` | Flag | Off | Open or disable the full configuration window |
| `--stdout`, `--no-stdout` | Optional boolean or disable flag | Off | Enable routine terminal messages |
| `--fade`, `--no-fade` | Flag | On | Enable or disable automatic opacity transitions |
| `--fade-after` | Nonnegative seconds | `3.0` | Idle delay before fading (0 disables both opacity transitions) |
| `--fade-duration` | Nonnegative milliseconds | `250` | Duration of fade animation |
| `--typing-opacity` | 0.1–1.0 | `0.20` | Opacity during continuous typing, capped by normal opacity |
| `--typing-delay` | Nonnegative seconds | `1.5` | Time before typing cooldown, 0 disables it |
| `--light-show`, `--no-light-show` | Flag | Off | Enable or disable the color spectrum |
| `--config` | TOML path | `config.toml` | Use alternate defaults |
| `--no-config` | Flag | Off | Ignore the local config file |
| `--list-devices`, `--list-keyboards` | Flag | Off | List detected Windows keyboard interfaces and USB IDs, then exit |
| `--help`, `-h` | Flag | Off | Show all arguments and exit |

Common launch commands follow.

```sh
uv run main.py
uv run main.py --no-config
uv run main.py keymaps/layout.vil --mode matrix
uv run main.py keymaps/layout.vil --mode matrix --size=100 --font-size=80 --opacity=0.7 --position=bottom-right
uv run main.py keymaps/layout.vil --mode matrix --typing-opacity=0.15 --typing-delay=1.5
uv run main.py keymaps/layout.vil --mode input --device=55D4:0461 --layer=2
uv run main.py keymaps/layout.vil --configure
uv run main.py --list-devices
uv run main.py --list-monitors
uv run main.py keymaps/layout.vil --mode matrix --monitor=2 --position=bottom-center
uv run main.py --help
```

Matrix mode requires a local Vial export and one connected W-CORNE receiver. Close Vial before starting matrix polling. After changing Vial assignments, export the updated `.vil` file into `keymaps/` and restart Corne Live using that file.

## Live terminal configuration

The compact overlay accepts explicit newline-delimited commands in the launching terminal. The reader uses the console descriptor and queues commands for Qt so input waiting does not block rendering or capture. Native Windows stdin also receives commands from the WSL launcher. Type `--config-help` (also `--help` or `-h`) for descriptions, value ranges and examples of runtime options and `--config-show` to inspect the current configuration. For example, `--fade false` immediately restores normal opacity and disables typing and idle transitions; `--fade true` restores the configured transition delays. `--typing-delay 0` disables only typing dimming. Values remain temporary until `--config-save` writes the live settings to the selected TOML file (retaining existing launch settings and normalizing file formatting). `--reset` reloads the selected TOML file from disk, validates all runtime values against the current layout and displays, and restores changed settings (including defaults for omitted settings). Mode, device and keymap remain startup options.

The Windows synthetic preview was verified from a WSL terminal with help, fade, size, opacity, current settings, reset from a TOML file edited during the run, and Ctrl+C. Live device behavior still requires owner testing.

## Verification and documentation

- Owner-validated on the W-CORNE receiver: physical key highlighting, estimated layer switching, and ordinary Windows keypress highlighting.
- Native Windows preview and device discovery have been verified from WSL, including the new `--list-devices` command.
- Synthetic offscreen previews verified semantic colors, Light Show, bold readable labels, font scaling, highlighting, layer changes and the manual layer indicator. The README includes screenshots rendered from the synthetic keymap.
- The automated suite currently passes 51 tests covering Vial parsing, geometry, layer inference, output matching, Raw Input, matrix decoding, configuration/CLI precedence, Windows forwarding, idle fade, typing cooldown/reset and double-tap detection.
- Direct firmware layer state, additional receiver variants, and the newest UI and dynamic opacity behavior on actual Windows hardware still need further verification.

[README.md](README.md) provides public installation, compatibility, feature, configuration and troubleshooting instructions. [CONTRIBUTING.md](CONTRIBUTING.md) explains development and safe hardware reporting. [AGENTS.md](AGENTS.md) defines project constraints. A project license is pending owner selection. Local Vial exports and `config.toml` stay ignored by Git, and screenshots use synthetic layouts.
