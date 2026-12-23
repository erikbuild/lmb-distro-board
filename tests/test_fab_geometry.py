# ABOUTME: Unit tests for the readers that turn fabrication files into comparable geometry.
# ABOUTME: Each test feeds a small hand-written file with known dimensions.

import math
import tempfile
import time
import unittest
from pathlib import Path

from fab_geometry import (
    Flash, Hole, Region, Stroke, connected_areas, contains, draw_pixels, extent, joined_pads, narrowed,
    read_drills, read_gerber, read_gerber_pads,
)

GERBER_HEADER = "%FSLAX46Y46*%\n%MOMM*%\n%LPD*%\nG01*\n"


class TemporaryFiles(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.directory = Path(directory.name)

    def write(self, name, content):
        path = self.directory / name
        path.write_bytes(content if isinstance(content, bytes) else content.encode())
        return path


class ReadGerber(TemporaryFiles):
    def read(self, body):
        return read_gerber(self.write("layer.gbr", GERBER_HEADER + body + "M02*\n"))

    def test_round_and_rectangular_flashes(self):
        shapes = self.read("%ADD10C,1.5*%\n%ADD11R,2.0X0.5*%\nD10*\nX1000000Y2000000D03*\nD11*\nX-3000000Y500000D03*\n")
        self.assertEqual(shapes, [Flash(1, 2, 1.5, 1.5, True), Flash(-3, 0.5, 2, 0.5, False)])

    def test_oval_flashes_are_strokes_with_round_ends(self):
        shapes = self.read("%ADD10O,2.0X0.5*%\n%ADD11O,1.0X3.0*%\nD10*\nX1000000Y2000000D03*\nD11*\nX0Y0D03*\n")
        self.assertEqual(shapes, [Stroke(0.25, 2, 1.75, 2, 0.5), Stroke(0, -1, 0, 1, 1)])

    def test_connected_strokes_share_end_points(self):
        shapes = self.read("%ADD10C,0.25*%\nD10*\nX0Y0D02*\nX1000000Y0D01*\nX1000000Y2000000D01*\n")
        self.assertEqual(shapes, [Stroke(0, 0, 1, 0, 0.25), Stroke(1, 0, 1, 2, 0.25)])

    def test_region(self):
        shapes = self.read("G36*\nX0Y0D02*\nX1000000Y0D01*\nX0Y1000000D01*\nX0Y0D01*\nG37*\n")
        self.assertEqual(shapes, [Region(((0, 0), (1, 0), (0, 1), (0, 0)))])

    def test_clockwise_and_counterclockwise_arcs_bulge_to_opposite_sides(self):
        half_circle = "G36*\nG01*\nX-1000000Y0D02*\nG75*\n%s*\nX1000000Y0I1000000J0D01*\nG01*\nX-1000000Y0D01*\nG37*\n"
        for command, expected in (("G02", (-1, 0, 1, 1)), ("G03", (-1, -1, 1, 0))):
            with self.subTest(command=command):
                region, = self.read(half_circle % command)
                for actual, wanted in zip(extent(region), expected):
                    self.assertAlmostEqual(actual, wanted, places=3)
                for x, y in region.points[:-1]:
                    self.assertAlmostEqual(x * x + y * y, 1, places=5)

    def test_pads_are_identified_by_part_and_pin(self):
        path = self.write("copper.gbr", GERBER_HEADER + "%ADD10C,1.0*%\nD10*\n"
                          "%TO.P,J1,2*%\nX1000000Y2000000D03*\n%TD*%\nX9000000Y9000000D03*\n"
                          "%TO.P,J1,MP*%\nX5000000Y0D03*\nX7000000Y0D03*\n"
                          "%TO.P,Q1,3,D*%\nG36*\nX0Y0D02*\nX4000000Y0D01*\nX4000000Y2000000D01*\nX0Y2000000D01*\nX0Y0D01*\nG37*\nM02*\n")
        pads = read_gerber_pads(path)
        self.assertEqual(pads[("J1", "2")], [Flash(1, 2, 1, 1, True)])
        self.assertEqual(pads[("J1", "MP")], [Flash(5, 0, 1, 1, True), Flash(7, 0, 1, 1, True)])
        self.assertEqual([extent(pad) for pad in pads[("Q1", "3")]], [(0, 0, 4, 2)])
        self.assertEqual(len(pads), 3)

    def test_unsupported_commands_are_reported(self):
        for body in ("G74*\n", "%LPC*%\n", "%AMThing*1,1,1,0,0*%\n"):
            with self.subTest(body=body), self.assertRaises(ValueError):
                self.read(body)

    def test_inch_files_are_reported(self):
        with self.assertRaises(ValueError):
            read_gerber(self.write("inch.gbr", "%FSLAX46Y46*%\n%MOIN*%\nM02*\n"))


class ReadDrills(TemporaryFiles):
    def test_hits_use_the_selected_tool(self):
        path = self.write("holes.drl", "M48\nMETRIC\nT1C0.9\nT2C1.1\n%\nG90\nG05\nT1\nX1.5Y2.0\nT2\nX3.0Y-4.0\nM30\n")
        self.assertEqual(read_drills(path), [Hole(1.5, 2, 0.9), Hole(3, -4, 1.1)])

    def test_slots_are_strokes_as_wide_as_the_tool(self):
        path = self.write("slots.drl", "M48\nMETRIC\nT1C0.6\n%\nG90\nG05\nT1\nX5.0Y-2.0G85X4.0Y-2.0\nG05\nM30\n")
        self.assertEqual(read_drills(path), [Stroke(5, -2, 4, -2, 0.6)])

    def test_unsupported_commands_are_reported(self):
        for command in ("X1.0", "G00X1.0Y1.0"):
            with self.subTest(command=command), self.assertRaises(ValueError):
                read_drills(self.write("route.drl", f"M48\nMETRIC\nT1C0.6\n%\nG05\nT1\n{command}\nM30\n"))

    def test_inch_files_are_reported(self):
        with self.assertRaises(ValueError):
            read_drills(self.write("inch.drl", "M48\nINCH\nM30\n"))


class Geometry(unittest.TestCase):
    def test_extent_includes_stroke_width(self):
        self.assertEqual(extent(Stroke(0, 0, 2, 0, 0.5)), (-0.25, -0.25, 2.25, 0.25))
        self.assertEqual(extent(Flash(1, 1, 2, 4, False)), (0, -1, 2, 3))
        self.assertEqual(extent(Region(((0, 0), (3, 1), (1, 2)))), (0, 0, 3, 2))

    def test_draw_pixels_places_y_up_geometry_on_a_y_down_grid(self):
        square = Flash(1.5, 8.5, 1, 1, False)
        self.assertEqual(draw_pixels([square], left=0, top=10, pixel_size=1), {(1, 1)})

    def test_draw_pixels_fills_regions_circles_and_strokes(self):
        triangle = Region(((0, 0), (10, 0), (0, 10), (0, 0)))
        self.assertAlmostEqual(len(draw_pixels([triangle], 0, 10, 0.1)), 5000, delta=60)
        self.assertAlmostEqual(len(draw_pixels([Flash(5, 5, 4, 4, True)], 0, 10, 0.1)), 1257, delta=15)
        self.assertAlmostEqual(len(draw_pixels([Stroke(2, 5, 8, 5, 1)], 0, 10, 0.1)), 679, delta=15)

    def test_connected_areas_join_only_at_shared_edges(self):
        areas = connected_areas({(0, 0), (1, 0), (2, 1), (5, 5)})
        self.assertEqual(sorted(map(sorted, areas)), [[(0, 0), (1, 0)], [(2, 1)], [(5, 5)]])

    def test_large_regions_are_drawn_quickly(self):
        # A 60 x 40 mm star-shaped zone, whose ragged edge has 2000 corners.
        corners = [(30 + 30 * reach * math.cos(angle), 20 + 20 * reach * math.sin(angle))
                   for step in range(2000)
                   for angle, reach in [(math.tau * step / 2000, 1 if step % 2 else 0.9)]]
        zone = Region(tuple(corners + corners[:1]))
        started = time.perf_counter()
        pixels = draw_pixels([zone], left=0, top=40, pixel_size=0.05)
        self.assertLess(time.perf_counter() - started, 2)
        for column in range(0, 1200, 23):
            for row in range(0, 800, 17):
                self.assertEqual((column, row) in pixels, contains(zone, (column + 0.5) * 0.05, 40 - (row + 0.5) * 0.05))

    def test_narrowing_cuts_a_thin_neck(self):
        dumbbell = [Flash(2, 2, 4, 4, False), Flash(8, 2, 4, 4, False), Stroke(2, 2, 8, 2, 1)]
        pixels = draw_pixels(dumbbell, left=0, top=4, pixel_size=0.05)
        for distance, expected in ((0.4, 1), (0.6, 2)):
            with self.subTest(distance=distance):
                self.assertEqual(len(connected_areas(narrowed(pixels, distance, 0.05))), expected)

    def test_narrowing_leaves_the_middle_of_a_square(self):
        square = draw_pixels([Flash(2, 2, 4, 4, False)], left=0, top=4, pixel_size=0.1)
        self.assertEqual(narrowed(square, 1, 0.1), draw_pixels([Flash(2, 2, 2, 2, False)], left=0, top=4, pixel_size=0.1))


class JoinedPads(unittest.TestCase):
    TOP = [(Flash(1, 1, 1, 1, False), ("R1", "1")), (Stroke(1, 1, 4, 1, 0.3), None), (Flash(4, 1, 0.6, 0.6, True), None),
           (Flash(1, 5, 1, 1, False), ("R1", "2"))]
    BOTTOM = [(Flash(4, 1, 0.6, 0.6, True), None), (Stroke(4, 1, 8, 1, 0.3), None), (Flash(8, 1, 1, 1, False), ("J1", "1"))]

    def test_a_plated_hole_joins_the_layers(self):
        separate = [{("R1", "1")}, {("R1", "2")}, {("J1", "1")}]
        joined = [{("R1", "1"), ("J1", "1")}, {("R1", "2")}]
        self.assertCountEqual(joined_pads([self.TOP, self.BOTTOM], [], 0.05), separate)
        self.assertCountEqual(joined_pads([self.TOP, self.BOTTOM], [Hole(4, 1, 0.3)], 0.05), joined)
        self.assertCountEqual(joined_pads([self.TOP, self.BOTTOM], [Stroke(3.9, 1, 4.1, 1, 0.2)], 0.05), joined)

    def test_copper_without_a_pad_is_an_empty_group(self):
        self.assertCountEqual(joined_pads([self.TOP, [(Flash(20, 20, 1, 1, False), None)]], [], 0.05),
                              [{("R1", "1")}, {("R1", "2")}, set()])


if __name__ == "__main__":
    unittest.main()
