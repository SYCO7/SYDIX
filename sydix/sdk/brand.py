"""Pixel wordmark and developer credits shared by the terminal UI."""
from typing import Mapping, Optional

from rich import box
from rich.align import Align
from rich.console import Console, Group
from rich.panel import Panel
from rich.rule import Rule
from rich.table import Table
from rich.text import Text

GLYPHS = (
    ("01111", "11000", "11000", "01110", "00011", "00011", "11110"),
    ("10001", "10001", "01010", "00100", "00100", "00100", "00100"),
    ("11110", "11001", "11001", "11001", "11001", "11001", "11110"),
    ("11111", "00100", "00100", "00100", "00100", "00100", "11111"),
    ("10001", "10001", "01010", "00100", "01010", "10001", "10001"),
)
COLORS = ("#5eead4", "#67e8f9", "#93c5fd", "#c4b5fd", "#f0abfc")
CREDITS = (
    ("Tanmoy Mondal", "https://github.com/SYCO7"),
    ("Disha Das", "https://github.com/dishaML"),
)
BRAND_NAME = "SYDIX"
TAGLINE = "Model consistency & hallucination guard console"


def supports_unicode(console: Console) -> bool:
    """Return True when the active console encoding can render box/block glyphs."""
    encoding = console.encoding or "ascii"
    try:
        "█▀▄╭─✓•".encode(encoding)
        return True
    except (LookupError, UnicodeEncodeError):
        return False


def panel_box(console: Console) -> box.Box:
    """Choose rounded borders on UTF-8 terminals and ASCII borders otherwise."""
    return box.ROUNDED if supports_unicode(console) else box.ASCII


def _half_block_cell(top: str, bottom: str) -> str:
    if top == "1" and bottom == "1":
        return "██"
    if top == "1" and bottom == "0":
        return "▀▀"
    if top == "0" and bottom == "1":
        return "▄▄"
    return "  "


def build_wordmark(unicode_mode: bool = True, compact: bool = False) -> list[Text]:
    """Build styled wordmark lines matching the SYDIX gradient SVG palette."""
    if compact:
        line = Text()
        for index, (letter, color) in enumerate(zip(BRAND_NAME, COLORS)):
            if index:
                line.append("  ")
            line.append(letter, style=f"bold {color}")
        return [line]

    lines: list[Text] = []
    if unicode_mode:
        row_pairs = ((0, 1), (2, 3), (4, 5), (6, None))
        for top_idx, bot_idx in row_pairs:
            line = Text()
            for idx, (glyph, color) in enumerate(zip(GLYPHS, COLORS)):
                if idx:
                    line.append("  ")
                top_row = glyph[top_idx]
                bot_row = glyph[bot_idx] if bot_idx is not None else "00000"
                segment = "".join(_half_block_cell(t, b) for t, b in zip(top_row, bot_row))
                line.append(segment, style=color)
            lines.append(line)
    else:
        for row in range(7):
            line = Text()
            for idx, (glyph, color) in enumerate(zip(GLYPHS, COLORS)):
                if idx:
                    line.append("  ")
                line.append("".join("##" if cell == "1" else "  " for cell in glyph[row]), style=color)
            lines.append(line)
    return lines


def build_credits_table(unicode_mode: bool = True) -> Table:
    """Build a crisp developer credits table with clickable GitHub links."""
    table = Table.grid(padding=(0, 2))
    table.add_column(style="bold bright_white", no_wrap=True)
    table.add_column(style="dim cyan", no_wrap=True)
    table.add_column(no_wrap=False)

    bullet = "•" if unicode_mode else "*"
    for idx, (name, url) in enumerate(CREDITS):
        accent = COLORS[idx * 2 % len(COLORS)]
        handle = "@" + url.rstrip("/").rsplit("/", 1)[-1]
        name_text = Text()
        name_text.append(f"{bullet} ", style=accent)
        name_text.append(name, style="bold bright_white")

        handle_text = Text(handle, style=f"bold {accent}")
        link_text = Text(url, style=f"underline {COLORS[2]}")
        link_text.stylize(f"link {url}")
        table.add_row(name_text, handle_text, link_text)
    return table


def show_brand(console: Optional[Console] = None) -> None:
    """Render the SYDIX hero banner, pixel wordmark, and contributor links."""
    console = console or Console(highlight=False)
    unicode_mode = supports_unicode(console)
    compact = console.width < 64
    wordmark_lines = build_wordmark(unicode_mode=unicode_mode, compact=compact)

    subtitle = Text()
    subtitle.append(BRAND_NAME, style="bold #5eead4")
    subtitle.append("  /  ", style="dim")
    subtitle.append(TAGLINE, style="bright_white")

    credits_header = Text("Developers & Contributors", style="bold #c4b5fd")
    credits_table = build_credits_table(unicode_mode=unicode_mode)

    if console.width >= 66:
        body = Group(
            *(Align.center(line) for line in wordmark_lines),
            Text(""),
            Align.center(subtitle),
            Rule(style="dim #334155"),
            Align.center(credits_header),
            Align.center(credits_table),
        )
        panel = Panel(
            body,
            box=panel_box(console),
            border_style="#38bdf8",
            padding=(1, 2),
        )
        console.print()
        console.print(panel)
        console.print()
    else:
        console.print()
        for line in wordmark_lines:
            console.print(line, soft_wrap=True)
        console.print(subtitle)
        console.print(credits_header)
        console.print(credits_table)
        console.print()


def show_goodbye(
    stats: Optional[Mapping[str, int]] = None,
    console: Optional[Console] = None,
) -> None:
    """Render a clean closing summary and developer credits after running SYDIX."""
    console = console or Console(highlight=False)
    unicode_mode = supports_unicode(console)
    parts: list[object] = []

    if stats and stats.get("asked", 0) > 0:
        asked = stats["asked"]
        verified = stats.get("verified", 0)
        flagged = stats.get("flagged", 0)
        summary = Text()
        summary.append("Session Summary  ", style="bold #67e8f9")
        summary.append(f"Checked: {asked}", style="bright_white")
        summary.append("  |  ", style="dim")
        summary.append(f"Verified: {verified}", style="bold green")
        summary.append("  |  ", style="dim")
        summary.append(
            f"Flagged/Withheld: {flagged}",
            style="bold yellow" if flagged else "dim",
        )
        parts.append(summary)
        parts.append(Rule(style="dim #334155"))

    thanks = Text("Thank you for using SYDIX.", style="bold #5eead4")
    dev_label = Text("Contributors / Developers", style="bold #c4b5fd")
    parts.extend([thanks, dev_label, build_credits_table(unicode_mode=unicode_mode)])

    console.print()
    console.print(
        Panel(
            Group(*parts),
            box=panel_box(console),
            border_style="#67e8f9",
            padding=(0, 2),
        )
    )
    console.print()
