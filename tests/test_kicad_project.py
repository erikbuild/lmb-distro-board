# ABOUTME: Unit tests for reading labels out of a KiCad board file, and for reading its design rule report.
# ABOUTME: Uses a small hand-written board with known positions.

import base64
import json
import tempfile
import unittest
from pathlib import Path

from kicad_project import overlapping_silkscreen, read_board_texts, read_open_hardware_logos

BOARD = """(kicad_pcb
	(setup
		(aux_axis_origin 100 80)
	)
	(footprint "lib:part"
		(property "Reference" "R1"
			(at 1 2 0)
			(layer "F.SilkS")
		)
	)
	(gr_text "IN"
		(at 104.5 77 90)
		(layer "F.SilkS")
	)
	(gr_text "+"
		(at 101 82)
		(layer "B.SilkS")
	)
%s)
"""


def outlined_label(text, position, layer):
    """Returns a footprint that draws a label as outlines and records its text, as the label plugin writes it."""
    record = {"document": {"objects": [{"kind": "shape"}, {"kind": "text", "text": text}], "output_layer": layer}}
    field = base64.b64encode(json.dumps(record).encode()).decode()
    return (f'\t(footprint "label"\n\t\t(layer "F.Cu")\n\t\t(at {position})\n'
            f'\t\t(property "Reference" "label"\n\t\t\t(at 0 0 0)\n\t\t\t(layer "F.SilkS")\n\t\t)\n'
            f'\t\t(property "KOBEE_STUDIO_DATA" "{field}"\n\t\t\t(at 0 0 0)\n\t\t\t(layer "F.SilkS")\n\t\t)\n'
            f'\t\t(fp_poly\n\t\t\t(pts\n\t\t\t\t(xy 0 0) (xy 1 0) (xy 1 1)\n\t\t\t)\n\t\t\t(layer "{layer}")\n\t\t)\n\t)\n')


class ReadBoardTexts(unittest.TestCase):
    def read(self, extra=""):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "board.kicad_pcb"
            path.write_text(BOARD % extra)
            return read_board_texts(path)

    def test_positions_are_measured_like_the_fabrication_files(self):
        self.assertEqual(self.read(), [("IN", 4.5, 3, "F.SilkS"), ("+", 1, -2, "B.SilkS")])

    def test_a_text_that_cannot_be_read_is_reported(self):
        with self.assertRaises(ValueError):
            self.read('\t(gr_text "OUT"\n\t\t(layer "F.SilkS")\n\t)\n')

    def test_a_label_drawn_as_outlines_is_read_from_its_footprint(self):
        self.assertEqual(self.read(outlined_label("OUT >", "106 77.5", "B.SilkS"))[2:], [("OUT >", 6, 2.5, "B.SilkS")])

    def test_a_label_with_several_lines_keeps_them(self):
        self.assertEqual(self.read(outlined_label("LMB\nDISTRO", "101 81 90", "F.SilkS"))[2:], [("LMB\nDISTRO", 1, -1, "F.SilkS")])

    def test_a_label_that_cannot_be_read_is_reported(self):
        with self.assertRaises(ValueError):
            self.read(outlined_label("OUT >", "106 77.5", "B.SilkS").replace("(at 106 77.5)", ""))


class ReadOpenHardwareLogos(unittest.TestCase):
    def read(self, extra=""):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "board.kicad_pcb"
            path.write_text(BOARD % extra)
            return read_open_hardware_logos(path)

    def test_a_board_without_the_logo_has_none(self):
        self.assertEqual(self.read(), [])

    def test_the_logo_is_found_with_its_side_and_position(self):
        logo = ('\t(footprint "Symbol:OSHW-Symbol_6.7x6mm_SilkScreen"\n\t\t(layer "B.Cu")\n\t\t(uuid "1")\n'
                '\t\t(at 110 70 180)\n\t\t(property "Reference" "LOGO1"\n\t\t\t(at 0 0 0)\n\t\t)\n\t)\n')
        self.assertEqual(self.read(logo), [(10, 10, "B.Cu")])


def violation(kind, *descriptions):
    """Returns a design rule violation as KiCad reports it."""
    return {"type": kind, "severity": "warning", "items": [{"description": description} for description in descriptions]}


class OverlappingSilkscreen(unittest.TestCase):
    def test_names_the_parts_whose_silkscreen_overlaps(self):
        overlap = violation("silk_overlap", "Polygon of label-1 on F.Silkscreen", "Segment of D1 on F.Silkscreen")
        self.assertEqual(overlapping_silkscreen(overlap), {"label-1", "D1"})

    def test_names_nothing_for_another_kind_of_violation(self):
        clearance = violation("clearance", "Polygon of label-1 on F.Silkscreen", "Segment of D1 on F.Silkscreen")
        self.assertEqual(overlapping_silkscreen(clearance), set())

    def test_names_nothing_when_silkscreen_covers_something_else(self):
        for other in ("Pad 1 [GND] of D1 on F.Cu", "Text 'IN' on F.Silkscreen"):
            with self.subTest(other=other):
                overlap = violation("silk_overlap", "Polygon of label-1 on F.Silkscreen", other)
                self.assertEqual(overlapping_silkscreen(overlap), set())


if __name__ == "__main__":
    unittest.main()
