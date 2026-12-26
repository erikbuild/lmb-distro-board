# LMB distro board

| Front | Back |
|---|---|
| ![3D render of the front: USB-C and the IN terminal on the left, the fuse holder in the middle, outputs 1 to 4 along the top, 5 to 8 along the bottom, and the OUT terminal on the right](images/front.png) | ![3D render of the back: the project's address, the author and the licence are printed in a box](images/back.png) |

One USB-C power supply feeds eight runs of 5 V, each ending in an [LMB adapter board](https://github.com/erikbuild/lmb-adapter-board) that plugs into Light My Bricks lights. A second board can be linked on, so one supply feeds sixteen runs.

**This version has not been built or tested yet.**

## Wiring

- **Supply:** any USB-C supply that gives 5 V at 2 A or 3 A. The blue light comes on when the board has power.
- **Outputs 1 to 8:** + and − are printed next to each terminal. Each output has its own resettable fuse, rated 350 mA at room temperature and less when warm. Plan on 250 mA. After a short, unplug the supply for a few seconds to reset it.
- **Second board:** connect OUT on the first board to IN on the second, + to + and − to −, with 22 AWG wire or thicker. With the boards in a row the wires run straight across.

Either board can have the supply. The board carries 3 A in total, and that includes everything on a linked board. Each board stops current from flowing back out of its USB-C port, so two linked boards can also have a supply each.

If the link wires are swapped, only the board with the supply gets power. Nothing is damaged, as long as only one supply is plugged in.

## Main fuse

The holder takes a MINI blade fuse.

| Supply | Fuse |
|---|---|
| 2 A | 3 A |
| 3 A, used to the full | 4 A |

A 2 A fuse with a 2 A supply could blow in normal use, because fuses are normally loaded to about 75 % of their rating.

## Files

| Path | Contents |
|---|---|
| `LMBDistroBoard.kicad_pro` | The project. Open this in KiCad 10. |
| `LMBDistroBoard.kicad_sym`, `LMBDistroBoard.pretty/` | Symbol and footprint for U1, drawn from TI's datasheet |
| `LMBDistroBoard.3dshapes/` | 3D models of U1 and the USB-C connector, simplified shapes drawn for this project |
| `images/` | The renders above |

## Ordering assembled boards from JLCPCB

The board is 60 × 40 mm with two layers, and every part is on the top. The part numbers are in the `LCSC` field of each symbol, where the Fabrication Toolkit plugin finds them.

Keep the plugin's automatic translation option on, or Q1 and Q2 are exported turned by 90°. The plugin has no rotation rule for J1 and U1. Check these in JLCPCB's placement preview:

- **J1:** the opening faces the left edge.
- **U1:** pin 1 is at the top left, next to the small triangle.
- **Q1:** pin 1 is at the bottom right, next to the small triangle.
- **Q2:** pin 1 is at the top left, next to the small triangle.
- **D1:** the cathode, usually marked on the part, faces right. A turned LED stays dark.

JLCPCB does not solder these:

| Part | Quantity |
|---|---|
| Terminal block, Phoenix Contact 1985823 | 10 |
| Fuse holder, Keystone 3568 | 1 |
| MINI blade fuse, 3 A | 1 |

The openings of the terminal blocks face the edges of the board.

## Updating the renders

```bash
/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli pcb render --quality user --perspective --rotate "'-20,0,-12'" --width 1600 --height 1100 --output images/front.png LMBDistroBoard.kicad_pcb
/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli pcb render --quality user --perspective --side bottom --rotate "'-20,0,12'" --width 1600 --height 1100 --output images/back.png LMBDistroBoard.kicad_pcb
```

## Licence

Copyright Erik Reynolds 2026.

This source describes Open Hardware and is licensed under the CERN-OHL-W v2.

You may redistribute and modify this source and make products using it under the terms of the [CERN-OHL-W v2](LICENSE). This source is distributed WITHOUT ANY EXPRESS OR IMPLIED WARRANTY, INCLUDING OF MERCHANTABILITY, SATISFACTORY QUALITY AND FITNESS FOR A PARTICULAR PURPOSE. Please see the CERN-OHL-W v2 for applicable conditions.

Source location: https://github.com/erikbuild/lmb-distro-board

## Third-party parts

The other symbols, footprints and 3D models are from the [KiCad libraries](https://www.kicad.org/libraries/license/), which are CC BY-SA 4.0 with an exception for designs that use them. This project is not affiliated with Light My Bricks, the LEGO Group, Phoenix Contact or Keystone.
