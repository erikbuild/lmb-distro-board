# ABOUTME: Checks the schematic connections, part numbers and input voltage limits against the design.
# ABOUTME: Also runs KiCad's electrical rule check on the project.

import csv
import json
import tempfile
import unittest
import xml.etree.ElementTree as ElementTree
from itertools import product
from pathlib import Path

from kicad_project import SCHEMATIC, run_kicad

NETS = {
    "VBUS": "J1.A4 J1.A9 J1.B4 J1.B9 F1.1",
    "FUSED": "F1.2 U1.5 C1.1 R3.1",
    "UVLO": "R3.2 R4.1 U1.1",
    "OVLO": "R4.2 R5.1 U1.2",
    "5V": "U1.6 Q1.1 Q1.2 Q1.3 C2.1 R6.1 J3.2 F11.1 F12.1 F13.1 F14.1 F15.1 F16.1 F17.1 F18.1",
    "LINK_IN": "J2.1 Q1.5 Q1.6 Q1.7 Q1.8",
    **{f"OUT{number}": f"F1{number}.2 J1{number}.1" for number in range(1, 9)},
    "CC1": "J1.A5 R1.1",
    "CC2": "J1.B5 R2.1",
    "DVDT": "U1.7 C3.1",
    "LED": "R6.2 D1.2",
    "GND": "J1.A1 J1.A12 J1.B1 J1.B12 J1.SH U1.4 U1.8 U1.9 Q1.4 J2.2 J3.1 "
           "J11.2 J12.2 J13.2 J14.2 J15.2 J16.2 J17.2 J18.2 R1.2 R2.2 R5.2 C1.2 C2.2 C3.2 D1.1",
}
UNCONNECTED_PINS = "U1.3 U1.10 J1.A6 J1.A7 J1.A8 J1.B6 J1.B7 J1.B8"

USB_SIDE_NETS = {"VBUS", "FUSED"}
BUS_SIDE_NETS = {"5V", "LINK_IN"} | {f"OUT{number}" for number in range(1, 9)}
TERMINALS = {"J2", "J3"} | {f"J1{number}" for number in range(1, 9)}

# Parts JLCPCB solders, as (value, footprint, LCSC number).
ASSEMBLED_PARTS = {
    "J1": ("TYPE-C-31-M-12", "Connector_USB:USB_C_Receptacle_HRO_TYPE-C-31-M-12", "C165948"),
    "U1": ("LM73100", "LMBDistroBoard:Texas_RPW0010A_VQFN-HR-10_2x2mm", "C3210761"),
    "Q1": ("AO4407A", "Package_SO:SOIC-8_3.9x4.9mm_P1.27mm", "C2841482"),
    **{f"F1{number}": ("0.35A", "Fuse:Fuse_1206_3216Metric", "C269114") for number in range(1, 9)},
    "R1": ("5.1k", "Resistor_SMD:R_0603_1608Metric", "C23186"),
    "R2": ("5.1k", "Resistor_SMD:R_0603_1608Metric", "C23186"),
    "R3": ("330k", "Resistor_SMD:R_0603_1608Metric", "C23137"),
    "R4": ("56k", "Resistor_SMD:R_0603_1608Metric", "C23206"),
    "R5": ("100k", "Resistor_SMD:R_0603_1608Metric", "C25803"),
    "R6": ("1k", "Resistor_SMD:R_0603_1608Metric", "C21190"),
    "C1": ("4.7uF", "Capacitor_SMD:C_0805_2012Metric", "C1779"),
    "C2": ("100uF", "Capacitor_SMD:C_1206_3216Metric", "C15008"),
    "C3": ("3.3nF", "Capacitor_SMD:C_0603_1608Metric", "C1613"),
    "D1": ("Green", "LED_SMD:LED_0603_1608Metric", "C12624"),
}

# LM73100 EN/UVLO and OVLO rising thresholds, and the tolerance of the resistors that divide the input.
THRESHOLDS = (1.183, 1.223)
RESISTOR_ERRORS = (0.99, 1.01)


def pins(text):
    return {tuple(pin.split(".")) for pin in text.split()}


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
        self.assertEqual({pin for pin in self.nets["5V"] if pin[0] in TERMINALS}, {("J3", "2")})

    def test_input_voltage_limits(self):
        def ohms(part):
            return float(self.netlist.findtext(f"components/comp[@ref='{part}']/value").removesuffix("k")) * 1000

        turn_on, cut_off = [], []
        for threshold, *errors in product(THRESHOLDS, *[RESISTOR_ERRORS] * 3):
            r3, r4, r5 = (ohms(part) * error for part, error in zip(("R3", "R4", "R5"), errors))
            turn_on.append(threshold * (r3 + r4 + r5) / (r4 + r5))
            cut_off.append(threshold * (r3 + r4 + r5) / r5)
        self.assertLess(max(turn_on), 4.2)
        self.assertGreater(min(cut_off), 5.5)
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
