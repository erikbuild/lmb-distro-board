# ABOUTME: Unit tests for reading labels out of a KiCad board file.
# ABOUTME: Uses a small hand-written board with known positions.

import tempfile
import unittest
from pathlib import Path

from kicad_project import read_board_texts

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


if __name__ == "__main__":
    unittest.main()
