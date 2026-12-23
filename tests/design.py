# ABOUTME: The connections and parts the board is meant to have, shared by the tests.
# ABOUTME: Pins are written as part.pin, for example J1.A4.

NETS = {
    "VBUS": "J1.A4 J1.A9 J1.B4 J1.B9 F1.1",
    "FUSED": "F1.2 U1.5 C1.1 R3.1",
    "UVLO": "R3.2 R4.1 U1.1",
    "OVLO": "R4.2 R5.1 U1.2",
    "5V": "U1.6 Q1.1 Q1.2 Q1.3 Q2.1 Q2.2 Q2.3 C2.1 R6.1 F11.1 F12.1 F13.1 F14.1 F15.1 F16.1 F17.1 F18.1",
    "LINK_IN": "J2.1 Q1.5 Q1.6 Q1.7 Q1.8",
    "LINK_OUT": "J3.2 Q2.5 Q2.6 Q2.7 Q2.8",
    **{f"OUT{number}": f"F1{number}.2 J1{number}.1" for number in range(1, 9)},
    "CC1": "J1.A5 R1.1",
    "CC2": "J1.B5 R2.1",
    "DVDT": "U1.7 C3.1",
    "LED": "R6.2 D1.2",
    "GND": "J1.A1 J1.A12 J1.B1 J1.B12 J1.SH U1.4 U1.8 U1.9 Q1.4 Q2.4 J2.2 J3.1 "
           "J11.2 J12.2 J13.2 J14.2 J15.2 J16.2 J17.2 J18.2 R1.2 R2.2 R5.2 C1.2 C2.2 C3.2 D1.1",
}
UNCONNECTED_PINS = "U1.3 U1.10 J1.A6 J1.A7 J1.A8 J1.B6 J1.B7 J1.B8"

TERMINALS = {"J2", "J3"} | {f"J1{number}" for number in range(1, 9)}
HAND_SOLDERED_PARTS = TERMINALS | {"F1"}

# Parts JLCPCB solders, as (value, footprint, LCSC number).
ASSEMBLED_PARTS = {
    "J1": ("TYPE-C-31-M-12", "Connector_USB:USB_C_Receptacle_HRO_TYPE-C-31-M-12", "C165948"),
    "U1": ("LM73100", "LMBDistroBoard:Texas_RPW0010A_VQFN-HR-10_2x2mm", "C3210761"),
    "Q1": ("AO4407A", "Package_SO:SOIC-8_3.9x4.9mm_P1.27mm", "C2841482"),
    "Q2": ("AO4407A", "Package_SO:SOIC-8_3.9x4.9mm_P1.27mm", "C2841482"),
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


def pins(text):
    """Returns {(part, pin)} for a list of pins written like the ones above."""
    return {tuple(pin.split(".")) for pin in text.split()}
