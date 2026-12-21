"""Visual categories for known Vial assignments, with neutral unknown keys."""

import re

from PySide6.QtGui import QColor, QFont, QFontMetrics


COLORS = {
    "neutral": "#b4c6dc",
    "modifier": "#73d7a4",
    "layer": "#f5bf65",
    "navigation": "#ff8a79",
    "media": "#66d0ef",
    "number": "#bca0ff",
    "edit": "#f08cb6",
    "symbol": "#e7a0ff",
}


def key_color(code: str) -> QColor:
    if re.match(r"(?:MO|TG|TO|TT|DF|OSL|LM|LT\d*)\(", code):
        return QColor(COLORS["layer"])
    code = code.removeprefix("KC_")
    if re.fullmatch(r"[LR](?:CTL|CTRL|SFT|SHIFT|ALT|GUI)(?:_T)?(?:\(.+\))?|OSM\(.+\)|C_S\(.+\)|SGUI\(.+\)", code):
        category = "modifier"
    elif code in {"LEFT", "RIGHT", "RGHT", "UP", "DOWN", "HOME", "END", "PGUP", "PGDN", "PAGEUP", "PAGEDOWN"}:
        category = "navigation"
    elif code.startswith(("AUDIO_", "MEDIA_", "RGB_", "BL_", "MS_")) or code in {"MUTE", "VOLU", "VOLD", "MPLY", "MNXT", "MPRV", "MSTP", "VOLUME_UP", "VOLUME_DOWN"}:
        category = "media"
    elif re.fullmatch(r"[0-9]|F(?:[1-9]|1[0-9]|2[0-4])|KP_[0-9]", code):
        category = "number"
    elif code in {"ESC", "ESCAPE", "BSPC", "BSPACE", "BACKSPACE", "DEL", "DELETE", "INS", "INSERT", "ENT", "ENTER", "TAB"}:
        category = "edit"
    elif code in {"EXLM", "AT", "HASH", "DLR", "PERC", "CIRC", "AMPR", "ASTR", "LPRN", "RPRN", "PLUS", "MINS", "MINUS", "EQL", "EQUAL", "LBRC", "RBRC", "LBRACKET", "RBRACKET", "LCBR", "RCBR", "BSLS", "BSLASH", "PIPE", "SCLN", "SCOLON", "COLN", "QUOT", "QUOTE", "DQUO", "COMM", "COMMA", "DOT", "SLSH", "SLASH", "QUES", "GRV", "GRAVE", "TILD", "UNDS"}:
        category = "symbol"
    else:
        category = "neutral"
    return QColor(COLORS[category])


def spectrum_color(x: float, y: float, width: float) -> QColor:
    return QColor.fromHsv(round((25 + 240 * x / width + 15 * y) % 360), 180, 245)


def rgba(color: QColor, alpha: int) -> str:
    return f"rgba({color.red()}, {color.green()}, {color.blue()}, {alpha})"


def key_style(color: QColor, unit: int, label: str, *, font_percent: int,
              inherited: bool, light_show: bool, disabled: bool) -> str:
    # Dark translucent fills keep legends readable over light desktops.
    if light_show:
        weight = 0.20 if inherited or disabled else 0.40
        outline = 80 if inherited or disabled else 185
    else:
        weight = 0.08 if inherited or disabled else 0.32
        outline = 45 if inherited or disabled else 225
    dark = QColor(18, 23, 34)
    tint = QColor(*(round(base + (accent - base) * weight) for base, accent in
                    zip(dark.getRgb()[:3], color.getRgb()[:3], strict=True)))
    background = rgba(tint, 205 if inherited or disabled else 225)
    text = 170 if disabled else 230 if inherited else 255

    # Use a consistent bold label size, reducing it only when needed to fit.
    font = QFont()
    font.setBold(True)
    font_size = round((12 + (unit - 29) * 6 / 29) * font_percent / 100)
    available = unit - max(2, unit // 12) - 4
    lines = label.splitlines()
    while font_size > 6:
        font.setPixelSize(font_size)
        metrics = QFontMetrics(font)
        if (max((metrics.horizontalAdvance(line) for line in lines), default=0) <= available
                and metrics.lineSpacing() * len(lines) <= available):
            break
        font_size -= 1
    return f"""
        QPushButton {{ background: {background};
            border: 1px solid {rgba(color, outline)};
            border-radius: {max(3, unit // 7)}px; padding: 0;
            color: {rgba(QColor('#ffffff'), text)};
            font-weight: 700; font-size: {font_size}px; }}
        QPushButton:pressed, QPushButton[live="true"] {{
            background: {rgba(color, 250)}; border: 1px solid #f3f8ff;
            color: #15202c; }}
    """
