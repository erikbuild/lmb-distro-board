# First Board Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A KiCad 10 project and production files for the distro board in `SPEC.md`, ready to order from JLCPCB.

**Architecture:** USB-C feeds a blade fuse, then an LM73100 one-way switch, then a 5 V bus. The bus feeds eight fused outputs, and IN and OUT join it through P-channel MOSFETs. Two layers: power zones and all parts on top, ground on the bottom.

**Tech Stack:** KiCad 10.0.8 (`kicad-cli`, `pcbnew`), Python 3 standard library for the tests.

**Spec:** `SPEC.md`

## Global Constraints

- 3 A in total. At 3 A, 1 oz outer copper needs 1.4 mm for a 10 °C rise.
- At least 4.5 V at every output with 5.0 V in and 2 A in total.
- Outline about 60 × 40 mm, never above 70 × 50 mm. Two layers, 1.6 mm, all parts on top.
- Footprints come from KiCad's libraries or are drawn here. Nothing marked "All rights reserved".
- Tests use only the Python standard library. Each code file starts with two `ABOUTME:` lines.
- Commits are plain messages with no trailers, on `wip/first-board`, and only with Erik's approval.
- No GitHub repo until Erik asks. `SPEC.md`, `plans/` and `tests/` stay out of anything published, as on the adapter board.

## Review Focus

1. **Straight wires between two boards side by side.** + must meet +. OUT is mirrored for this (Task 4 test).
2. **Something other than U1 joining the USB side to the bus.** That would put 5 V on an empty USB-C port (Task 2 test).
3. **A supply that gives more than 5.5 V.** U1 must cut off below 6.5 V, and never at a legal USB voltage (Task 2 test).
4. **A loose wire strand between neighbouring terminals.** Each output's + must sit behind its own fuse, with no terminal on the bare bus except OUT (Task 2 test).
5. **A thin copper neck in the 3 A path.** The netlist looks right but the board overheats (Task 5 test).

## Circuit

| Ref | Part | LCSC | Symbol, footprint |
|---|---|---|---|
| J1 | HRO TYPE-C-31-M-12 | C165948 | `Connector:USB_C_Receptacle_USB2.0_16P`, `Connector_USB:USB_C_Receptacle_HRO_TYPE-C-31-M-12` |
| F1 | Keystone 3568 with MINI 3 A fuse | on hand | `Device:Fuse`, `Fuse:Fuseholder_Blade_Mini_Keystone_3568` |
| U1 | LM73100RPWR | C3210761 | drawn here (Tasks 2 and 3) |
| Q1, Q2 | AO4407A | C2841482 | `Transistor_FET:IRF7404` (same pins), `Package_SO:SOIC-8_3.9x4.9mm_P1.27mm` |
| F11-F18 | 0.35 A resettable, SMD1206B035TF/16 | C269114 | `Device:Polyfuse`, `Fuse:Fuse_1206_3216Metric` |
| J2 IN, J3 OUT, J11-J18 | Phoenix 1985823 | on hand | `Connector:Screw_Terminal_01x02`, `TerminalBlock_Phoenix:TerminalBlock_Phoenix_MKDS-1-2-3.81_1x02_P3.81mm_Horizontal` |
| R1, R2 | 5.1 kΩ | C23186 | 0603 |
| R3 / R4 / R5 | 200 kΩ / 36 kΩ / 56 kΩ | C25811 / C23147 / C23206 | 0603 |
| R6 | 1 kΩ | C21190 | 0603 |
| C1 | 4.7 µF 25 V | C1779 | 0805 |
| C2 | 100 µF 6.3 V | C15008 | 1206 |
| C3 | 3.3 nF | C1613 | 0603 |
| D1 | blue LED, KT-0603B | C2288 | 0603 |
| H1-H4 | M3 hole | none | `MountingHole:MountingHole_3.2mm_M3` |

| Net | Pins |
|---|---|
| `VBUS` | J1 A4 A9 B4 B9, F1.1 |
| `FUSED` | F1.2, U1.5 (IN), C1.1, R3.1 |
| `UVLO` | R3.2, R4.1, U1.1 |
| `OVLO` | R4.2, R5.1, U1.2 |
| `5V` | U1.6 (OUT), Q1.1 Q1.2 Q1.3 and Q2.1 Q2.2 Q2.3 (source), C2.1, R6.1, F11.1 to F18.1 |
| `LINK_IN` | J2.1, Q1.5 to Q1.8 (drain) |
| `LINK_OUT` | J3.2, Q2.5 to Q2.8 (drain) |
| `OUT1` to `OUT8` | F11.2 and J11.1, to F18.2 and J18.1 |
| `CC1`, `CC2` | J1.A5 and R1.1, J1.B5 and R2.1 |
| `DVDT` | U1.7, C3.1 |
| `LED` | R6.2, D1.2 (anode) |
| `GND` | J1 A1 A12 B1 B12 SH, U1.4 (PGTH), U1.8, U1.9 (IMON), Q1.4 and Q2.4 (gate), J2.2, J3.1, J11.2 to J18.2, R1.2, R2.2, R5.2, C1.2, C2.2, C3.2, D1.1 |
| not connected | U1.3 (PG), U1.10 (DNC), J1 A6 A7 A8 B6 B7 B8 |

Q2 was added during the build. Without it, swapped link wires put −5 V on the first board's bus when the supply is on the second board, and U1's output tolerates −0.3 V.

Why these values, from the LM73100 datasheet:

- R3 to R5 turn U1 on at 3.8 V and cut it off at 6.3 V. With 1 % parts the cut-off is between 6.07 V and 6.48 V.
- After a cut-off, U1 comes back on only below a lower voltage, at least 5.52 V with these values. The first values, 330 kΩ, 56 kΩ and 100 kΩ, needed as little as 5.15 V, so a spike could have left the board off with a legal supply. The final review found this.
- C3 gives 0.6 V/ms, so charging 200 µF on two boards draws about 0.12 A.

## Placement

Millimetres from the top-left corner of a 60 × 40 mm outline, y down. Parts can move up to 2 mm to ease routing. The edges, the order and the J2-J3 alignment cannot change. Checked in a scratch file on 2026-12-23: no parts overlap, and every wire opening faces its edge.

| Part | x, y | Angle | Note |
|---|---|---|---|
| H1-H4 | (4, 4) (56, 4) (4, 36) (56, 36) | | |
| J1 | 3.7, 13.5 | 270 | Opening on the left edge |
| J2 IN | pin 1 at 4.4, 23.6 | 270 | Wires enter from the left |
| J3 OUT | pin 1 at 55.6, 27.4 | 90 | Wires enter from the right |
| J11-J14 | centers x 16.5, 25.5, 34.5, 43.5, pins at y 4.4 | 180 | Outputs 1-4, top edge |
| J15-J18 | same x, pins at y 35.6 | 0 | Outputs 5-8, bottom edge |
| F11-F14, F15-F18 | beside their terminals, y 10 and y 30 | 0 | |
| F1 | pin 1 at 14.5, 13.5 | 0 | |
| U1 | 32, 15 | 0 | IN strip faces F1 |
| Q1 | 14, 25.5 | 180 | Drain faces J2 |
| Q2 | 45.6, 23.6 | 0 | Drain faces J3 |
| C1, R3-R5 | left of U1 | | C1 closest |
| C3, C2 | right of U1 | | |
| D1, R6 | near 47, 15 | | |

Pin 1 is + on J2 and on every output, on the left when you face the wire openings. J3 is mirrored: pin 1 is −. So J2's + and J3's + are both at y 23.6, and straight wires between boards in a row are correct.

---

### Task 1: Project and test helpers

**Files:**
- Create: `.gitignore`, `LMBDistroBoard.kicad_pro`, `fp-lib-table`, `sym-lib-table`
- Create: `tests/fab_geometry.py`, `tests/kicad_project.py`, `tests/test_fab_geometry.py`, starting from the adapter board's files in `/Users/erik/Code/lmb-adapter-board/tests/`, without its Eagle reader

**Interfaces:**
- Consumes: the adapter board's `read_gerber`, `read_gerber_pads`, `read_drills`, `extent`, `draw_pixels`, `connected_areas`, `run_kicad`, `export_fabrication_files`, `export_part_model`
- Produces: the same functions, plus
  - `joined_pads(top_shapes, bottom_shapes, plated_holes, pads, pixel_size) -> list[set[(part, pin)]]`: pads joined through either layer and any plated hole
  - `narrowed(pixels, distance, pixel_size) -> set`: the pixels left after removing `distance` mm from every edge
  - `read_board_texts(path) -> list[(text, x, y, layer)]` in `kicad_project.py`

- [ ] **Step 1:** Copy the files and `.gitignore`. Change the project name to `LMBDistroBoard` and the environment override to `LMB_DISTRO_BOARD`.
- [ ] **Step 2: Write failing unit tests**

```python
def test_large_regions_are_drawn_quickly(self):
    # 60 x 40 mm with 2000 corners, in under 2 seconds, and the same pixels as testing each center

def test_a_plated_hole_joins_the_layers(self):
    # a pad on top and a pad on the bottom: separate without the hole, one group with it

def test_narrowing_cuts_a_thin_neck(self):
    # two 4 mm squares joined by a 1 mm neck: one area after 0.4 mm, two areas after 0.6 mm
```

- [ ] **Step 3:** Run `python3 -m unittest discover -s tests -v`. Expected: the three tests fail.
- [ ] **Step 4:** Implement. Fill regions row by row from edge crossings, because testing every pixel against a ground zone is too slow.
- [ ] **Step 5:** Run again. Expected: all pass.
- [ ] **Step 6:** Commit "Add the project and test helpers".

### Task 2: Schematic

**Files:**
- Create: `LMBDistroBoard.kicad_sch`, `LMBDistroBoard.kicad_sym` (LM73100)
- Test: `tests/test_circuit.py`

**Interfaces:**
- Produces: the references, nets, values and `LCSC` fields in the Circuit tables, used by every later task

- [ ] **Step 1: Write failing tests**

```python
def test_nets_match_the_plan(self):            # the whole net table above, exactly
def test_only_u1_joins_the_usb_side_to_the_bus(self):
    # parts with pins on both {VBUS, FUSED} and {5V, LINK_IN, OUT1..OUT8} == {"U1"}
def test_every_output_has_its_own_fuse(self):
    # OUTn holds exactly {F1n.2, J1n.1}; the only terminal pin on 5V is J3.2
def test_input_voltage_limits(self):
    # from the R3, R4, R5 values, 1 % tolerance and thresholds 1.183 to 1.223 V:
    # turn-on never above 4.2 V, cut-off never below 5.5 V or above 6.5 V
def test_assembled_parts_have_lcsc_numbers(self):
    # the parts list equals the Circuit table; J2, J3, J11-J18, F1 and H1-H4 are left out
def test_electrical_rules(self):               # no ERC violations at any severity
```

- [ ] **Step 2:** Run `python3 -m unittest discover -s tests -p test_circuit.py`. Expected: errors, because there is no schematic.
- [ ] **Step 3:** Draw the LM73100 symbol from datasheet table 5-1, with IN and OUT as power pins and PG as open collector.
- [ ] **Step 4:** Draw the schematic. Add no-connect marks and power flags on `VBUS` and `LINK_IN`. Add two notes: why the main fuse is 3 A, and why J3 is mirrored.
- [ ] **Step 5:** Run again. Expected: all pass. Export a PDF and read it.
- [ ] **Step 6:** Commit "Add the schematic".

### Task 3: LM73100 footprint and missing 3D models

**Files:**
- Create: `LMBDistroBoard.pretty/Texas_RPW0010A_VQFN-HR-10_2x2mm.kicad_mod`
- Create: `LMBDistroBoard.3dshapes/LM73100.step`, `LMBDistroBoard.3dshapes/USB_C_TYPE-C-31-M-12.step`
- Test: `tests/test_footprint.py`

Pads from TI drawing 4225183, page 50, in mm from the center with y up. The top view has pin 1 at the top left.

| Pads | Shape |
|---|---|
| 5 (IN), 6 (OUT) | 0.30 × 2.40 at x −0.25 and +0.25 |
| 2, 3 and 9, 8 | 0.60 × 0.25 at x −0.90 and +0.90, y +0.225 and −0.225 |
| 1, 4, 10, 7 | L-shaped: 0.60 × 0.30 at x ±0.90, y ±0.70, plus 0.25 × 0.65 at x ±0.725 reaching y ±1.20 |

- [ ] **Step 1: Write failing tests:** `test_pads_match_the_datasheet` compares the outline of all ten pads with the table to 0.01 mm. `test_gaps_between_pads` checks that no two pads are closer than 0.19 mm.
- [ ] **Step 2:** Run and see them fail. Draw the footprint. Paste follows page 51, with pads 5 and 6 split in two and 82 % covered.
- [ ] **Step 3:** Draw both 3D models as simple shapes. The chip is 2 × 2 × 1 mm. The USB-C shell takes its size from the footprint's fabrication outline and is 3.2 mm tall.
- [ ] **Step 4:** Run again. Expected: pass. Commit "Add the LM73100 footprint and 3D models".

### Task 4: Outline, placement and labels

**Files:**
- Create: `LMBDistroBoard.kicad_pcb`
- Test: `tests/test_layout.py`

- [ ] **Step 1: Write failing tests**

```python
def test_board_size(self):                      # closed outline, at most 70 x 50 mm, at least 10 x 10 mm
def test_link_terminals_line_up(self):
    # J2.1 and J3.2 (both +) at the same y within 0.01 mm; J2.2 and J3.1 (both -) likewise
def test_every_terminal_pin_is_labelled_with_its_polarity(self):
    # for J2, J3, J11-J18: the nearest "+" or "-" on F.SilkS is "+" for LINK_IN, 5V and OUTn, "-" for GND
def test_outputs_and_ports_are_named(self):     # "1" to "8", "IN", "OUT", "5V 3A MAX", "FUSE 3A" on F.SilkS
def test_wire_openings_face_the_nearest_edge(self):
def test_3d_models_rest_on_their_pads(self):    # every part, as on the adapter board
```

- [ ] **Step 2:** Run and see them fail. Create the board from the schematic and place the parts from the Placement table.
- [ ] **Step 3:** Add the outline with 2 mm rounded corners, and the labels. No text is smaller than 1 mm.
- [ ] **Step 4:** Run again. Expected: pass. Render from above and from both short edges, and look at the wire openings and the USB-C opening.
- [ ] **Step 5:** Send Erik the render. Commit "Place the parts".

### Task 5: Routing

**Files:**
- Modify: `LMBDistroBoard.kicad_pcb`, `LMBDistroBoard.kicad_pro` (net classes)
- Test: `tests/test_fabrication_files.py`

- [ ] **Step 1: Write failing tests**

```python
def test_design_rules_and_schematic_parity(self):   # no violations, nothing unconnected
def test_copper_joins_exactly_the_intended_pads(self):
    # joined_pads() of the exported gerbers equals the net table
def test_power_path_is_wide(self):
    # after narrowed(0.65 mm) the top copper still joins F1.2 to C1.1, C2.1 to Q1's and Q2's
    # source sides, J2.1 to Q1's drain side, and J3.2 to Q2's drain side
def test_outputs_are_wide_enough(self):             # tracks on OUT1 to OUT8 are at least 0.8 mm
```

- [ ] **Step 2:** Run and see them fail.
- [ ] **Step 3:** Pour `VBUS`, `FUSED`, `5V` and `LINK_IN` as top zones with solid pad connections, 0.2 mm clearance and 1.0 mm minimum width. Pour `GND` on the whole bottom and the rest of the top, with vias beside every ground pad that carries current.
- [ ] **Step 4:** Take U1's IN and OUT strips out at both ends with 0.3 mm tracks no longer than 0.5 mm, each ending in its zone. Nothing wider fits between the corner pads.
- [ ] **Step 5:** Keep C1, C3 and R3 to R5 beside U1, with their ground ends going straight to U1.8.
- [ ] **Step 6:** Run every test. Expected: all pass. Commit "Route the board".

### Task 6: Check that the tests catch mistakes

- [ ] **Step 1:** In scratch copies, make one mistake each and confirm that a test fails: J3 not mirrored, U1 bypassed by a track, Q1 turned around, F13 bypassed, a 0.8 mm neck in the `5V` zone, an open outline, two labels swapped.
- [ ] **Step 2:** Compare the layout with datasheet section 10.1, item by item.
- [ ] **Step 3:** Have a fresh reviewer check the schematic, board and exported files against `SPEC.md`. Fix what it finds and run every test again.

### Task 7: Production files and README

**Files:**
- Create: `README.md`, `images/board.png`, `fabrication-toolkit-options.json`
- Create, ignored by git: `production/`

- [ ] **Step 1:** Export with the Fabrication Toolkit plugin, using `--autoTranslate --autoFill --nonInteractive`. Check that the parts list and placement file hold only the parts JLCPCB assembles, and look up stock for each one again.
- [ ] **Step 2:** Check each part's rotation in the placement file against KiCad's. List the ones to look at in JLCPCB's preview: J1, U1, Q1 and D1.
- [ ] **Step 3:** Write the README: the render, what the board does, how to wire and link it, which fuse to fit, what Erik solders, and how to order. Leave the licence for Erik to choose.
- [ ] **Step 4:** Run every test. Commit "Add production notes and README".

### Task 8: Bench tests (Erik)

- [ ] Before ordering: measure a 1985823 (3.81 mm between pins, body about 7.6 × 7.3 mm) and check the MINI fuse datasheet for its continuous load limit.
- [ ] On the first boards: the five checks in `SPEC.md`, in order.
