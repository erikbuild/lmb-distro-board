# ABOUTME: Checks the schematic connections, part numbers and input voltage limits against the design.
# ABOUTME: Also runs KiCad's electrical rule check on the project.

import csv
import json
import tempfile
import unittest
import xml.etree.ElementTree as ElementTree
from itertools import product
from pathlib import Path

from design import ASSEMBLED_PARTS, NETS, TERMINALS, UNCONNECTED_PINS, pins
from kicad_project import SCHEMATIC, run_kicad

USB_SIDE_NETS = {"VBUS", "FUSED"}
BUS_SIDE_NETS = {"5V", "LINK_IN", "LINK_OUT"} | {f"OUT{number}" for number in range(1, 9)}

# LM73100 EN/UVLO and OVLO thresholds, and the tolerance of the resistors that divide the input.
RISING_THRESHOLDS = (1.183, 1.223)
FALLING_THRESHOLDS = (1.076, 1.116)
RESISTOR_ERRORS = (0.99, 1.01)


class Connections(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "netlist.xml"
            run_kicad("sch", "export", "netlist", "--format", "kicadxml", "--output", path, SCHEMATIC)
            cls.netlist = ElementTree.parse(path).getroot()
        nets = {net.get("name").lstrip("/"): {(node.get("ref"), node.get("pin")) for node in net.iter("node")}
                for net in cls.netlist.iter("net")}
        cls.unconnected = set().union(*(nodes for name, nodes in nets.items() if name.startswith("unconnected-")))
        cls.nets = {name: nodes for name, nodes in nets.items() if not name.startswith("unconnected-")}

    def test_nets_match_the_design(self):
        self.assertEqual(self.nets, {name: pins(text) for name, text in NETS.items()})
        self.assertEqual(self.unconnected, pins(UNCONNECTED_PINS))

    def test_only_u1_joins_the_usb_side_to_the_bus(self):
        def parts_on(names):
            return {part for name in names for part, _ in self.nets[name]}
        self.assertEqual(parts_on(USB_SIDE_NETS) & parts_on(BUS_SIDE_NETS), {"U1"})

    def test_every_output_has_its_own_fuse(self):
        for number in range(1, 9):
            self.assertEqual(self.nets[f"OUT{number}"], {(f"F1{number}", "2"), (f"J1{number}", "1")})

    def test_no_terminal_reaches_the_bus_directly(self):
        # Swapped link wires put -5 V on a terminal. U1's output can take only -0.3 V.
        self.assertEqual({part for part, _ in self.nets["5V"]} & TERMINALS, set())

    def test_input_voltage_limits(self):
        def ohms(part):
            return float(self.netlist.findtext(f"components/comp[@ref='{part}']/value").removesuffix("k")) * 1000

        turn_on, cut_off, recover = [], [], []
        for rising, falling, *errors in product(RISING_THRESHOLDS, FALLING_THRESHOLDS, *[RESISTOR_ERRORS] * 3):
            r3, r4, r5 = (ohms(part) * error for part, error in zip(("R3", "R4", "R5"), errors))
            turn_on.append(rising * (r3 + r4 + r5) / (r4 + r5))
            cut_off.append(rising * (r3 + r4 + r5) / r5)
            recover.append(falling * (r3 + r4 + r5) / r5)
        self.assertLess(max(turn_on), 4.2)
        # USB allows up to 5.5 V. U1 must accept that, also after a spike has made it cut off.
        self.assertGreater(min(recover), 5.5)
        self.assertLess(max(cut_off), 6.5)


class AssemblyParts(unittest.TestCase):
    def test_assembled_parts_have_lcsc_numbers_and_hand_soldered_parts_are_left_out(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "bom.csv"
            run_kicad("sch", "export", "bom", "--fields", "Reference,Value,Footprint,LCSC", "--output", path, SCHEMATIC)
            with path.open(newline="") as file:
                rows = list(csv.reader(file))[1:]
        self.assertEqual({reference: tuple(fields) for reference, *fields in rows}, ASSEMBLED_PARTS)


class RuleChecks(unittest.TestCase):
    def test_electrical_rules(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "report.json"
            run_kicad("sch", "erc", "--severity-all", "--format", "json", "--output", path, SCHEMATIC)
            report = json.loads(path.read_text())
        self.assertEqual([sheet["violations"] for sheet in report["sheets"]], [[]])


if __name__ == "__main__":
    unittest.main()
