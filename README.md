# Corne Live

A translucent, always-on-top keyboard overlay for Windows that shows the assignments on your Corne split keyboard and highlights keys as you press them.

Corne Live is built for a 46-key wireless Corne configured with Vial, using the W-CORNE 2.4 GHz USB receiver. It runs locally and is intended for normal desktop use without administrator privileges.

![Standard overlay showing a highlighted key on the base layer](docs/images/standard-overlay.png)

*Synthetic 42-key demo in standard mode, with a simulated keypress.*

![Rainbow Light Show overlay showing a highlighted key on the numbers layer](docs/images/light-show-overlay.png)

*The same demo in Light Show mode on layer 1. Inherited assignments are dimmed and the current key glows.*

## Features

- Import a local Vial `.vil` export for the supported 46-key layout, including all layers and thumb keys.
- Display physical switch activity and estimated layer changes through the supported W-CORNE receiver.
- Highlight uniquely matching output keycodes through Windows Raw Input as a fallback.
- Color-code modifiers, layer switches, navigation, editing, media, numbers and symbols.
- Switch to a rainbow Light Show with visible legends, or use the standard action colors.
- Customize keyboard size, label size, opacity, monitor, screen position and idle fading.
- Double-tap Left Alt on the selected keyboard to cycle monitors during live capture. Set `monitor_switch_key` to another basic keycode or an empty string to disable it.
- Keep the compact overlay click-through, with pause, resume, layer resynchronization and exit available in the Windows system tray.
- Preview a built-in 42-key demo without connecting a keyboard or importing private data.

## Compatibility and status

| Component | Support |
| --- | --- |
| Operating system | Windows 10/11 target, with native Windows Python for live input |
| Python | 3.14 or later |
| Supported hardware layout | 46-key Corne with a 4 × 12 Vial matrix and two unused positions |
| Matrix receiver | W-CORNE USB VID:PID `55D4:0461`, one connected receiver |
| Other keyboards | Raw Input output-key highlighting may work with the supplied layout |
| Runtime layer state | Estimated from physical switches and key assignments |
| Installation | Run from source using uv. A standalone Windows executable is planned. |

Physical highlighting and estimated layer switching have been validated by the owner on the W-CORNE receiver. Other layouts, firmware variants and receivers have limited verification. The Linux preview can be used for development, while live capture requires Windows.

## Quick start

Install [Git](https://git-scm.com/) and [uv](https://docs.astral.sh/uv/) on Windows. uv manages the Python environment and dependencies.

Run the following commands in PowerShell.

```powershell
git clone https://github.com/cramyhtomit/corne-live.git
cd corne-live
uv sync
Copy-Item config.example.toml config.toml
uv run main.py
```

The first launch displays the synthetic keyboard at the bottom of your primary monitor. Right-click the Corne Live tray icon to access controls or exit the application.

Open the interactive setup window with this command.

```powershell
uv run main.py --configure
```

### Running from WSL

Install uv in both Windows and WSL, then run these commands from a WSL checkout.

```bash
uv sync
cp config.example.toml config.toml
uv run main.py
```

The launcher forwards settings and paths to native Windows Python and uses a Windows virtual environment at `%LOCALAPPDATA%/CorneLive/venv`. Ctrl+C in the launching terminal closes the application.

## Connect your keyboard

### 1. Export your Vial layout

1. Open Vial and connect your Corne.
2. Save the current layout as a `.vil` file.
3. Create a `keymaps/` directory in the repository and save the export as `keymaps/layout.vil`.

Your export stays local. Git ignores the entire `keymaps/` directory, `.vil` files, and the local configuration.

### 2. Choose an input mode

| Mode | What it displays | Requirements |
| --- | --- | --- |
| `preview` | Manual layer selection and visual preview | No hardware required |
| `matrix` | Physical switch activity and estimated active layers | Supported W-CORNE receiver, matching export, unlocked Vial matrix |
| `input` | Uniquely matching Windows keyboard output on the selected layer | Explicitly selected Windows keyboard interface |

**Matrix mode (recommended for the supported Corne)**

Connect the W-CORNE receiver. Unlock the keyboard in Vial if required to allow matrix queries, then close Vial to avoid simultaneous HID access.

Use the following settings in `config.toml`.

```toml
keymap = "keymaps/layout.vil"
mode = "matrix"
device = ""
layer = 0
```

Launch with `uv run main.py`. An empty device setting selects the W-CORNE receiver automatically in matrix mode. Alternatively, use this command for a single session.

```powershell
uv run main.py keymaps/layout.vil --mode matrix
```

Start on the selected layer and release all keys to initialize the estimate. The tray menu contains **Starting layer** for resynchronization. Stop Corne Live before returning to Vial to relock the keyboard.

**Raw Input mode**

List the available keyboard interfaces to find your keyboard number or USB VID:PID. Then launch with that identifier.

```powershell
uv run main.py --list-devices
uv run main.py keymaps/layout.vil --mode input --device 55D4:0461 --layer 0
```

The listing shows each detected Windows keyboard interface number and USB VID:PID when available. `--list-keyboards` is an equivalent command. Use the correct identifier from your own list. For devices with duplicate USB identifiers, select their keyboard number or use the configuration window. Raw Input observes output keycodes, so duplicate assignments, layer-only keys and complex actions may be ambiguous or unavailable. Choose the displayed layer manually.

## Appearance and configuration

Copy [config.example.toml](config.example.toml) to `config.toml` and edit the settings. Relative keymap paths are resolved against the configuration file's directory. Restart the application to apply file edits, or use the live terminal commands below.

```toml
size = 50
font_size = 80
opacity = 0.85
position = "bottom-center"
monitor = 0
fade_after = 3.0
fade_duration = 250
typing_opacity = 0.20
typing_delay = 1.5
light_show = false
```

- **Size** changes the dimensions of the keyboard. `50` is half size and `100` is full size.
- **Font size** changes the bold key legends independently of the keyboard dimensions. `80` is the default and `100` is the maximum. Long labels shrink further to fit.
- **Opacity** controls how much of the desktop remains visible through the overlay.
- **Dynamic opacity** starts each typing session at the configured opacity. After 1.5 seconds of continued typing, the next keypress dims the overlay to `typing_opacity` (default 0.20). Subsequent keypresses keep it dimmed. Set `typing_delay = 0` to disable the cooldown.
- **Idle fade** hides the compact overlay after the configured idle delay in live modes. A new typing session restores the normal opacity. Held keys keep it visible. Set `fade_after = 0` to disable both idle fading and typing cooldown. Both transitions use `fade_duration`.
- **Light Show** uses a color spectrum across the keyboard. The standard mode uses colors associated with key functions. Both retain key labels and current-key highlighting. Toggle Light Show from the tray or the configuration window.

### Configuration reference

Command-line options override the corresponding TOML defaults for one launch.

| TOML setting | CLI option | Default | Values or behavior |
| --- | --- | --- | --- |
| `keymap` | Positional path | `""` | Local Vial export, or an empty string for the demo |
| `mode` | `--mode` | `"preview"` | `preview`, `input`, `matrix` |
| `device` | `--device` | `""` | Keyboard number or USB VID:PID |
| `size` | `--size` | `50` | Integer 50–100 percent |
| `font_size` | `--font-size` | `80` | Integer 50–100 percent |
| `opacity` | `--opacity` | `0.85` | 0.1–1.0 |
| `position` | `--position` | `"bottom-center"` | Top-left, top-center, top-right, center, bottom-left, bottom-center, bottom-right (lowercase) |
| `monitor` | `--monitor` | `0` | 0 for primary in TOML, otherwise a display number |
| `monitor_switch_key` | `--monitor-switch-key` | `"KC_LALT"` | Double-tap a basic keycode to cycle displays during live capture; empty disables |
| `layer` | `--layer` | `0` | Valid layer in the loaded keymap |
| `configure` | `--configure` / `--no-configure` | `false` | Open the full setup window |
| `stdout` | `--stdout`, `--no-stdout` | `false` | Routine terminal status messages |
| `fade` | `--fade`, `--no-fade` | `true` | Enable automatic opacity transitions |
| `fade_after` | `--fade-after` | `3.0` | Idle seconds, 0 disables fading |
| `fade_duration` | `--fade-duration` | `250` | Animation duration in milliseconds |
| `typing_opacity` | `--typing-opacity` | `0.20` | 0.1–1.0, capped at the normal opacity |
| `typing_delay` | `--typing-delay` | `1.5` | Seconds of continued typing before dimming, 0 disables cooldown |
| `light_show` | `--light-show` / `--no-light-show` | `false` | Enable the color spectrum |

Additional commands are listed below.

```powershell
uv run main.py --help
uv run main.py --list-devices
uv run main.py --list-monitors
uv run main.py --no-config
uv run main.py --config custom.toml
uv run main.py --size 75 --font-size 70 --opacity 0.7 --position bottom-right
```

### Live terminal configuration

While the compact overlay is running, type a command in the same terminal and press Enter. This also works when launching from WSL.

```text
--config-help
--config-show
--stdout true
--fade false
--typing-delay 0
--opacity 0.85
--size 80
--font-size 90
--monitor 2
--light-show true
--config-save
--reset
```

Use `--fade false` to keep the configured normal opacity throughout typing and idle periods. Use `--fade true` to re-enable the configured delays, or `--typing-delay 0` to keep idle fading while disabling typing dimming. The live help (`--config-help`, `--help`, or `-h`) describes all supported commands, settings, accepted values and examples. Boolean commands take `true` or `false`. Changing mode, device, or keymap requires restarting.

Live changes apply immediately and last until exit. `--config-save` writes the current runtime settings to the selected TOML file (default `config.toml`), retaining existing launch settings. Saving rewrites the flat TOML with normalized formatting. Enter `--reset` to reload the current saved runtime settings from that file, discarding unsaved changes and startup overrides for those settings. The file is read again each time, and omitted settings use the application defaults. Mode, keymap and device remain as selected at startup. The live terminal controls are available in compact overlay mode. Ctrl+C and tray Exit still close the application.

The configuration window uses full-size keycaps and includes manual layer selection, device controls, an opacity slider and a pause button.

## Troubleshooting

Routine terminal output defaults to off to keep live command entry clear. Enter `--stdout true` while running (or start with `--stdout true` / set `stdout = true` in TOML) to see the current capture status, Qt window visibility, opacity and monitor every five seconds, along with lifecycle and monitor changes. Enter `--stdout false` to silence these messages again. Command responses and warnings/errors remain visible. An opacity of 0% means the overlay has faded completely. The status `shown by Qt` describes the Qt window state. The compact Windows overlay periodically restores its topmost position while visible and also restores it when typing resumes, the monitor changes or the foreground application changes, without activating the overlay.

| Symptom | What to check |
| --- | --- |
| Overlay is missing after typing stops | Idle fading may be active. Press a key, or set `fade_after = 0`. |
| Overlay disappears while typing or switching applications | Restart Corne Live and check the status, opacity and monitor. See [Windows overlay visibility troubleshooting](docs/overlay-visibility.md) for the native stacking-order diagnosis. |
| Matrix is locked | Unlock in Vial, close Vial, and relaunch Corne Live. |
| Receiver cannot be identified | Check the USB connection and run `--list-devices`. Matrix mode expects one supported receiver. |
| Layers appear incorrect | Release all keys and select the actual starting layer from the tray. The layer estimate can diverge for complex actions or missed events. |
| Key labels do not match the keyboard | Export the current layout again from Vial and restart Corne Live. |
| Input stops after a disconnect | Reconnect the receiver and restart, or refresh and select the device again in `--configure`. |
| System tray is unavailable | Launch with `--configure` to access the visible controls. |
| Overlay is on the wrong screen | Run `--list-monitors` and specify a display with `--monitor`. |

## Privacy and hardware behavior

Corne Live operates offline after dependencies are installed. Live input is opt-in and scoped to the selected keyboard or supported receiver. The application keeps current pressed-key state in memory for visualization and discards it when capture stops. It does not store typed text, retain keystroke history, transmit events, or include telemetry.

Matrix mode sends read-only Vial unlock-status and switch-matrix queries. The application does not flash firmware, change Vial assignments, unlock the keyboard automatically, inject keys or block normal typing. The current layer is always labeled as manual or estimated. Complex firmware actions, including tap dances and macros, can affect estimation accuracy.

## Development

Corne Live uses Python, PySide6, Windows Raw Input, HIDAPI and pytest.

```sh
uv sync
uv run pytest
```

See [CONTRIBUTING.md](CONTRIBUTING.md) for development setup, testing and reporting issues. [CONTEXT.md](CONTEXT.md) documents hardware findings and architectural decisions.

## Roadmap

- Validate additional Corne layouts and receivers.
- Improve layer inference for more Vial actions and investigate direct layer-state telemetry.
- Expand Windows hardware, focus and reconnection testing.
- Package a standalone Windows executable.

## Acknowledgments

Corne Live was inspired by [Voyager Ghost](https://www.reddit.com/r/zsaVoyager/comments/1xu9t8f/i_vibecoded_a_seethrough_ghost_overlay_of_my/). The overlay and screenshots above are Corne Live's implementation using a synthetic keymap.

The project builds on [Vial](https://get.vial.today/) and [QMK](https://qmk.fm/).

## License

A project license has yet to be selected.
