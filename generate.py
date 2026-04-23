#!/usr/bin/env python3
from __future__ import annotations

import argparse
import csv
from dataclasses import dataclass
from pathlib import Path

try:
    from PIL import Image, ImageDraw, ImageFont
except ImportError as exc:
    raise SystemExit(
        "Pillow is required. Install it with: python3 -m pip install -r requirements.txt"
    ) from exc


ROOT = Path(__file__).resolve().parent
PLATES_DIR = ROOT / "plates"
METADATA_PATH = PLATES_DIR / "plates.csv"

FONT_CANDIDATES = [
    ROOT / "fonts" / "din1451alt.ttf",
    ROOT / "fonts" / "FE-FONT.TTF",
    Path("/System/Library/Fonts/Supplemental/Arial Bold.ttf"),
    Path("/System/Library/Fonts/Supplemental/Arial.ttf"),
    Path("/System/Library/Fonts/Helvetica.ttc"),
]


@dataclass(frozen=True)
class PlateTemplate:
    template: str
    emirate: str
    variant: str
    width: int
    height: int
    number_box: tuple[int, int, int, int]
    number_color: tuple[int, int, int]
    code_box: tuple[int, int, int, int] | None
    code_color: tuple[int, int, int]

    @property
    def path(self) -> Path:
        return PLATES_DIR / self.template


def parse_color(value: str, default: str = "#000000") -> tuple[int, int, int]:
    value = (value or default).strip()
    if value.startswith("#"):
        value = value[1:]
    if len(value) != 6:
        raise ValueError(f"Invalid color value: {value}")
    return tuple(int(value[i : i + 2], 16) for i in (0, 2, 4))


def parse_optional_box(row: dict[str, str]) -> tuple[int, int, int, int] | None:
    keys = ["code_left", "code_top", "code_right", "code_bottom"]
    if not all(row.get(key, "").strip() for key in keys):
        return None
    return tuple(int(row[key]) for key in keys)


def load_templates() -> list[PlateTemplate]:
    with METADATA_PATH.open(newline="") as file:
        rows = csv.DictReader(file)
        templates = []
        for row in rows:
            templates.append(
                PlateTemplate(
                    template=row["template"],
                    emirate=row["emirate"],
                    variant=row["variant"],
                    width=int(row["width"]),
                    height=int(row["height"]),
                    number_box=(
                        int(row["number_left"]),
                        int(row["number_top"]),
                        int(row["number_right"]),
                        int(row["number_bottom"]),
                    ),
                    number_color=parse_color(row["number_color"]),
                    code_box=parse_optional_box(row),
                    code_color=parse_color(row.get("code_color", ""), "#000000"),
                )
            )
    return templates


def resolve_template(
    templates: list[PlateTemplate], template: str | None, emirate: str | None, variant: str
) -> PlateTemplate:
    if template:
        normalized = template.replace("\\", "/")
        if not normalized.endswith(".png"):
            normalized = f"{normalized}.png"
        for item in templates:
            if item.template == normalized:
                return item
        raise SystemExit(f"Unknown template: {template}")

    emirate = (emirate or "Dubai").strip()
    for item in templates:
        if item.emirate.lower() == emirate.lower() and item.variant == variant:
            return item

    available = ", ".join(sorted({item.emirate for item in templates}))
    raise SystemExit(f"Unknown emirate/variant: {emirate}/{variant}. Available emirates: {available}")


def resolve_font(font_path: str | None) -> Path | None:
    if font_path:
        path = Path(font_path)
        return path if path.is_absolute() else ROOT / path

    for path in FONT_CANDIDATES:
        if path.exists():
            return path
    return None


def load_font(font_path: Path | None, size: int) -> ImageFont.ImageFont:
    if font_path is None:
        return ImageFont.load_default()
    return ImageFont.truetype(str(font_path), size)


def fit_font(
    draw: ImageDraw.ImageDraw, text: str, box: tuple[int, int, int, int], font_path: Path | None
) -> ImageFont.ImageFont:
    left, top, right, bottom = box
    max_width = right - left
    max_height = bottom - top
    start_size = max(8, int(max_height * 1.15))

    for size in range(start_size, 5, -1):
        font = load_font(font_path, size)
        bbox = draw.textbbox((0, 0), text, font=font)
        width = bbox[2] - bbox[0]
        height = bbox[3] - bbox[1]
        if width <= max_width and height <= max_height:
            return font

    return load_font(font_path, 6)


def draw_centered(
    image: Image.Image,
    text: str,
    box: tuple[int, int, int, int],
    color: tuple[int, int, int],
    font_path: Path | None,
) -> None:
    draw = ImageDraw.Draw(image)
    font = fit_font(draw, text, box, font_path)
    bbox = draw.textbbox((0, 0), text, font=font)
    text_width = bbox[2] - bbox[0]
    text_height = bbox[3] - bbox[1]
    left, top, right, bottom = box
    x = left + ((right - left) - text_width) / 2 - bbox[0]
    y = top + ((bottom - top) - text_height) / 2 - bbox[1]
    draw.text((x, y), text, fill=color, font=font)


def draw_debug_boxes(image: Image.Image, plate: PlateTemplate) -> None:
    draw = ImageDraw.Draw(image)
    draw.rectangle(plate.number_box, outline=(255, 0, 0), width=1)
    if plate.code_box:
        draw.rectangle(plate.code_box, outline=(0, 96, 255), width=1)


def validate_number(number: str) -> None:
    if not number.isdigit():
        raise SystemExit("Plate number must contain digits only.")
    if len(number) > 5:
        raise SystemExit("UAE plate numbers are expected to be 1 to 5 digits.")


def render_plate(
    plate: PlateTemplate,
    number: str,
    code: str | None,
    output: Path,
    font_path: Path | None,
    debug_boxes: bool,
) -> None:
    image = Image.open(plate.path).convert("RGBA")
    if image.size != (plate.width, plate.height):
        raise SystemExit(
            f"{plate.template} is {image.size}, but metadata says {(plate.width, plate.height)}"
        )

    main_text = number if plate.code_box or not code else f"{code.upper()} {number}"
    draw_centered(image, main_text, plate.number_box, plate.number_color, font_path)

    if code and plate.code_box:
        draw_centered(image, code.upper(), plate.code_box, plate.code_color, font_path)

    if debug_boxes:
        draw_debug_boxes(image, plate)

    output.parent.mkdir(parents=True, exist_ok=True)
    if output.suffix.lower() in {".jpg", ".jpeg"}:
        image.convert("RGB").save(output)
    else:
        image.save(output)


def print_templates(templates: list[PlateTemplate]) -> None:
    for item in templates:
        code = " code-box" if item.code_box else ""
        print(f"{item.template:32} {item.width:>3}x{item.height:<3} {item.number_box}{code}")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Generate UAE license plates from local templates.")
    parser.add_argument("--number", default="12345", help="Plate number, 1 to 5 digits.")
    parser.add_argument("--code", help="Optional emirate code/category, such as A, AA, 2, or 50.")
    parser.add_argument("--template", help="Template path from plates/, for example Dubai/1.png.")
    parser.add_argument("--emirate", default="Dubai", help="Emirate folder name, for example Abu_Dhabi.")
    parser.add_argument("--variant", default="1", help="Template variant number inside the emirate folder.")
    parser.add_argument("--output", default="output.png", help="Output image path.")
    parser.add_argument("--font", help="Optional TrueType/OpenType font path.")
    parser.add_argument("--list", action="store_true", help="List templates and text coordinates.")
    parser.add_argument("--debug-boxes", action="store_true", help="Draw metadata boxes on the output.")
    return parser


def main() -> None:
    args = build_parser().parse_args()
    templates = load_templates()

    if args.list:
        print_templates(templates)
        return

    validate_number(args.number)
    plate = resolve_template(templates, args.template, args.emirate, args.variant)
    render_plate(
        plate=plate,
        number=args.number,
        code=args.code,
        output=Path(args.output),
        font_path=resolve_font(args.font),
        debug_boxes=args.debug_boxes,
    )
    print(f"Wrote {args.output} from {plate.template}")


if __name__ == "__main__":
    main()
