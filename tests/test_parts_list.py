# ABOUTME: Checks the parts list in the README against the schematic.
# ABOUTME: Each part must appear once with its LCSC number, and a datasheet link in the schematic must be the listed one.

import re
import tempfile
import unittest
import xml.etree.ElementTree as ElementTree
from pathlib import Path

from kicad_project import ROOT, SCHEMATIC, run_kicad

README = ROOT / "README.md"

# Mounting holes are not parts to buy.
UNLISTED_PARTS = {"H1", "H2", "H3", "H4"}


def references(text):
    """Returns the parts named by text like "J2, J3, J11 to J18"."""
    names = []
    for item in text.split(", "):
        first, _, last = item.partition(" to ")
        prefix, start = re.fullmatch(r"([A-Z]+)(\d+)", first).groups()
        end = int(re.fullmatch(prefix + r"(\d+)", last)[1]) if last else int(start)
        names += [f"{prefix}{number}" for number in range(int(start), end + 1)]
    return names


def read_parts_list(path):
    """Returns [(part, LCSC number, datasheet link)] from the table under the README's Parts heading."""
    section = path.read_text().split("\n## Parts\n", 1)[1].split("\n## ", 1)[0]
    rows = [[cell.strip() for cell in line.strip("|").split("|")] for line in section.splitlines() if line.startswith("|")]
    parts = []
    for names, _, lcsc, datasheet in rows[2:]:
        link = re.fullmatch(r"\[datasheet\]\((\S+)\)", datasheet)[1]
        parts += [(name, lcsc, link) for name in references(names)]
    return parts


class PartsList(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "netlist.xml"
            run_kicad("sch", "export", "netlist", "--format", "kicadxml", "--output", path, SCHEMATIC)
            parts = ElementTree.parse(path).getroot().findall("components/comp")
        cls.lcsc_numbers = {part.get("ref"): part.findtext("fields/field[@name='LCSC']") or "" for part in parts}
        cls.datasheets = {part.get("ref"): part.findtext("datasheet") or "" for part in parts}
        cls.listed = read_parts_list(README)

    def test_every_part_is_listed_once_with_its_lcsc_number(self):
        expected = {part: number for part, number in self.lcsc_numbers.items() if part not in UNLISTED_PARTS}
        self.assertCountEqual([(part, number) for part, number, _ in self.listed], expected.items())

    def test_a_datasheet_link_in_the_schematic_is_the_listed_one(self):
        listed = {part: link for part, _, link in self.listed}
        for part, link in sorted(self.datasheets.items()):
            if link:
                with self.subTest(part=part):
                    self.assertEqual(link, listed[part])


if __name__ == "__main__":
    unittest.main()
