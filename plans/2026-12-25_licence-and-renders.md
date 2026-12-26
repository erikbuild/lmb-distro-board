# Licence, production files and renders

**Goal:** Publish the board under the CERN-OHL-W v2, with production files and renders that match the labels Erik drew on 2026-12-25.

**Branch:** `wip/licence-and-renders`. Two commits, each with Erik's approval: the board edits with their tests, then the licence, README and renders.

## What changed on the board

Erik replaced four plain texts with labels drawn as outlines by the Kobee Studio plugin: `> IN`, `OUT >`, `5VDC` around D1, and `LMB DISTRO v2026.12.25`. A fifth label on the back gives the project's address, the author and the licence. Each label is a footprint that keeps its text in a `KOBEE_STUDIO_DATA` field.

## Steps

- [x] **Tests:** `read_board_texts` also returns the labels drawn as outlines, so the layout tests see them. The tests look for `> IN` and `OUT >` in place of `IN` and `OUT`.
- [x] **The `5VDC` label touches D1's silkscreen outline,** which gives 34 silkscreen clearance warnings. Erik decided on 2026-12-25 to keep the label as it is. The design rule test accepts silkscreen overlap between this label and D1, and nothing else.
- [x] **Erik, in KiCad:** set the revision to `v2026.12.25` and the date in the title block of the board and the schematic. The label on the back now reads "Licensed under CERN-OHL-W v2", as CERN's guide suggests.
- [x] **Licence:** `LICENSE` holds CERN's text of the CERN-OHL-W v2, unchanged. The README gets the notice from CERN's guide: copyright, licence, disclaimer and source location.
- [x] **Production files:** export with the Fabrication Toolkit plugin into `production/`, which git ignores.

  ```bash
  cd ~/Documents/KiCad/10.0/3rdparty/plugins
  /Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3 -B -m "com_github_bennymeg_JLC-Plugin-for-KiCad.cli" -p /Users/erik/Code/lmb-distro-board/LMBDistroBoard.kicad_pcb --autoTranslate --autoFill --nonInteractive
  ```

  Check that the parts list and placement file hold exactly the parts in `tests/design.py`, and that only the two silkscreen layers differ from an export of the last commit.
- [x] **Renders:** `images/front.png` and `images/back.png` replace `images/board.png`, with the commands in the README.
- [ ] **Run every test.** Erik commits, merges to `main` and pushes.
