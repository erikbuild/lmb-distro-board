# ABOUTME: Checks the LM73100 footprint against the land pattern in TI's drawing 4225183.
# ABOUTME: Reads the pads from an exported gerber, which is what gets etched.

import tempfile
import unittest
from itertools import combinations
from pathlib import Path

from fab_geometry import Flash, draw_pixels, narrowed, read_gerber_pads
from kicad_project import ROOT, export_footprint_copper

FOOTPRINT = ROOT / "LMBDistroBoard.pretty" / "Texas_RPW0010A_VQFN-HR-10_2x2mm.kicad_mod"
PIXEL = 0.01

# The rounded corners, 0.05 mm in radius, cut less than this from the square ones below.
CORNER_CUT = 0.02


def bar(x, y, width, height):
    return Flash(x, y, width, height, False)


# In mm from the center, seen from above with y pointing up.
LAND_PATTERN = {
    "1": [bar(-0.9, 0.7, 0.6, 0.3), bar(-0.725, 0.875, 0.25, 0.65)],
    "2": [bar(-0.9, 0.225, 0.6, 0.25)],
    "3": [bar(-0.9, -0.225, 0.6, 0.25)],
    "4": [bar(-0.9, -0.7, 0.6, 0.3), bar(-0.725, -0.875, 0.25, 0.65)],
    "5": [bar(-0.25, 0, 0.3, 2.4)],
    "6": [bar(0.25, 0, 0.3, 2.4)],
    "7": [bar(0.9, -0.7, 0.6, 0.3), bar(0.725, -0.875, 0.25, 0.65)],
    "8": [bar(0.9, -0.225, 0.6, 0.25)],
    "9": [bar(0.9, 0.225, 0.6, 0.25)],
    "10": [bar(0.9, 0.7, 0.6, 0.3), bar(0.725, 0.875, 0.25, 0.65)],
}


class LandPattern(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with tempfile.TemporaryDirectory() as directory:
            pads = read_gerber_pads(export_footprint_copper(FOOTPRINT, Path(directory)))
        cls.pads = {pin: draw_pixels(shapes, 0, 0, PIXEL) for (_, pin), shapes in pads.items()}

    def test_pads_match_the_datasheet(self):
        self.assertEqual(set(self.pads), set(LAND_PATTERN))
        for pin, shapes in LAND_PATTERN.items():
            with self.subTest(pin=pin):
                expected = draw_pixels(shapes, 0, 0, PIXEL)
                self.assertEqual(self.pads[pin] - expected, set())
                self.assertEqual(narrowed(expected, CORNER_CUT, PIXEL) - self.pads[pin], set())

    def test_gaps_between_pads(self):
        for (first, first_pixels), (second, second_pixels) in combinations(self.pads.items(), 2):
            grown = {(column + across, row + down) for column, row in first_pixels
                     for across, down in ((18, 0), (-18, 0), (0, 18), (0, -18), (12, 12), (12, -12), (-12, 12), (-12, -12))}
            self.assertTrue(grown.isdisjoint(second_pixels), f"pads {first} and {second}")


if __name__ == "__main__":
    unittest.main()
