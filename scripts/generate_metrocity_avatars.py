#!/usr/bin/env python3
from pathlib import Path
from PIL import Image

BASE = Path(__file__).resolve().parent.parent
SHEET = BASE / 'assets' / 'metrocity' / 'MetroCity_2.0' / 'MetroCity 2.0' / 'Suit.png'
OUT_DIRS = [
    BASE / 'dashboard' / 'public' / 'sprites',
    BASE / 'dashboard' / 'dist' / 'sprites',
]
CELL = 32
FRAMES = [0, 1, 0, 2, 0, 5]
DURATION_MS = [220, 160, 220, 160, 220, 220]
AGENTS = [
    ('scout', 0),
    ('builder', 1),
    ('guardian', 2),
    ('probe', 3),
]


def make_frame(sheet: Image.Image, row: int, col: int, scale: int = 5) -> Image.Image:
    frame = sheet.crop((col * CELL, row * CELL, (col + 1) * CELL, (row + 1) * CELL))
    canvas = Image.new('RGBA', (CELL, CELL), (0, 0, 0, 0))
    canvas.alpha_composite(frame, (0, 0))
    return canvas.resize((CELL * scale, CELL * scale), Image.Resampling.NEAREST)


def main() -> None:
    sheet = Image.open(SHEET).convert('RGBA')
    rows = sheet.height // CELL
    cols = sheet.width // CELL
    if rows < 4 or cols < 6:
        raise SystemExit(f'Unexpected sheet size: {sheet.size}')

    for out_dir in OUT_DIRS:
        out_dir.mkdir(parents=True, exist_ok=True)
        for agent_id, row in AGENTS:
            frames = [make_frame(sheet, row, col) for col in FRAMES]
            out_path = out_dir / f'{agent_id}.gif'
            frames[0].save(
                out_path,
                save_all=True,
                append_images=frames[1:],
                optimize=False,
                disposal=2,
                transparency=0,
                duration=DURATION_MS,
                loop=0,
            )
            print(out_path)


if __name__ == '__main__':
    main()
