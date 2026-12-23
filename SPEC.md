# LMB distro board

**Status:** approved by Erik on 2026-12-23.

## Purpose

One USB-C power supply feeds eight two-wire runs of 5 V. Each run goes to an [LMB adapter board](https://github.com/erikbuild/lmb-adapter-board), which plugs into Light My Bricks lights. A second board can be linked on, so one supply feeds sixteen runs.

```
USB-C ── fuse ── one-way switch ──┬── 8 × (resettable fuse ── 2-way terminal) ── adapter boards
                                  │
     IN ── reversed-wire guard ───┼─── reversed-wire guard ── OUT
                                  │
                              power LED
```

## What Erik decided

- USB-C input for a supply of about 2 A.
- A fuse in a holder: Keystone 3568, on hand. It takes MINI blade fuses.
- Eight 2-way terminals: Phoenix Contact 1985823, on hand. These are fixed screw blocks, 3.81 mm pitch, side entry, 13.5 A, 16-30 AWG.
- IN and OUT to link two boards, with one supply feeding both.
- A blue power LED, instead of the green one first planned.
- Every board blocks current from flowing back out of its USB-C port. The boards are all identical and any one can be first.

## Requirements

1. With 5.0 V at the USB-C connector and 2 A in total, every output terminal has at least 4.5 V. This holds for one board with 250 mA on each output, and for two boards with 125 mA on each output.
2. The board carries 3 A in total, which is the most a USB-C supply gives at 5 V.
3. With power on the link, the USB-C port of an unplugged board has no 5 V on it.
4. Two linked boards with a supply plugged into each do not push current into each other's supply.
5. A short on one output does not blow the main fuse with a 2 A supply, and the output recovers once the short is removed and power is cycled.
6. Swapping the two link wires does not damage either board when one supply is plugged in.
7. Every terminal is labelled with its number and polarity.

## Design

Items marked † are Claude's choices. Change any of them.

| Function | Part | LCSC | Notes |
|---|---|---|---|
| USB-C connector † | HRO TYPE-C-31-M-12 | C165948 | 5.1 kΩ from each CC pin to ground, so a USB-C supply turns on its 5 V. Data pins are not used. |
| Main fuse holder | Keystone 3568 | on hand | First part after the USB-C connector. |
| Main fuse † | MINI blade, 3 A | buy | See below. |
| One-way switch † | TI LM73100 | C3210761 | Blocks reverse current even with its input unpowered. 45 mΩ at most, 5.5 A. Also cuts off above about 6 V. |
| Output fuses † | 1206 resettable, 0.35 A, Brightking SMD1206B035TF/16 | C269114 | One per output. 1.2 Ω at most, which requirement 1 depends on. |
| Reversed-wire guards † | AO4407A P-channel MOSFET, on IN and on OUT | C2841482 | The same circuit as Q1 on the adapter board, in a larger part. The one on OUT was added on 2026-12-23 after Erik approved this spec: without it, swapped link wires break requirement 6 when the supply is on the second board. |
| Terminals, IN and OUT † | Phoenix Contact 1985823 | on hand | The same part as the outputs, so 10 per board. |
| Power LED | Blue, 0603, on the 5 V bus | C2288 | Lit when the board has power from USB-C or from the link. |
| Bulk capacitor † | 100 µF, 1206, on the 5 V bus | C15008 | The USB-C side gets no more than 10 µF, which is the USB limit. |

### Fuses

**The main fuse should be 3 A, not 2 A.** Fuses are normally loaded to about 75 % of their rating, so a 2 A fuse could blow in normal use with a 2 A load. A 2 A supply will usually shut itself down before a 3 A fuse blows. The fuse matters when a larger supply is plugged in. To use a 3 A supply to the full, fit a 4 A fuse.

**The output fuses protect each run.** The connector on the adapter board is rated for 500 mA, and a fault on one run may never blow the main fuse. A 0.35 A resettable fuse trips fully at about 0.75 A. Between those two values it may take a long time or not trip, so it limits a fault but does not hold it below 500 mA. A 0.5 A part would only be sure to trip at 1 A.

### Link

- OUT on the first board goes to IN on the second. Use 22 AWG wire or thicker.
- The first board's fuse covers both boards.
- Either board can have the supply. Power also flows from the second board to the first.
- The guards do not help if the link wires are swapped while both boards have their own supply. The fuses or the supplies then have to cut off.

### Voltage at the terminals

Calculated for 5.0 V at the USB-C connector and 2 A in total. The link is 0.5 m of 20 AWG wire.

| | Best case | Worst case |
|---|---|---|
| One board, 250 mA on each output | 4.80 V | 4.51 V |
| Second of two boards, 125 mA on each output | 4.8 V | 4.6 V |

The wire to the lights takes more. One metre of 28 AWG two-wire cable loses about 0.1 V at 250 mA.

## Board †

- Two layers, all parts on the top side, about 60 × 40 mm. The final size comes from the layout, up to 70 × 50 mm.
- Four outputs along each long edge. USB-C and IN are on one short edge and OUT is on the other, so linked boards sit in a row.
- An M3 mounting hole in each corner.
- JLCPCB assembles the small surface-mount parts with its economic service. Erik solders the terminals and the fuse holder.

## Constraints

- KiCad 10. Footprints come from KiCad's libraries or are drawn for this project, so the design can be published like the adapter board.
- KiCad has no symbol or footprint for the LM73100. Both are drawn from TI's datasheet.

## Not included

- USB power delivery or any voltage other than 5 V.
- Switching, dimming or control of the lights.
- Reverse protection on the outputs, because each adapter board has its own.
- More than two linked boards. Nothing prevents it, but the total stays at 3 A.
- An enclosure.

## How it is checked

**Before ordering:** KiCad's electrical and design rule checks, plus tests of the exported files, as on the adapter board: the connections, polarity at every terminal, copper joining only the intended pads, part numbers, and board size.

**On the first boards:**

1. Load one output with 250 mA, then all eight, and measure the voltage at the terminals.
2. Link two boards with one supply. Check that the second USB-C port has no voltage on it.
3. Plug a supply into both linked boards.
4. Short one output, remove the short and cycle the power.
5. Swap the link wires with one supply plugged in and no lights connected.

## To confirm

- **The most current any one run will draw.** The spec assumes 250 mA. Above 350 mA the output fuses need to be larger.
- **The 75 % rule for the main fuse.** It is a common rule of thumb. Littelfuse's datasheet for MINI fuses could not be opened, so check it before ordering fuses.
- **The terminal block's fit.** KiCad's MKDS 1/2-3.81 footprint is listed for the green version, Phoenix 1727010. Check that a 1985823 has 3.81 mm between pins and a body of about 7.6 × 7.3 mm.
- **Stock on hand.** Each board needs ten terminal blocks and one fuse holder.
