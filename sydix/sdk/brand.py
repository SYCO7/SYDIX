"""Pixel wordmark shared by the terminal and repository artwork."""
from rich.console import Console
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


def show_brand():
    console = Console(highlight=False)
    if console.width >= 58:
        for row in range(7):
            line = Text()
            for glyph, color in zip(GLYPHS, COLORS):
                line.append("".join("##" if cell == "1" else "  " for cell in glyph[row]), style=color)
                line.append("  ")
            line.rstrip()
            console.print(line, soft_wrap=True)
    console.print("SYDIX  /  Model consistency console", style="bold")
    for name, url in CREDITS:
        console.print(f"{name}  {url}")
    console.print()
