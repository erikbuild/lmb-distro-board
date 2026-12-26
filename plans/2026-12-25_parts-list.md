# Parts list and datasheet links

**Goal:** Make the third-party parts easy to see for a reviewer of the OSHWA application, and point each datasheet field at the part that is fitted.

**Branch:** `wip/parts-list`. One commit, with Erik's approval.

## Steps

- [x] **Tests first:** `tests/test_parts_list.py` checks that the README lists every part of the schematic once with its LCSC number, and that a datasheet link in the schematic is the one the README gives.
- [x] **README:** a Parts section with maker, part number, LCSC number and datasheet link for each part. Makers and part numbers come from LCSC's records for each LCSC number, looked up on 2026-12-25. The Keystone and Texas Instruments links go to the makers' own files.
- [x] **Schematic and board:** the datasheet field of Q1 and Q2 links to the IRF7404, whose symbol they use, and J1's links to the USB-C specification. Change all three to the fitted part's datasheet, in both files so they stay in step.
- [x] **Run every test.** The production files do not change: a fresh export of the edited board matches the files in `production/`.

## Found on the way

- LCSC C2841482 is UMW's AO4407A, not Alpha and Omega's. Its datasheet gives at most 18.5 mΩ at a gate voltage of −4.5 V.
- Phoenix Contact's site refuses automated requests, so the terminal block's datasheet link could not be opened from here. Erik should click it once.
