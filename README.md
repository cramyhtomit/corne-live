# Corne Live

A Windows desktop overlay for a 46-key wireless Corne split keyboard configured with Vial.

## Planned features

- Import Vial .vil keymaps and render both keyboard halves and thumb keys.
- Real-time key highlighting and active layer visualization when reliable device data is available.
- Adjustable opacity, size, position, click-through mode and system tray controls.
- Offline operation without administrator privileges or keystroke storage.
- Standalone Windows executable.

## Run Corne Live

Install [uv](https://docs.astral.sh/uv/) on Windows and run from the repository root in PowerShell or WSL:

```sh
uv sync
cp config.example.toml config.toml
uv run main.py
uv run main.py --size=100
```

Edit `config.toml` to choose your local Vial export and startup settings. Command-line arguments override the file for a single run. The sample file starts in preview mode. Set `mode = "matrix"` and `keymap = "keymaps/layout.vil"` for live use. The local `config.toml` is ignored by Git.

The default frameless overlay uses `--size=50`, half the size of the original preview. Use any whole-number percentage from 50 to 100. Its keycaps and estimated layer indicator float above other windows, with click-through enabled. In live modes the overlay fades after `fade_after` seconds without keyboard activity (default 3) and returns to the chosen opacity on the next keypress. Set `fade_after = 0` to disable fading. `fade_duration` controls the animation in milliseconds (default 250). Held keys keep it visible. The Corne Live tray icon provides Pause/Resume, starting-layer resynchronization, and Exit. Choose Exit or press Ctrl+C in the launching terminal to close the application and return to the command prompt. Export an updated `.vil` file into `keymaps/` and restart the application after changing assignments in Vial. The file stays local. On a fresh clone, create `keymaps/` and place your own Vial export there.

| Argument | Purpose |
| --- | --- |
| `--mode matrix` | Physical switch highlighting and estimated layer switching for W-CORNE |
| `--mode input --device 55D4:0461` | Match ordinary keyboard outputs to the selected layer |
| `--size=75` | Use 75% of the original key dimensions (50–100, default 50) |
| `--opacity=0.7` | Adjust the overlay's opacity (0.1–1.0) |
| `--position=bottom-right` | Move the overlay to a screen anchor (default `bottom-center`) |
| `--monitor=2` | Place the overlay on the second display (default primary) |
| `--list-monitors` | List display numbers and exit |
| `--layer=2` | Set the manual or starting layer |
| `--interactive` | Allow mouse interaction |
| `--configure` | Open the complete configuration window |
| `--list-keyboards` | List keyboard interfaces and exit |
| `--fade-after=3` | Idle seconds before fading; 0 disables it |
| `--fade-duration=250` | Fade animation duration in milliseconds |
| `--config other.toml` | Use a different defaults file |
| `--no-config` | Ignore the local defaults file |

Run `uv run main.py --help` for all options, or run `uv run main.py --no-config` for the synthetic demo. A WSL invocation automatically delegates to Windows `uv.exe` using a separate Windows environment under `%LOCALAPPDATA%/CorneLive/venv`. Install uv on both Windows and WSL for this workflow. Native Windows clones use the regular `uv run` command directly. Use `--configure` in Linux environments without a system tray. Run `uv run pytest` for the tests.

### Matrix mode

For the W-CORNE receiver (55D4:0461), unlock the matrix through Vial if required and close Vial to avoid concurrent HID queries. Start the overlay with `--mode matrix` and the current local export. The app sends read-only status and matrix commands. Layer state is an estimate derived from momentary, layer-tap and toggle assignments. Complex actions and missed transitions can cause divergence. Select the actual current starting layer in the tray menu to resynchronize, and stop the overlay before relocking in Vial.

Windows Raw Input is the fallback. It recognizes uniquely matching output keycodes on the manually selected layer. Tap-dance, macros, layer-only actions and duplicate assignments may be unavailable or ambiguous. Input stays local with no text or event history retained.

## Status

Corne Live supports local Vial exports, owner-validated physical matrix highlighting and estimated layer switching, and opt-in Windows Raw Input highlighting. Direct firmware layer-state telemetry remains unverified. No firmware changes have been made.

See [AGENTS.md](AGENTS.md) for development instructions and [CONTEXT.md](CONTEXT.md) for project background, architecture and roadmap.
