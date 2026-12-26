# ABOUTME: Locates the KiCad project and runs kicad-cli on it for the tests.
# ABOUTME: Exports the same gerber and drill files that would be sent to a board house.

import base64
import json
import os
import re
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BOARD = Path(os.environ.get("LMB_DISTRO_BOARD", ROOT / "LMBDistroBoard.kicad_pcb"))
SCHEMATIC = ROOT / "LMBDistroBoard.kicad_sch"
KICAD_CLI = os.environ.get("KICAD_CLI", "/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli")

GERBER_LAYERS = ("F.Cu", "B.Cu", "F.Mask", "B.Mask", "F.SilkS", "B.SilkS", "Edge.Cuts")
FILE_LAYER_NAMES = {"F.SilkS": "F.Silkscreen", "B.SilkS": "B.Silkscreen"}


def run_kicad(*arguments):
    result = subprocess.run([KICAD_CLI, *map(str, arguments)], capture_output=True, text=True)
    if result.returncode:
        raise RuntimeError(f"kicad-cli {' '.join(map(str, arguments))}\n{result.stdout}{result.stderr}")
    return result.stdout


def export_fabrication_files(directory, *gerber_options):
    """Writes gerbers and drills with the board's drill/place origin as (0, 0). Returns {layer: path}."""
    run_kicad("pcb", "export", "gerbers", "--layers", ",".join(GERBER_LAYERS), "--use-drill-file-origin",
              "--disable-aperture-macros", "--no-protel-ext", *gerber_options, "--output", f"{directory}/", BOARD)
    files = {layer: directory / f"{BOARD.stem}-{FILE_LAYER_NAMES.get(layer, layer).replace('.', '_')}.gbr"
             for layer in GERBER_LAYERS}
    run_kicad("pcb", "export", "drill", "--drill-origin", "plot", "--excellon-separate-th",
              "--output", f"{directory}/", BOARD)
    files["plated drills"] = directory / f"{BOARD.stem}-PTH.drl"
    files["unplated drills"] = directory / f"{BOARD.stem}-NPTH.drl"
    return files


def export_part_model(reference, directory):
    """Returns the 3D model's corner points as (x, y, z), with the board's drill/place origin as (0, 0)."""
    folder = directory / reference
    folder.mkdir()
    path = folder / "part.stl"
    run_kicad("pcb", "export", "stl", "--drill-origin", "--no-board-body", "--component-filter", reference,
              "--output", path, BOARD)
    return {tuple(map(float, line.split()[1:])) for line in path.read_text().splitlines()
            if line.split()[:1] == ["vertex"]}


def export_part_models(references, directory):
    """Returns {reference: corner points}. Each part gets its own folder, because exports sharing one mix up parts."""
    with ThreadPoolExecutor() as pool:
        return dict(zip(references, pool.map(lambda reference: export_part_model(reference, directory), references)))


def read_origin(board):
    """Returns the board's drill/place origin, which the fabrication files use as (0, 0)."""
    return tuple(map(float, re.search(r"\(aux_axis_origin ([-\d.]+) ([-\d.]+)\)", board).groups()))


def read_outlined_labels(board):
    """Returns (reference, text, x, y, layer) for the labels drawn as outlines.

    Each is a footprint that keeps its text in one of its fields.
    """
    labels = []
    for footprint in board.split("\n\t(footprint ")[1:]:
        record = re.search(r'\(property "KOBEE_STUDIO_DATA" "([^"]*)"', footprint)
        position = re.search(r"\n\t\t\(at ([-\d.]+) ([-\d.]+)", footprint)
        if record and position:
            reference = re.search(r'\(property "Reference" "([^"]*)"', footprint)[1]
            label = json.loads(base64.b64decode(record[1]))["document"]
            text = "\n".join(item["text"] for item in label["objects"] if item["kind"] == "text")
            labels.append((reference, text, *position.groups(), label["output_layer"]))
    return labels


def overlapping_silkscreen(violation):
    """Returns the parts whose silkscreen overlaps in a design rule violation. Empty for any other violation."""
    owners = [re.fullmatch(r"\w+ of (\S+) on [FB]\.Silkscreen", item["description"]) for item in violation["items"]]
    if violation["type"] != "silk_overlap" or not all(owners):
        return set()
    return {owner[1] for owner in owners}


def read_board_texts(path):
    """Returns the board's own texts as (text, x, y, layer), positioned like the fabrication files."""
    board = path.read_text()
    origin_x, origin_y = read_origin(board)
    texts = re.findall(r'\(gr_text "([^"]*)"\s+\(at ([-\d.]+) ([-\d.]+)(?: [-\d.]+)?\)\s+\(layer "([^"]+)"', board)
    labels = [label[1:] for label in read_outlined_labels(board)]
    if len(texts) != board.count("(gr_text ") or len(labels) != board.count('(property "KOBEE_STUDIO_DATA" '):
        raise ValueError(f"{path.name}: unsupported text format")
    return [(text, float(x) - origin_x, origin_y - float(y), layer) for text, x, y, layer in texts + labels]


def read_open_hardware_logos(path):
    """Returns the open source hardware logos on the board as (x, y, layer), positioned like the fabrication files."""
    board = path.read_text()
    origin_x, origin_y = read_origin(board)
    logos = re.findall(r'\(footprint "Symbol:OSHW-[^"]*"\s+\(layer "([^"]+)"\)\s+\(uuid "[^"]+"\)\s+\(at ([-\d.]+) ([-\d.]+)', board)
    return [(float(x) - origin_x, origin_y - float(y), layer) for layer, x, y in logos]


def export_footprint_copper(path, directory):
    """Returns a top copper gerber of one footprint alone, with its center at (0, 0)."""
    footprint = re.sub(r'\(property "Reference" "[^"]*"', '(property "Reference" "U1"', path.read_text())
    board = directory / "footprint.kicad_pcb"
    board.write_text('(kicad_pcb (version 20260206) (generator "tests") (general (thickness 1.6)) (paper "A4")\n'
                     '(layers (0 "F.Cu" signal) (2 "B.Cu" signal) (13 "F.Paste" user) (5 "F.SilkS" user)\n'
                     '(1 "F.Mask" user) (25 "Edge.Cuts" user) (31 "F.CrtYd" user) (35 "F.Fab" user))\n'
                     f'{footprint})\n')
    run_kicad("pcb", "export", "gerbers", "--layers", "F.Cu", "--disable-aperture-macros", "--no-protel-ext",
              "--output", f"{directory}/", board)
    return directory / "footprint-F_Cu.gbr"
