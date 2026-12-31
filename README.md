# LMB Distro Board

[![OSHWA certified, US002896](https://img.shields.io/badge/OSHWA%20certified-US002896-16855B)](https://certification.oshwa.org/us002896.html)
[![Licence, CERN-OHL-W v2](https://img.shields.io/badge/licence-CERN--OHL--W%20v2-6F42C1)](LICENSE)
[![KiCad 10](https://img.shields.io/badge/KiCad-10-314CB0?logo=kicad&logoColor=white)](#files)
[![Support Erik on Ko-fi](https://img.shields.io/badge/Support-Ko--fi-FF5E5B?logo=kofi&logoColor=white)](https://ko-fi.com/erikbuild)

| Front | Back |
|---|---|
| ![3D render of the front: USB-C and the IN terminal on the left, the fuse holder in the middle, outputs 1 to 4 along the top, 5 to 8 along the bottom, and the OUT terminal on the right](images/front.png) | ![Back of the board with the OSHWA certification mark US002896 and the open source hardware gear above the project address, author and licence](images/back.png) |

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
| `LMBDistroBoard.kicad_sym` | Symbol for U1, drawn from TI's datasheet |
| `LMBDistroBoard.pretty/` | Footprint for U1, drawn from TI's datasheet, and [OSHWA's silkscreen footprint](https://github.com/oshwa/certification-mark/tree/master/eda/kicad) |
| `LMBDistroBoard.3dshapes/` | 3D models of U1 and the USB-C connector, simplified shapes drawn for this project |
| `images/` | Board renders and the OSHWA certification mark |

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

## Parts

All parts are standard parts from other makers, with public datasheets. JLCPCB solders the ones with an LCSC number. The main fuse is a MINI blade fuse of any make.

| Parts | Maker and part number | LCSC | Datasheet |
|---|---|---|---|
| J1 | Korean Hroparts Elec TYPE-C-31-M-12, USB-C socket | C165948 | [datasheet](https://www.lcsc.com/datasheet/C165948.pdf) |
| F1 | Keystone 3568, holder for a MINI blade fuse | | [datasheet](https://www.keyelco.com/userAssets/file/K75p48.pdf) |
| U1 | Texas Instruments LM73100RPWR, one-way switch | C3210761 | [datasheet](https://www.ti.com/lit/ds/symlink/lm7310.pdf) |
| Q1, Q2 | UMW AO4407A, P-channel MOSFET | C2841482 | [datasheet](https://www.lcsc.com/datasheet/C2841482.pdf) |
| F11 to F18 | Brightking SMD1206B035TF/16, 0.35 A resettable fuse | C269114 | [datasheet](https://www.lcsc.com/datasheet/C269114.pdf) |
| J2, J3, J11 to J18 | Phoenix Contact 1985823, 2-way terminal block | | [datasheet](https://www.phoenixcontact.com/us/products/1985823/pdf) |
| R1, R2 | UNI-ROYAL 0603WAF5101T5E, 5.1 kΩ | C23186 | [datasheet](https://www.lcsc.com/datasheet/C23186.pdf) |
| R3 | UNI-ROYAL 0603WAF2003T5E, 200 kΩ | C25811 | [datasheet](https://www.lcsc.com/datasheet/C25811.pdf) |
| R4 | UNI-ROYAL 0603WAF3602T5E, 36 kΩ | C23147 | [datasheet](https://www.lcsc.com/datasheet/C23147.pdf) |
| R5 | UNI-ROYAL 0603WAF5602T5E, 56 kΩ | C23206 | [datasheet](https://www.lcsc.com/datasheet/C23206.pdf) |
| R6 | UNI-ROYAL 0603WAF1001T5E, 1 kΩ | C21190 | [datasheet](https://www.lcsc.com/datasheet/C21190.pdf) |
| C1 | Samsung CL21A475KAQNNNE, 4.7 µF 25 V | C1779 | [datasheet](https://www.lcsc.com/datasheet/C1779.pdf) |
| C2 | Samsung CL31A107MQHNNNE, 100 µF 6.3 V | C15008 | [datasheet](https://www.lcsc.com/datasheet/C15008.pdf) |
| C3 | Samsung CL10B332KB8NNNC, 3.3 nF 50 V | C1613 | [datasheet](https://www.lcsc.com/datasheet/C1613.pdf) |
| D1 | Hubei KENTO KT-0603B, blue LED | C2288 | [datasheet](https://www.lcsc.com/datasheet/C2288.pdf) |

## Updating the renders

```bash
/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli pcb render --quality user --perspective --rotate "'-20,0,-12'" --width 1600 --height 1100 --output images/front.png LMBDistroBoard.kicad_pcb
/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli pcb render --quality user --perspective --side bottom --rotate "'-20,0,12'" --width 1600 --height 1100 --output images/back.png LMBDistroBoard.kicad_pcb
```

## Certification

<a href="https://certification.oshwa.org/us002896.html"><img align="right" width="180" src="images/oshwa-US002896.svg" alt="Certified open source hardware, US002896"></a>

The Open Source Hardware Association (OSHWA) certified revision 2026.12.25 as open source hardware on 28 December 2026. The [mark](https://certification.oshwa.org/mark-usage.html) on the back shows the board's certification ID, [US002896](https://certification.oshwa.org/us002896.html).

## Licence

Copyright Erik Reynolds 2026.

This source describes Open Hardware and is licensed under the CERN-OHL-W v2.

You may redistribute and modify this source and make products using it under the terms of the [CERN-OHL-W v2](LICENSE). This source is distributed WITHOUT ANY EXPRESS OR IMPLIED WARRANTY, INCLUDING OF MERCHANTABILITY, SATISFACTORY QUALITY AND FITNESS FOR A PARTICULAR PURPOSE. Please see the CERN-OHL-W v2 for applicable conditions.

Source location: https://github.com/erikbuild/lmb-distro-board

## Third-party parts

The other symbols, footprints and 3D models are from the [KiCad libraries](https://www.kicad.org/libraries/license/), which are CC BY-SA 4.0 with an exception for designs that use them. This project is not affiliated with Light My Bricks, the LEGO Group, Phoenix Contact or Keystone.
