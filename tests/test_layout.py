# ABOUTME: Checks the board's size, terminal positions, labels and 3D models.
# ABOUTME: Reads positions from the exported fabrication files, with y pointing up.

import math
import tempfile
import unittest
import xml.etree.ElementTree as ElementTree
from collections import Counter
from pathlib import Path

from design import ASSEMBLED_PARTS, HAND_SOLDERED_PARTS, NETS, TERMINALS, pins
from fab_geometry import extent, read_drills, read_gerber, read_gerber_pads
from kicad_project import (
    BOARD, export_fabrication_files, export_part_models, read_board_texts, read_open_hardware_logos, run_kicad,
)

LARGEST_BOARD = (70, 50)

# Heights in the exported 3D models, in mm. The board's underside is at 0.
BOARD_TOP = 1.6
RESTING_HEIGHT = 0.2
LEG_DEPTH = 0.8

LABELED_PARTS = {"5V 3A MAX": "J1", "FUSE 3A": "F1", "> IN": "J2", "OUT >": "J3",
                 **{str(number): f"J1{number}" for number in range(1, 9)}}


def center(shapes):
    boxes = [extent(shape) for shape in shapes]
    return ((min(box[0] for box in boxes) + max(box[2] for box in boxes)) / 2,
            (min(box[1] for box in boxes) + max(box[3] for box in boxes)) / 2)


def is_inside(point, box):
    return box[0] <= point[0] <= box[2] and box[1] <= point[1] <= box[3]


class Layout(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with tempfile.TemporaryDirectory() as directory:
            files = export_fabrication_files(Path(directory))
            cls.edges = read_gerber(files["Edge.Cuts"])
            cls.pads = read_gerber_pads(files["F.Cu"])
            cls.holes = read_drills(files["plated drills"])
            cls.models = export_part_models(sorted(ASSEMBLED_PARTS.keys() | HAND_SOLDERED_PARTS), Path(directory))
        xs = [x for edge in cls.edges for x in (edge.x1, edge.x2)]
        ys = [y for edge in cls.edges for y in (edge.y1, edge.y2)]
        cls.outline = (min(xs), min(ys), max(xs), max(ys))
        cls.labels = [(text, (x, y)) for text, x, y, layer in read_board_texts(BOARD) if layer == "F.SilkS"]

    def pad_center(self, part, pin):
        return center(self.pads[part, pin])

    def part_center(self, part):
        return center([shape for (owner, _), shapes in self.pads.items() if owner == part for shape in shapes])

    def test_board_outline_is_closed(self):
        ends = Counter((round(x, 3), round(y, 3)) for edge in self.edges
                       for x, y in ((edge.x1, edge.y1), (edge.x2, edge.y2)))
        self.assertEqual({point: count for point, count in ends.items() if count != 2}, {})

    def test_board_size(self):
        width, height = self.outline[2] - self.outline[0], self.outline[3] - self.outline[1]
        self.assertTrue(10 <= width <= LARGEST_BOARD[0] and 10 <= height <= LARGEST_BOARD[1], (width, height))

    def test_link_terminals_line_up(self):
        for in_pin, out_pin in (("1", "2"), ("2", "1")):
            self.assertAlmostEqual(self.pad_center("J2", in_pin)[1], self.pad_center("J3", out_pin)[1], delta=0.01)

    def test_every_terminal_pin_is_labelled_with_its_polarity(self):
        signs = [(text, place) for text, place in self.labels if text in "+-"]
        self.assertEqual(len(signs), 2 * len(TERMINALS))
        for net, text in NETS.items():
            for part, pin in pins(text):
                if part in TERMINALS:
                    with self.subTest(part=part, pin=pin):
                        here = self.pad_center(part, pin)
                        nearest, _ = min(signs, key=lambda sign: math.dist(sign[1], here))
                        self.assertEqual(nearest, "-" if net == "GND" else "+")

    def test_outputs_and_ports_are_named(self):
        for text, part in LABELED_PARTS.items():
            with self.subTest(text=text):
                places = [place for label, place in self.labels if label == text]
                self.assertEqual(len(places), 1)
                candidates = TERMINALS if part in TERMINALS else {"J1", "F1"}
                self.assertEqual(min(candidates, key=lambda name: math.dist(self.part_center(name), places[0])), part)

    def test_labels_are_not_hidden_under_parts(self):
        for text, place in self.labels:
            self.assertTrue(is_inside(place, self.outline), f"{text} is off the board")
            for part, points in self.models.items():
                xs, ys, _ = zip(*points)
                self.assertFalse(is_inside(place, (min(xs), min(ys), max(xs), max(ys))), f"{text} is under {part}")

    def test_the_open_hardware_logo_is_on_the_back(self):
        logos = read_open_hardware_logos(BOARD)
        self.assertEqual([layer for _, _, layer in logos], ["B.Cu"])
        self.assertTrue(is_inside(logos[0][:2], self.outline))

    def test_oshwa_certification_id_is_printed_on_the_back(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "back.svg"
            run_kicad("pcb", "export", "svg", "--mode-single", "--layers", "B.SilkS",
                      "--exclude-drawing-sheet", "--output", path, BOARD)
            labels = [item.text for item in ElementTree.parse(path).findall(".//{*}text")]
        self.assertEqual(labels.count("US002896"), 1)

    def test_wire_openings_face_the_nearest_edge(self):
        for part in sorted(TERMINALS | {"J1"}):
            with self.subTest(part=part):
                x, y = self.part_center(part)
                distances = (x - self.outline[0], y - self.outline[1], self.outline[2] - x, self.outline[3] - y)
                side = distances.index(min(distances))
                axis, outermost, innermost = side % 2, *((min, max) if side < 2 else (max, min))
                positions = [round(point[axis], 2) for point in self.models[part]]
                # The face with the openings has more corners than the plain face opposite.
                self.assertGreater(positions.count(outermost(positions)), positions.count(innermost(positions)))

    def test_3d_models_rest_on_their_pads(self):
        for (part, pin), shapes in self.pads.items():
            for box in map(extent, shapes):
                heights = [z for x, y, z in self.models[part] if is_inside((x, y), box)]
                has_hole = any(is_inside(center([hole]) if hasattr(hole, "width") else (hole.x, hole.y), box) for hole in self.holes)
                with self.subTest(part=part, pin=pin):
                    if has_hole:
                        self.assertLess(min(heights, default=BOARD_TOP), BOARD_TOP - LEG_DEPTH, "no leg enters the hole")
                    else:
                        self.assertTrue(any(abs(z - BOARD_TOP) <= RESTING_HEIGHT for z in heights), "nothing rests on the pad")


if __name__ == "__main__":
    unittest.main()
