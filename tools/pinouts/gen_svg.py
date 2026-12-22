#!/usr/bin/env python3
"""Generate the RJ45 / terminal-block pinout diagrams for the website.

Every RJ45 plug is drawn in one fixed orientation, the convention used on the
whole site: contacts facing the viewer, locking latch at the back, contact end
(pins) on the left, cable leaving on the right. In that view pin 1 is at the
bottom and pin 8 at the top.

Output goes to website/static/img/pinouts/. Run from the repo root:

    python3 tools/pinouts/gen_svg.py

Standard library only; the SVGs are plain text so diffs stay reviewable. The
plug itself is not drawn here: it is the artwork in rj45-t568b-plug.svg next to
this file, placed in the site orientation.
"""

from __future__ import annotations

import re
from pathlib import Path
from xml.sax.saxutils import escape

OUT = Path(__file__).resolve().parents[2] / "website" / "static" / "img" / "pinouts"

# Plug artwork shared by every RJ45 drawing; see the header of that file for its
# source. The measures below are in the artwork's own units: the contact centres
# (pin 1, then one per pitch) and how far the plug body starts from the edge the
# cable leaves through.
PLUG_ART = Path(__file__).with_name("rj45-t568b-plug.svg")
PLUG_ART_CREDIT = (
    'based on "RJ-45 TIA-568B Right.svg" by Miha Ulanov, Wikimedia Commons, public domain, '
    "https://commons.wikimedia.org/wiki/File:RJ-45_TIA-568B_Right.svg"
)
PLUG_PIN1_Y = 5.993
PLUG_PIN_PITCH = 3.296
PLUG_CABLE = 23.639

# Signal roles -> label chip colours (light background, white-blue site).
ROLE = {
    "A": ("#1d4ed8", "#ffffff"),  # RS485 A
    "B": ("#c2410c", "#ffffff"),  # RS485 B
    "GND": ("#374151", "#ffffff"),
    "other": ("#e5e7eb", "#374151"),  # used by something else (CAN, meter, ...)
    "nc": ("#f3f4f6", "#9ca3af"),  # not connected / reserved
}

FONT = "font-family=\"Inter, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif\""


def _chip_w(text: str) -> float:
    """Width of a label chip: an estimate with slack, since the font is the reader's."""
    return max(56, 8.2 * len(text) + 20)


def _chip(x: float, y: float, text: str, role: str, anchor_right: bool = True, h: float = 22) -> str:
    fill, fg = ROLE[role]
    w = _chip_w(text)
    x0 = x - w if anchor_right else x
    weight = "700" if role in ("A", "B", "GND") else "500"
    return (
        f'<rect x="{x0:.1f}" y="{y - h / 2:.1f}" width="{w:.1f}" height="{h:g}" rx="{h / 2:g}" fill="{fill}"'
        + (' stroke="#d1d5db"' if role in ("other", "nc") else "")
        + "/>"
        f'<text x="{x0 + w / 2:.1f}" y="{y + 4.5:.1f}" text-anchor="middle" font-size="13" '
        f'font-weight="{weight}" fill="{fg}" {FONT}>{escape(text)}</text>'
    )


def _plug_art() -> tuple[str, float, float]:
    """The plug artwork (one <g>) and its width and height in its own units."""
    src = PLUG_ART.read_text(encoding="utf-8")
    w, h = (float(v) for v in re.search(r'viewBox="0 0 ([\d.]+) ([\d.]+)"', src).groups())
    return src[src.index("<g") : src.rindex("</g>") + len("</g>")], w, h


def _place_plug(ax: float, ay: float, s: float) -> tuple[str, dict[int, float], float, float]:
    """The plug in the site convention, top-left corner at (ax, ay), s px per unit of
    the artwork. Returns the SVG fragment, the y of every contact centre and the
    placed width and height."""
    art, art_w, art_h = _plug_art()
    # The artwork has the cable on the left and pin 1 at the top. A half turn puts
    # the pins on the left and pin 1 at the bottom while still showing the contact
    # side; a mirror image would show the latch side instead.
    turn = f"translate({ax + s * art_w:.2f},{ay + s * art_h:.2f}) scale({-s})"
    pin_y = {n: ay + s * (art_h - (PLUG_PIN1_Y + (n - 1) * PLUG_PIN_PITCH)) for n in range(1, 9)}
    return f'<g transform="{turn}">\n{art}\n</g>', pin_y, s * art_w, s * art_h


def plug_svg(pins: dict[int, tuple[str, str]], title: str) -> str:
    """RJ45 plug in the site convention with the signal on every pin.
    pins: {1..8: (label, role)}."""
    s = 6.6  # px per unit of the artwork
    chip_h = 19  # just under the pin pitch at this scale, so neighbouring chips stay apart
    label_w = max(_chip_w(label) for label, _ in pins.values())
    col = 10 + label_w + 8 + 10  # centre of the pin-number column
    ax, ay = col + 18, 14
    plug, pin_y, plug_w, plug_h = _place_plug(ax, ay, s)
    # The drawing stops a short way into the cable, which fades into the page.
    fade = s * 5
    W = round(ax + plug_w - s * (PLUG_CABLE - 7))
    H = round(plug_h + 2 * ay)

    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" '
        f'role="img" aria-labelledby="t">',
        f'<title id="t">{escape(title)}</title>',
        f"<!-- Plug artwork: {PLUG_ART_CREDIT} -->",
        '<defs><linearGradient id="fade"><stop offset="0" stop-color="#ffffff" stop-opacity="0"/>'
        '<stop offset="1" stop-color="#ffffff"/></linearGradient></defs>',
        f'<rect width="{W}" height="{H}" fill="#ffffff"/>',
        plug,
        f'<rect x="{W - fade:.1f}" y="0" width="{fade:.1f}" height="{H}" fill="url(#fade)"/>',
    ]
    for n in range(8, 0, -1):
        y = pin_y[n]
        label, role = pins[n]
        if role in ("A", "B", "GND"):
            out.append(f'<circle cx="{col:.1f}" cy="{y:.1f}" r="10" fill="{ROLE[role][0]}"/>')
            num_fill, num_weight = "#ffffff", "800"
        else:
            num_fill, num_weight = ROLE[role][1], "600"
        out.append(
            f'<text x="{col:.1f}" y="{y + 4.7:.1f}" text-anchor="middle" font-size="13" '
            f'font-weight="{num_weight}" fill="{num_fill}" {FONT}>{n}</text>'
        )
        out.append(_chip(col - 18, y, label, role, h=chip_h))
    out.append("</svg>")
    return "\n".join(out) + "\n"


def socket_svg(latch_up: bool, title: str) -> str:
    """Front view of an RJ45 socket (looking into the hole) with the latch slot
    at the bottom (usual) or at the top (socket mounted upside down)."""
    W, H = 260, 240
    x0, x1, y0, y1 = 30, 230, 40, 200
    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" '
        f'role="img" aria-labelledby="t"><title id="t">{escape(title)}</title>',
        f'<rect width="{W}" height="{H}" fill="#ffffff"/>',
        f'<rect x="{x0}" y="{y0}" width="{x1 - x0}" height="{y1 - y0}" rx="6" fill="#1f2937"/>',
        f'<rect x="{x0 + 14}" y="{y0 + 14}" width="{x1 - x0 - 28}" height="{y1 - y0 - 28}" rx="3" fill="#0b1220"/>',
    ]
    # latch slot
    sy = (y1 - 14 - 34) if not latch_up else (y0 + 14)
    out.append(f'<rect x="{(x0 + x1) / 2 - 34}" y="{sy}" width="68" height="34" fill="#475569"/>')
    # contacts along the side opposite to the latch slot
    cy0 = (y0 + 22) if not latch_up else (y1 - 22 - 40)
    left_to_right = list(range(1, 9)) if not latch_up else list(range(8, 0, -1))
    for i, n in enumerate(left_to_right):
        cx = x0 + 34 + i * 19
        colour = "#1d4ed8" if n == 1 else "#eab308"
        out.append(f'<rect x="{cx}" y="{cy0}" width="6" height="40" fill="{colour}"/>')
        ty = (y0 - 10) if not latch_up else (y1 + 26)
        out.append(
            f'<text x="{cx + 3}" y="{ty}" text-anchor="middle" font-size="13" '
            f'font-weight="{"800" if n == 1 else "500"}" fill="{"#1d4ed8" if n == 1 else "#374151"}" {FONT}>{n}</text>'
        )
    out.append("</svg>")
    return "\n".join(out) + "\n"


def hoymiles_block_svg() -> str:
    """Hoymiles HiT COM1: 2x3 stacked RJ45 block, front view. The top row is
    mounted upside down (latch slot at the top), per the HIT-(5-20)L-G3 manual."""
    W, H = 600, 330
    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" '
        f'role="img" aria-labelledby="t"><title id="t">Hoymiles HiT COM1 port block, front view</title>',
        f'<rect width="{W}" height="{H}" fill="#ffffff"/>',
    ]
    names = [["Parallel_2", "Meter_2", "BMS"], ["Parallel_1", "Meter_1", "DRM"]]
    for r in range(2):
        for c in range(3):
            x = 30 + c * 190
            y = 40 + r * 140
            name = names[r][c]
            hl = name == "Meter_2"
            out.append(
                f'<rect x="{x}" y="{y}" width="160" height="110" rx="6" fill="#1f2937" '
                f'stroke="{"#2563eb" if hl else "#1f2937"}" stroke-width="{5 if hl else 1}"/>'
            )
            out.append(f'<rect x="{x + 12}" y="{y + 12}" width="136" height="86" rx="3" fill="#0b1220"/>')
            latch_up = r == 0
            sy = y + 12 if latch_up else y + 98 - 24
            out.append(f'<rect x="{x + 56}" y="{sy}" width="48" height="24" fill="#475569"/>')
            cy = y + 98 - 30 - 6 if latch_up else y + 18
            order = list(range(8, 0, -1)) if latch_up else list(range(1, 9))
            for i, n in enumerate(order):
                cx = x + 30 + i * 14
                out.append(
                    f'<rect x="{cx}" y="{cy}" width="5" height="30" fill="{"#1d4ed8" if n == 1 else "#eab308"}"/>'
                )
            # pin-1 marker
            p1x = x + 30 + (7 if latch_up else 0) * 14 + 2.5
            out.append(
                f'<text x="{p1x}" y="{y + 128 if latch_up else cy - 6}" text-anchor="middle" font-size="12" '
                f'font-weight="800" fill="#1d4ed8" {FONT}>1</text>'
            )
            ly = y - 10 if r == 0 else y + 110 + 22
            out.append(
                f'<text x="{x + 80}" y="{ly}" text-anchor="middle" font-size="15" '
                f'font-weight="{"800" if hl else "500"}" fill="{"#1d4ed8" if hl else "#374151"}" {FONT}>{name}</text>'
            )
    out.append("</svg>")
    return "\n".join(out) + "\n"


def solax_block_svg() -> str:
    """SolaX X3-NEO-LV communication block: 2x4 RJ45 sockets, front view as drawn
    in the X3-NEO-LV manual (V4.0, 9.1). Every socket has its latch slot at the
    bottom, so pin 1 is on the left. COM7 (SolaX support's choice) and COM1 (the
    manual's Modbus port) are highlighted."""
    W, H = 640, 300
    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" '
        f'role="img" aria-labelledby="t"><title id="t">SolaX X3-NEO-LV COM1 to COM8 sockets, front view</title>',
        f'<rect width="{W}" height="{H}" fill="#ffffff"/>',
    ]
    for r in range(2):
        for c in range(4):
            x = 20 + c * 155
            y = 34 + r * 140
            n = 1 + c + 4 * r
            hl = n in (1, 7)
            out.append(
                f'<rect x="{x}" y="{y}" width="135" height="100" rx="6" fill="#1f2937" '
                f'stroke="{"#2563eb" if hl else "#1f2937"}" stroke-width="{5 if hl else 1}"/>'
            )
            out.append(f'<rect x="{x + 10}" y="{y + 10}" width="115" height="80" rx="3" fill="#0b1220"/>')
            out.append(f'<rect x="{x + 46}" y="{y + 66}" width="43" height="24" fill="#475569"/>')
            for i in range(8):
                cx = x + 23 + i * 12
                out.append(f'<rect x="{cx}" y="{y + 16}" width="5" height="28" fill="{"#1d4ed8" if i == 0 else "#eab308"}"/>')
            out.append(
                f'<text x="{x + 25.5}" y="{y + 60}" text-anchor="middle" font-size="12" '
                f'font-weight="800" fill="#93c5fd" {FONT}>1</text>'
            )
            ly = y - 9 if r == 0 else y + 100 + 22
            out.append(
                f'<text x="{x + 67.5}" y="{ly}" text-anchor="middle" font-size="15" '
                f'font-weight="{"800" if hl else "500"}" fill="{"#1d4ed8" if hl else "#374151"}" {FONT}>COM{n}</text>'
            )
    out.append("</svg>")
    return "\n".join(out) + "\n"


def terminal_svg(cells: list[tuple[str, str]], title: str) -> str:
    """Screw/spring terminal block, positions numbered left to right."""
    n = len(cells)
    pitch = 92
    W, H = 40 + n * pitch, 190
    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" '
        f'role="img" aria-labelledby="t"><title id="t">{escape(title)}</title>',
        f'<rect width="{W}" height="{H}" fill="#ffffff"/>',
        f'<rect x="20" y="30" width="{n * pitch}" height="80" rx="6" fill="#d1fae5" stroke="#059669" stroke-width="2"/>',
    ]
    for i, (label, role) in enumerate(cells):
        cx = 20 + pitch / 2 + i * pitch
        out.append(f'<circle cx="{cx}" cy="70" r="20" fill="#9ca3af" stroke="#4b5563" stroke-width="2"/>')
        out.append(f'<line x1="{cx - 13}" y1="70" x2="{cx + 13}" y2="70" stroke="#374151" stroke-width="4"/>')
        out.append(
            f'<text x="{cx}" y="22" text-anchor="middle" font-size="14" font-weight="700" fill="#1e3a8a" {FONT}>{i + 1}</text>'
        )
        out.append(_chip(cx - 42, 140, label, role, anchor_right=False))
    out.append("</svg>")
    return "\n".join(out) + "\n"


def _arrow(x: float, y: float, to_right: bool) -> str:
    d = 9 if to_right else -9
    return f'<path d="M{x},{y - 6} L{x + d},{y} L{x},{y + 6} Z" fill="#1d4ed8"/>'


def conv_legend(lang: str) -> str:
    """How to hold the plug to match every diagram on the site."""
    t = {
        "pl": {
            "title": "Tak trzymaj wtyczkę RJ45",
            "top": "na górze",
            "bottom": "na dole",
            "pins": "piny po lewej",
            "cable": "kabel w prawo",
            "view": "Złote styki skierowane do Ciebie, zatrzask z tyłu (niewidoczny).",
            "wires": "Kolory przewodów według T568B.",
        },
        "en": {
            "title": "Hold the RJ45 plug like this",
            "top": "at the top",
            "bottom": "at the bottom",
            "pins": "pins on the left",
            "cable": "cable to the right",
            "view": "Gold contacts facing you, latch at the back (out of sight).",
            "wires": "Wire colours follow T568B.",
        },
    }[lang]
    W, H = 700, 372
    ax, ay = 146, 70  # top-left corner of the placed artwork
    plug, pin_y, plug_w, plug_h = _place_plug(ax, ay, 5.6)
    col = ax - 16  # centre of the pin-number column

    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" '
        f'role="img" aria-labelledby="t">',
        f'<title id="t">{escape(t["title"])}</title>',
        f"<!-- Plug artwork: {PLUG_ART_CREDIT} -->",
        f'<rect width="{W}" height="{H}" fill="#ffffff"/>',
        f'<text x="{W / 2}" y="38" text-anchor="middle" font-size="21" font-weight="800" fill="#1e3a8a" {FONT}>{escape(t["title"])}</text>',
        plug,
        f'<text x="{col}" y="{pin_y[8] - 20:.1f}" text-anchor="middle" font-size="12" fill="#6b7280" {FONT}>pin</text>',
    ]
    for n in range(1, 9):
        y = pin_y[n]
        if n in (1, 8):
            out.append(f'<circle cx="{col}" cy="{y:.1f}" r="11" fill="#1d4ed8"/>')
            out.append(
                f'<text x="{col}" y="{y + 5.5:.1f}" text-anchor="middle" font-size="15" font-weight="800" '
                f'fill="#ffffff" {FONT}>{n}</text>'
            )
            out.append(
                f'<text x="{col - 20}" y="{y + 5:.1f}" text-anchor="end" font-size="14" font-weight="600" '
                f'fill="#1d4ed8" {FONT}>{escape(t["top" if n == 8 else "bottom"])}</text>'
            )
        else:
            out.append(
                f'<text x="{col}" y="{y + 5:.1f}" text-anchor="middle" font-size="14" font-weight="600" '
                f'fill="#374151" {FONT}>{n}</text>'
            )
    below = ay + plug_h + 28
    right = ax + plug_w
    out += [
        _arrow(ax + 9, below - 5, to_right=False),
        f'<text x="{ax + 18}" y="{below}" font-size="14" font-weight="600" fill="#1d4ed8" {FONT}>{escape(t["pins"])}</text>',
        _arrow(right - 9, below - 5, to_right=True),
        f'<text x="{right - 18:.1f}" y="{below}" text-anchor="end" font-size="14" font-weight="600" fill="#1d4ed8" {FONT}>{escape(t["cable"])}</text>',
        f'<text x="{W / 2}" y="{below + 36:.1f}" text-anchor="middle" font-size="14" fill="#374151" {FONT}>{escape(t["view"])}</text>',
        f'<text x="{W / 2}" y="{below + 58:.1f}" text-anchor="middle" font-size="12" fill="#6b7280" {FONT}>{escape(t["wires"])}</text>',
        "</svg>",
    ]
    return "\n".join(out) + "\n"


def nc(*ns: int) -> dict[int, tuple[str, str]]:
    return {n: ("NC", "nc") for n in ns}


DIAGRAMS: dict[str, tuple[str, dict[int, tuple[str, str]]]] = {
    # Deye SUN-(14-20)K-SG05LP3-EU-SM2 manual, Appendix I (p. 49): "Modbus port"
    "deye-modbus": (
        "Deye three-phase hybrid, Modbus port (SG04LP3 / SG05LP3)",
        {
            1: ("485 B", "B"), 2: ("485 A", "A"), 3: ("GND", "GND"),
            **nc(4, 5),
            6: ("GND", "GND"), 7: ("485 A", "other"), 8: ("485 B", "other"),
        },
    ),
    # same manual, "Meter-485 port"
    "deye-meter485": (
        "Deye three-phase hybrid, Meter-485 port",
        {
            1: ("485 B", "B"), 2: ("485 A", "A"), 3: ("COM-GND", "GND"),
            4: ("485 B", "other"), 5: ("485 A", "other"), 6: ("COM-GND", "other"),
            7: ("485 A", "other"), 8: ("485 B", "other"),
        },
    ),
    # Solis S6-EH3P(8-20)K(-LV)-ND-H manual V1.2 07/2025, 4.8.6 "RS485 Port"
    "solis-s6-eh3p": (
        "Solis S6-EH3P three-phase hybrid, RS485 port",
        {1: ("RS485 A", "A"), 2: ("RS485 B", "B"), **nc(3, 4, 5, 6, 7, 8)},
    ),
    # Solis S6-EH1P-L-PRO manual V1.1 03/2024 (3.10.6) and S6-EH1P-L-AU V1.1 (4.7.6)
    "solis-s6-eh1p": (
        "Solis S6-EH1P single-phase hybrid, RS485 port",
        {4: ("RS485 B", "B"), 5: ("RS485 A", "A"), **nc(1, 2, 3, 6, 7, 8)},
    ),
    # Hoymiles HIT-(5-20)L-G3 manual, 7.7 COM1: Meter terminals
    "hoymiles-hit-meter2": (
        "Hoymiles HiT-G3, Meter_2 port",
        {4: ("485 A", "A"), 5: ("485 B", "B"), 6: ("GND", "GND"), **nc(1, 2, 3, 7, 8)},
    ),
    # Felicity T-REX-50KHP3G01 RS485 port (manufacturer table via SolarAssistant)
    "felicity-trex-hp-rs485": (
        "Felicity T-REX HP (e.g. 50KHP3G01), RS485 port",
        {
            1: ("485 A2 (meter)", "other"), 2: ("485 B2 (meter)", "other"),
            3: ("485 A3", "A"), 4: ("485 B3", "B"),
            5: ("485 B3", "other"), 6: ("485 A3", "other"),
            7: ("RY_4", "other"), 8: ("RY_5", "other"),
        },
    ),
    # SolaX X3-NEO-LV manual V4.0 (2026-07-27), 9.1 and table 9-6 "COM1 terminal"
    # COM7 pins 7/8 as advised by SolaX support (Dec 2026); names from the same
    # manual, 9.1 and 9.7.1 (pins 7 and 8: Modbus RS-485)
    "solax-x3-neo-lv-com7": (
        "SolaX X3-NEO-LV, COM7 port",
        {
            1: ("PARALLEL_CANH", "other"), 2: ("PARALLEL_CANL", "other"),
            3: ("SYC-RX1", "other"), 4: ("SYC-RX2", "other"), 5: ("SYC-RX3", "other"),
            6: ("GND-COM", "other"), 7: ("RESERVED_485B", "B"), 8: ("RESERVED_485A", "A"),
        },
    ),
    "solax-x3-neo-lv-com1": (
        "SolaX X3-NEO-LV, COM1 port",
        {
            1: ("SHUTDOWN1_IN0", "other"), 2: ("SHUTDOWN1_IN", "other"),
            3: ("GND-COM", "GND"), 4: ("RED-485A", "A"), 5: ("RED-485B", "B"),
            6: ("GND-COM", "GND"), **nc(7, 8),
        },
    ),
}


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    files = {}
    for name, (title, pins) in DIAGRAMS.items():
        assert sorted(pins) == list(range(1, 9)), name
        files[f"{name}.svg"] = plug_svg(pins, title)
    files["convention-pl.svg"] = conv_legend("pl")
    files["convention-en.svg"] = conv_legend("en")
    files["socket-latch-down.svg"] = socket_svg(False, "RJ45 socket, front view, latch slot at the bottom")
    files["socket-latch-up.svg"] = socket_svg(True, "RJ45 socket, front view, latch slot at the top")
    files["hoymiles-hit-com1.svg"] = hoymiles_block_svg()
    files["solax-x3-neo-lv-com.svg"] = solax_block_svg()
    # Felicity T-REX-10KLP3G01 user manual (DE, 358-S010004-01), table 4.4-1 COM port
    files["felicity-trex-lp3-com.svg"] = terminal_svg(
        [("RY1_4", "other"), ("RY1_5", "other"), ("485 B3", "B"), ("485 A3", "A"),
         ("485 A2", "other"), ("485 B2", "other")],
        "Felicity T-REX-10KLP3G01 COM port",
    )
    for fname, svg in files.items():
        (OUT / fname).write_text(svg, encoding="utf-8")
        print(OUT / fname)


if __name__ == "__main__":
    main()
