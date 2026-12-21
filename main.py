import argparse
from pathlib import Path

from corne_live.ui.preview import run


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Preview a Corne keyboard layout.")
    parser.add_argument("keymap", type=Path, nargs="?", help="Local Vial .vil export")
    raise SystemExit(run(parser.parse_args().keymap))
