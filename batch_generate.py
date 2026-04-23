#!/usr/bin/env python3
"""Generate a sample output image for every plate template, organized by emirate."""

from __future__ import annotations

from pathlib import Path

from generate import load_templates, render_plate, resolve_font

ROOT = Path(__file__).resolve().parent
OUTPUT_DIR = ROOT / "output"

SAMPLE_NUMBER = "12345"
SAMPLE_CODE = "A"


def main() -> None:
    templates = load_templates()
    font_path = resolve_font(None)

    for plate in templates:
        out_path = OUTPUT_DIR / plate.emirate / f"{plate.variant}.png"
        render_plate(
            plate=plate,
            number=SAMPLE_NUMBER,
            code=SAMPLE_CODE,
            output=out_path,
            font_path=font_path,
            debug_boxes=False,
        )
        print(f"  {plate.template:35} → {out_path.relative_to(ROOT)}")

    print(f"\nDone. {len(templates)} plates written to {OUTPUT_DIR.relative_to(ROOT)}/")


if __name__ == "__main__":
    main()
