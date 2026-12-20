#!/usr/bin/env python3
"""Regression cases for part_class.py: every misread found while building detector v27, with the row it came from.
Run after any change to part_class.py (python3 data/part_class_test.py); add a case for every new misread."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from part_class import classify
CASES = [   # name, ref, mount, pads, value, expected, row
    ("w_via:VIA-0.7mm", "V1", "tht", "1", "", "notpart", "p314"),
    ("SIL-1", "P1", "tht", "1", "", "notpart", "p381"),
    ("SIL-3", "X1", "tht", "3", "", "panel", "p381"),
    ("SparkFun-Displays:DIL12", "U1", "tht", "12", "", "panel", "p306"),
    ("Package_SIP:SIP3_11.6x8.5mm", "U2", "tht", "3", "", "tht_to", "p363"),
    ("BluePill_breakouts:BluePill_STM32F103C", "U2", "tht", "40", "", "panel", "p845"),
    ("Library:andes_8_frontpcb", "A1", "tht", "4", "", "notpart", "p845"),
    ("martin", "M15", "tht", "4", "AUDIO-JACKERTHENVAR-PJ398", "panel", "p1080"),
    ("Custom_Library:PLT20", "FADE1", "tht", "6", "PTL20", "panel", "p1089"),
    ("EurorackModularParts:3MMLED", "D1", "tht", "2", "", "panel", "p914"),
    ("EurorackModularParts:CASE-A_3216", "C1", "smd", "2", "", "smd", "p917"),
    ("boards:MA08-1", "X2", "tht", "8", "", "panel", "p853"),
    ("boards:DIL08", "IC1", "tht", "8", "6N138", "tht_ic", "p853"),
    ("Teensy_3_and_LC_Series_Boards_v1.4:TEENSY_3.0-3.2&LC_DIL", "U1", "tht", "33", "", "panel", "p401"),
    ("wirepad:SMD1,27-2,54", "P1", "smd", "1", "", "notpart", "p315"),
    ("RPi_Pico:RPi_Pico_SMD_TH", "U1", "smd", "43", "", "panel", "p298"),
    ("Library:SR410361N", "U3", "tht", "12", "CA56-12EWA", "tht", "p1111"),
    ("PCM_Package_DIP_AKL:SMDIP-8_W9.53mm", "U1", "smd", "8", "6N137S1(TA)", "smd", "p850"),
    ("Package_DIP:DIP-8_W7.62mm_Socket", "U1", "tht", "8", "TL072", "tht_ic", "socketed DIP"),
    ("raffilibkicad:QFN-24-4x4mm_Pitch0.5mm_handsolder_big_thermal_hole", "U1", "smd", "25", "TPS65131", "smd_ic", "p305"),
    ("Resistor 0.25W Through-Hole", "R1", "tht", "2", "100K", "tht", "p179"),
    ("Resistor_THT:R_Axial_DIN0207_L6.3mm_D2.5mm_P10.16mm_Horizontal", "R5", "tht", "2", "R-LED", "tht", "p756"),
    ("Package_TO_SOT_SMD:SOT-23-6", "U4", "smd", "6", "USBLC6-2SC6", "smd", "p11"),
    ("toepler_pro:SOT95P280X145-6N", "U4", "smd", "6", "USBLC6-2SC6SOT23-6", "smd", "p850"),
    ("Package_SO:TSSOP-28_4.4x9.7mm_P0.65mm", "U1", "smd", "28", "PCA9635 LED DRIVER", "smd_ic", "p1096"),
    ("Alpha9mmPot", "R1", "tht", "5", "100k", "panel", "p228"),
    ("ElectricNoodleBox:ALPHA_RV09_9MMPOT", "R1", "tht", "5", "B100K", "panel", "p552"),
    ("malekko main:SPDT-SUB", "BANKSCALE-SW", "tht", "3", "submini-2T", "panel", "p173"),
    ("TomW:EVUF", "R1", "tht", "3", "ALPHA-9MMF2A", "panel", "p361"),
    ("GMSN:PB6149L", "SWITCH1", "tht", "6", "PB6149L-5", "panel", "p1090"),
    ("Relay_THT:Relay_DPDT_Panasonic_JW2", "K1", "tht", "8", "JW2", "tht", "p462"),
    ("Shmoergh_Custom_Footprints:CUI_SJ1-3554NG", "J1", "tht", "4", "", "panel", "p534"),
    ("Shmoergh_Custom_Footprints:CUI_SJ1-3554NG", "IN", "tht", "4", "", "panel", "p534"),
    ("special:7SEG-13", "X1", "tht", "10", "", "panel", "p222"),
    ("jumper:SJ_2", "SJ1", "smd", "3", "", "notpart", "p919"),
    ("Connector_PinHeader_2.54mm:PinHeader_1x02_P2.54mm_Vertical", "JP1", "tht", "2", "", "panel", "p761"),
    ("bourns:308", "ATTEN", "tht", "3", "10k", "panel", "p304"),
    ("bourns:91", "RES", "tht", "3", "10k", "panel", "p303"),
    ("Board-to-Board (rev17e):61300511121", "JPWR", "tht", "5", "", "panel", "p304"),
    ("Resistor_THT:R_Array_SIP9", "RN1", "tht", "9", "2.2K", "tht", "p312"),
    ("MountingHole:MountingHole_3.2mm_M3", "H1", "tht", "2", "", "notpart", "holes"),
]
bad = [(c, g) for c in CASES if (g := classify(*c[:5])) != c[5]]
for c, g in bad: print(f"FAIL {c[6]}: {c[0]} {c[1]} [{c[4]}] -> {g}, expected {c[5]}")
print(f"{len(CASES) - len(bad)} of {len(CASES)} cases pass"); sys.exit(bool(bad))
