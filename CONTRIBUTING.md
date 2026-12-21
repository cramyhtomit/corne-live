# Contributing to Corne Live

Bug reports, hardware compatibility findings, documentation improvements and code changes are welcome.

## Development setup

Install Git and [uv](https://docs.astral.sh/uv/), then clone the repository and run the following commands.

```sh
uv sync
uv run pytest
uv run main.py --no-config --configure
```

The synthetic demo works without a keyboard or Vial export. Windows 10/11 with native Windows Python is required to test live input. On a Linux desktop outside WSL, the configuration preview is available for UI development. WSL launches the native Windows application.

## Repository layout

| Path | Responsibility |
| --- | --- |
| `main.py` | Command-line options and application entry point |
| `src/corne_live/config.py` | TOML configuration loading and defaults |
| `src/corne_live/wsl.py` | Native Windows launcher from WSL |
| `src/corne_live/ui/` | Overlay, key colors, tray controls, idle fade and display options |
| `src/corne_live/keymap/` | Physical layout, Vial parser and synthetic keymap |
| `src/corne_live/devices/` | Windows Raw Input and read-only Vial matrix adapter |
| `src/corne_live/state/` | Pressed-key state and layer inference |
| `tests/` | Automated tests using synthetic inputs |
| `docs/images/` | Screenshots rendered using the synthetic demo |
| `CONTEXT.md` | Hardware findings, design decisions and roadmap |

## Testing changes

Run the automated suite before submitting changes.

```sh
uv run pytest
```

For visual changes, use the synthetic preview to inspect keycaps at 50%, 75% and 100% scale, test Light Show and layer changes, and verify labels fit. Check live press and release highlighting on Windows if hardware is available. For input or device changes, verify pause, disconnect, reconnect and state clearing without interfering with typing.

Document hardware compatibility only for devices and firmware actually tested. Report any unverified behavior in the pull request.

## Reporting issues

Include the following information when opening an issue.

- Windows version and the current Corne Live commit.
- Mode, relevant display settings and whether the issue occurs in the synthetic preview.
- Keyboard layout size, connection type and USB VID:PID if relevant.
- Steps to reproduce, expected behavior and actual behavior.
- Sanitized error messages or screenshots if helpful.

Keep private Vial exports, personal keymaps, serial numbers, full device paths, typed text, credentials and sensitive logs out of issues and commits. Use synthetic layouts to reproduce problems.

## Submitting changes

Fork the repository, create a branch for the change and submit a pull request describing the problem, implementation and test results. Keep UI, keymap, device and state logic separated. Update [README.md](README.md), [config.example.toml](config.example.toml) and [CONTEXT.md](CONTEXT.md) when corresponding public behavior, configuration or hardware findings change.

See [AGENTS.md](AGENTS.md) for project-specific development constraints.
