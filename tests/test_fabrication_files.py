# ABOUTME: Checks the exported gerber and drill files, which are what a board house receives.
# ABOUTME: Traces the copper itself, so a wrong connection or a thin power path is caught without relying on net names.

import json
import tempfile
import unittest
from pathlib import Path

from design import NETS, UNCONNECTED_PINS, pins
from fab_geometry import (
    Flash, connected_areas, draw_pixels, extent, joined_pads, narrowed, read_drills, read_gerber_pads, read_labeled_gerber,
)
from kicad_project import BOARD, export_fabrication_files, overlapping_silkscreen, read_outlined_labels, run_kicad

PIXEL = 0.05

# At 3 A, 1.3 mm of 1 oz copper warms up by about 10 degrees C. Each output carries under 1 A.
HALF_POWER_WIDTH = 0.65
HALF_OUTPUT_WIDTH = 0.375

# Pads for wires have a gap around them on the ground layers, crossed by spokes.
SPOKE_LENGTH = 0.3

# Pads that must be joined by wide copper on one layer.
POWER_PATHS = {
    "F.Cu": ["F1.2 C1.1", "C2.1 Q1.1 Q1.2 Q1.3 Q2.1 Q2.2 Q2.3", "J2.1 Q1.5 Q1.6 Q1.7 Q1.8", "J3.2 Q2.5 Q2.6 Q2.7 Q2.8"],
    "B.Cu": ["J1.SH J2.2 J3.1 J11.2 J12.2 J13.2 J14.2 J15.2 J16.2 J17.2 J18.2"],
}
# J1's two power contacts are 0.6 mm wide and carry half of the current each, so wide copper starts further from them.
USB_PATH, USB_CONTACT_REACH = "J1.A4 J1.A9 F1.1", 0.6
# U1's strips leave between its corner pads, where nothing wider than 0.3 mm fits.
STRIP_EXIT = 0.5
OUTPUT_PATHS = [f"C2.1 F1{number}.1" for number in range(1, 9)] + [f"F1{number}.2 J1{number}.1" for number in range(1, 9)]

# A label that frames a part may touch that part's own outline. Both are silkscreen, so the board prints the same.
FRAMING_LABELS = {"5VDC": "D1"}


def near(shapes, distance):
    """Returns the pixels of the shapes' bounding boxes, widened by a distance."""
    boxes = [extent(shape) for shape in shapes]
    return draw_pixels([Flash((left + right) / 2, (bottom + top) / 2, right - left + 2 * distance, top - bottom + 2 * distance, False)
                        for left, bottom, right, top in boxes], 0, 0, PIXEL)


class RuleChecks(unittest.TestCase):
    def test_design_rules_and_schematic_parity(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "report.json"
            run_kicad("pcb", "drc", "--schematic-parity", "--severity-all", "--format", "json", "--output", path, BOARD)
            report = json.loads(path.read_text())
        accepted = [{reference, FRAMING_LABELS[text]} for reference, text, *_ in read_outlined_labels(BOARD.read_text())
                    if text in FRAMING_LABELS]
        report["violations"] = [item for item in report["violations"] if overlapping_silkscreen(item) not in accepted]
        for section in ("violations", "unconnected_items", "schematic_parity"):
            self.assertEqual([item["description"] for item in report[section]], [], section)


class Copper(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with tempfile.TemporaryDirectory() as directory:
            files = export_fabrication_files(Path(directory))
            cls.layers = {layer: read_labeled_gerber(files[layer]) for layer in ("F.Cu", "B.Cu")}
            cls.pads = {layer: read_gerber_pads(files[layer]) for layer in ("F.Cu", "B.Cu")}
            cls.holes = read_drills(files["plated drills"])
        cls.pixels = {layer: draw_pixels([shape for shape, _ in shapes], 0, 0, PIXEL) for layer, shapes in cls.layers.items()}

    def test_copper_joins_exactly_the_intended_pads(self):
        intended = [pins(text) for text in NETS.values()] + [{pin} for pin in pins(UNCONNECTED_PINS)]
        self.assertCountEqual(joined_pads(list(self.layers.values()), self.holes, PIXEL), intended)

    def test_copper_fill_is_up_to_date(self):
        # The export for ordering fills the zones again. It must not change what the other tests checked.
        with tempfile.TemporaryDirectory() as directory:
            files = export_fabrication_files(Path(directory), "--check-zones")
            for layer, shapes in self.layers.items():
                with self.subTest(layer=layer):
                    self.assertEqual(read_labeled_gerber(files[layer]), shapes)

    def assert_paths_are_wide(self, layer, paths, half_width, extra_reach=0.1):
        # Copper this wide keeps its middle when its edges are cut back, and the middle ends within that distance
        # of the pads.
        areas = connected_areas(narrowed(self.pixels[layer], half_width, PIXEL))
        reach = half_width + extra_reach
        for path in paths:
            with self.subTest(path=path, layer=layer):
                pads = [near(self.pads[layer][pad], reach) for pad in sorted(pins(path))]
                self.assertTrue(any(all(not area.isdisjoint(pad) for pad in pads) for area in areas))

    def test_power_path_is_wide(self):
        self.assert_paths_are_wide("F.Cu", POWER_PATHS["F.Cu"], HALF_POWER_WIDTH)

    def test_usb_power_path_is_wide(self):
        self.assert_paths_are_wide("F.Cu", [USB_PATH], HALF_POWER_WIDTH, USB_CONTACT_REACH)

    def test_ground_return_is_wide(self):
        self.assert_paths_are_wide("B.Cu", POWER_PATHS["B.Cu"], HALF_POWER_WIDTH, SPOKE_LENGTH + 0.2)

    def test_outputs_are_wide_enough(self):
        self.assert_paths_are_wide("F.Cu", OUTPUT_PATHS, HALF_OUTPUT_WIDTH)

    def test_wide_copper_reaches_both_ends_of_u1s_strips(self):
        areas = connected_areas(narrowed(self.pixels["F.Cu"], HALF_POWER_WIDTH, PIXEL))
        for strip, partner in (("5", ("C1", "1")), ("6", ("C2", "1"))):
            left, bottom, right, top = extent(self.pads["F.Cu"]["U1", strip][0])
            partner_pixels = near(self.pads["F.Cu"][partner], HALF_POWER_WIDTH + 0.1)
            for y in (bottom, top):
                with self.subTest(strip=strip, y=round(y, 2)):
                    end = near([Flash((left + right) / 2, y, 0, 0, False)], HALF_POWER_WIDTH + STRIP_EXIT)
                    self.assertTrue(any(not area.isdisjoint(end) and not area.isdisjoint(partner_pixels) for area in areas))

    def test_u1_carries_current_from_both_ends_of_its_strips(self):
        for strip, partner in (("5", ("F1", "2")), ("6", ("C2", "1"))):
            left, bottom, right, top = extent(self.pads["F.Cu"]["U1", strip][0])
            middle = Flash((left + right) / 2, (bottom + top) / 2, right - left + 0.1, top - bottom - 0.4, False)
            areas = connected_areas(self.pixels["F.Cu"] - draw_pixels([middle], 0, 0, PIXEL))
            partner_pixels = draw_pixels(self.pads["F.Cu"][partner], 0, 0, PIXEL)
            for y in (bottom + 0.1, top - 0.1):
                with self.subTest(strip=strip, y=round(y, 2)):
                    end = draw_pixels([Flash((left + right) / 2, y, 0.1, 0.1, False)], 0, 0, PIXEL)
                    self.assertTrue(any(not area.isdisjoint(end) and not area.isdisjoint(partner_pixels) for area in areas))


if __name__ == "__main__":
    unittest.main()
