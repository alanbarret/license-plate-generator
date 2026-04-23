# UAE License Plate Generator

Generate UAE number plates from local plate templates.

The project now contains only UAE plate templates in `plates/`, grouped by emirate. The renderer reads `plates/plates.csv`, which stores each template's text coordinates and text color.

## Setup

```bash
python3 -m pip install -r requirements.txt
```

## Usage

Generate the default Dubai template:

```bash
python3 generate.py --number 12345 --code A --output output.png
```

Use a specific emirate and template variant:

```bash
python3 generate.py --emirate Abu_Dhabi --variant 1 --number 789 --code 2 --output abu_dhabi.png
```

Use an explicit template path:

```bash
python3 generate.py --template Sharjah/10.png --number 46222 --output sharjah.png
```

List every template and its text box:

```bash
python3 generate.py --list
```

Draw the metadata boxes while tuning a template:

```bash
python3 generate.py --template Dubai/1.png --number 12345 --code A --debug-boxes --output debug.png
```

## Metadata

`plates/plates.csv` contains:

- `template`: relative path under `plates/`
- `emirate` and `variant`: selection fields for the CLI
- `number_left`, `number_top`, `number_right`, `number_bottom`: text box for the plate number
- `number_color`: text color as hex
- optional `code_*` fields: separate code/category box for templates that have one

If a template has no separate code box, `--code` is rendered together with the number, such as `A 12345`.
