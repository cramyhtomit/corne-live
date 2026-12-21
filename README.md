# Corne Live

A Windows desktop overlay for a 46-key wireless Corne split keyboard configured with Vial.

## Planned features

- Import Vial .vil keymaps and render both keyboard halves and thumb keys.
- Real-time key highlighting and active layer visualization when reliable device data is available.
- Adjustable opacity, size, position, click-through mode and system tray controls.
- Offline operation without administrator privileges or keystroke storage.
- Standalone Windows executable.

## Run the preview

Install [uv](https://docs.astral.sh/uv/) and run these commands from the repository root:

```sh
uv sync
uv run main.py
uv run main.py path/to/layout.vil
uv run pytest
```

Run without a path for the synthetic 42-key demo, or supply a local Vial export to display the verified 46-key geometry. Select a layer, hold a keycap with the mouse to highlight it, and adjust the window opacity. Pause and Exit are available in the window. On Windows, select your receiver from the keyboard list and click **Start input**. To identify it, compare the list before and after unplugging the receiver, using **Refresh keyboards**. Type in any normal application while the preview is visible. Recognized outputs with a unique assignment in the manually selected layer will highlight. **Stop input**, **Pause preview**, and **Exit** clear the held-key state. Re-select the receiver after a disconnect.

Windows Raw Input supplies keyboard output reports. Tap-dance, macros, layer-only actions, and duplicate assignments may be unavailable or ambiguous. The selected layer remains manual. Input is processed locally with no text or event history retained. WSL/Linux can run the interactive demo; live input requires native Windows Python.

### Experimental matrix mode

For the W-CORNE receiver (55D4:0461), Vial Matrix Tester can detect physical layer-switching keys. With the owner's approval, unlock the matrix through Vial if required, close Vial to avoid concurrent HID queries, select the receiver and click **Start matrix**. Choose the starting layer before beginning. Physical keys highlight directly and the displayed layer is an estimate derived from momentary, layer-tap and toggle assignments. Complex actions and missed transitions can cause divergence; select the current starting layer again to resynchronize. Stop matrix mode before relocking in Vial. The app sends only read-only status and matrix commands.

## Status

The desktop preview supports local Vial exports, manual layer selection and opt-in Windows Raw Input highlighting. The target device is an unbranded 46-key Corne with a 2.4 GHz USB receiver and Vial. Firmware and receiver capabilities remain unverified. No firmware changes have been made.

See [AGENTS.md](AGENTS.md) for development instructions and [CONTEXT.md](CONTEXT.md) for project background, architecture and roadmap.
