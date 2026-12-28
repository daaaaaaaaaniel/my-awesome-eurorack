"""Components that are easy to misread, each with its module.

The old script once misread them (data/part_class_test.py, 61 cases). They are tests of the kinds in spec-post-beta.md: What kind of component is it?"""
from pathlib import Path
import sys
import unittest

sys.dont_write_bytecode = True
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from parts_table import Classifier

# module, footprint, reference, value, flat pads, drilled pads, other columns, expected.
# No pads: only the name is known, as in a BOM. No module: an ordinary example.
# `THT` or `SMD` alone: any component of the circuit that is soldered like this. With `THT`, it may not be a chip, because a THT chip decides
# more than other THT components.
CASES = [
    ('p314', 'w_via:VIA-0.7mm', 'V1', '', 0, 1, {}, 'not a component'),
    ('p381', 'SIL-1', 'P1', '', 0, 1, {}, 'not a component'),
    ('p363', 'Package_SIP:SIP3_11.6x8.5mm', 'U2', '', 0, 3, {}, 'THT'),
    ('p845', 'BluePill_breakouts:BluePill_STM32F103C', 'U2', '', 0, 40, {}, 'accessory'),
    ('p1080', 'martin', 'M15', 'AUDIO-JACKERTHENVAR-PJ398', 0, 4, {}, 'panel hardware THT'),
    ('p1089', 'Custom_Library:PLT20', 'FADE1', 'PTL20', 0, 6, {}, 'panel hardware THT'),
    ('p914', 'EurorackModularParts:3MMLED', 'D1', '', 0, 2, {}, 'panel hardware THT'),
    ('p917', 'EurorackModularParts:CASE-A_3216', 'C1', '', 2, 0, {}, 'SMD'),
    ('p853', 'boards:MA08-1', 'X2', '', 0, 8, {}, 'panel hardware THT'),
    ('p853', 'boards:DIL08', 'IC1', '6N138', 0, 8, {}, 'chip THT'),
    ('p401', 'Teensy_3_and_LC_Series_Boards_v1.4:TEENSY_3.0-3.2&LC_DIL', 'U1', '', 0, 33, {}, 'accessory'),
    ('p315', 'wirepad:SMD1,27-2,54', 'P1', '', 1, 0, {}, 'not a component'),
    ('p298', 'RPi_Pico:RPi_Pico_SMD_TH', 'U1', '', 43, 0, {}, 'accessory'),
    ('p1111', 'Library:SR410361N', 'U3', 'CA56-12EWA', 0, 12, {}, 'THT'),
    ('p850', 'PCM_Package_DIP_AKL:SMDIP-8_W9.53mm', 'U1', '6N137S1(TA)', 8, 0, {}, 'SMD'),
    ('', 'Package_DIP:DIP-8_W7.62mm_Socket', 'U1', 'TL072', 0, 8, {}, 'chip THT'),
    ('p305', 'raffilibkicad:QFN-24-4x4mm_Pitch0.5mm_handsolder_big_thermal_hole', 'U1', 'TPS65131', 25, 0, {}, 'chip SMD'),
    ('p179', 'Resistor 0.25W Through-Hole', 'R1', '100K', 0, 2, {}, 'THT'),
    ('p756', 'Resistor_THT:R_Axial_DIN0207_L6.3mm_D2.5mm_P10.16mm_Horizontal', 'R5', 'R-LED', 0, 2, {}, 'THT'),
    ('p11', 'Package_TO_SOT_SMD:SOT-23-6', 'U4', 'USBLC6-2SC6', 6, 0, {}, 'SMD'),
    ('p850', 'toepler_pro:SOT95P280X145-6N', 'U4', 'USBLC6-2SC6SOT23-6', 6, 0, {}, 'SMD'),
    ('p1096', 'Package_SO:TSSOP-28_4.4x9.7mm_P0.65mm', 'U1', 'PCA9635 LED DRIVER', 28, 0, {}, 'chip SMD'),
    ('p228', 'Alpha9mmPot', 'R1', '100k', 0, 5, {}, 'panel hardware THT'),
    ('p552', 'ElectricNoodleBox:ALPHA_RV09_9MMPOT', 'R1', 'B100K', 0, 5, {}, 'panel hardware THT'),
    ('p173', 'malekko main:SPDT-SUB', 'BANKSCALE-SW', 'submini-2T', 0, 3, {}, 'panel hardware THT'),
    ('p361', 'TomW:EVUF', 'R1', 'ALPHA-9MMF2A', 0, 3, {}, 'panel hardware THT'),
    ('p1090', 'GMSN:PB6149L', 'SWITCH1', 'PB6149L-5', 0, 6, {}, 'panel hardware THT'),
    ('p534', 'Shmoergh_Custom_Footprints:CUI_SJ1-3554NG', 'J1', '', 0, 4, {}, 'panel hardware THT'),
    ('p222', 'special:7SEG-13', 'X1', '', 0, 10, {}, 'panel hardware THT'),
    ('p919', 'jumper:SJ_2', 'SJ1', '', 3, 0, {}, 'not a component'),
    ('p761', 'Connector_PinHeader_2.54mm:PinHeader_1x02_P2.54mm_Vertical', 'JP1', '', 0, 2, {}, 'panel hardware THT'),
    ('p304', 'bourns:308', 'ATTEN', '10k', 0, 3, {}, 'panel hardware THT'),
    ('p303', 'bourns:91', 'RES', '10k', 0, 3, {}, 'panel hardware THT'),
    ('p304', 'Board-to-Board (rev17e):61300511121', 'JPWR', '', 0, 5, {}, 'panel hardware THT'),
    ('p312', 'Resistor_THT:R_Array_SIP9', 'RN1', '2.2K', 0, 9, {}, 'THT'),
    ('', 'MountingHole:MountingHole_3.2mm_M3', 'H1', '', 0, 2, {}, 'not a component'),
    ('p1187', 'SMDIP-4_W7.62mm', 'U2', 'LTV-817S', '', '', {}, 'SMD'),
    ('p1151', 'Package_DIP:SMDIP-6_W9.53mm', 'U1002', 'H11L1SR2M', 6, 0, {}, 'SMD'),
    ('', 'DIP-8_W7.62mm', 'U1', 'TL072', '', '', {}, 'chip THT'),
    ('p1258', 'USBPOWER45:R_0603_1608Metric', 'R117', '470k', 2, 0, {}, 'SMD'),
    ('p1252', 'MIDI:VQFN-20-1EP_3x3mm_P0.4mm_EP1.7x1.7mm', 'U1', 'ATtiny1616-MNR', 25, 0, {}, 'chip SMD'),
    ('p1252', 'MIDI:Jack_3.5mm_QingPu_WQP-PJ301M-12_Vertical', 'X6', '', 0, 3, {}, 'panel hardware THT'),
    ('p13', 'polyswitch:F0805', 'PF1', '', 2, 0, {}, 'SMD'),
    ('p1108', 'digikey-footprints:SOT-23-3', 'Q1', '', 3, 0, {}, 'SMD'),
    ('p1150', 'kat_eurorack:Joystick_RKJXV122400R', 'JS1', '', 0, 14, {}, 'panel hardware THT'),
    ('p1186', 'Personal:Seeeduino_XIAO_THT', 'U1', '', 0, 14, {}, 'accessory'),
    ('p03', 'Custom_Footprints:THONKICONN_hole', 'J3', '', 0, 3, {}, 'panel hardware THT'),
    ('p1217', 'Synth:RotaryEncoder_Alps_EC11E-Switch_Vertical_H20mm_CircularMountingHoles', 'SW1', '', 0, 7, {}, 'panel hardware THT'),
    ('p330', 'og-header:AVR_ICSP', 'POWER1', '', 0, 6, {}, 'panel hardware THT'),
    ('p1155', 'fm:I2S_PCM_5100_SOUNDCARD', 'U$2', '', 0, 15, {}, 'accessory'),
    ('p264', 'Package_TO_SOT_THT:TO-220-3_Vertical', 'U1', 'L7812', 0, 3, {}, 'THT'),
]

# The old cases left out what else is known about these components, and two of them don't occur like this: p381 has no `SIL-3`, and no jack
# of p534 is called `IN`. So these are the components as they are in the parts table.
FROM_PARTS_TABLE = [
    ('p381', 'SIL-4', 'P45', 'SWD', 0, 4, dict(description='Connecteur 4 pibs'), 'panel hardware THT'),
    ('p306', 'DIL12', 'DISP1', 'QDSP6064', 0, 12, {}, 'panel hardware THT'),
    ('p845', 'Library:andes_8_frontpcb', 'REF**', 'andes_8_frontpcb', 0, 0, {}, 'not a component'),
    ('p534', 'Shmoergh_Custom_Footprints:CUI_SJ1-3554NG', 'J_IO1', 'SJ1-3554NG', 0, 4,
     dict(description='3.5 mm Right-Angle Stereo Jack, 4 Pin PCB Mount, Isolated Ground'), 'panel hardware THT'),
    ('p1155', '255SB', 'QUANTISE', 'ON-OFF', 0, 3, {}, 'panel hardware THT'),
    ('p1177', 'benjiaomodular:Panel_6HP', 'REF**', 'Panel_6HP', 0, 1, dict(connected='no'), 'not a component'),
    ('p264', 'MojaBiblioteka:ALUMINIJUMSKI HLADNJAK TO-220_25', 'Heatsink', 'ALUMINIJUMSKI HLADNJAK TO-220/25', 0, 1,
     dict(connected='no'), 'not a component'),
]


class Kinds(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.classifier = Classifier()

    def check(self,module,footprint,reference,value,flat,drilled,more,expected):
        row = dict(footprint=footprint,value=value,flat_pads=str(flat),drilled_pads=str(drilled),**more)
        kind,soldered = self.classifier.identify(row,reference)[:2]
        name = f'{module} {reference} {footprint}'
        if expected in ('THT','SMD'):
            self.assertEqual(soldered,expected,name)
            self.assertNotIn(kind,('panel hardware','accessory','not a component')+(('chip',) if expected=='THT' else ()),name)
        elif expected in ('accessory','not a component'):
            self.assertEqual(kind,expected,name)
        else:
            self.assertEqual(f'{kind} {soldered}',expected,name)

    def test_cases_of_the_old_script(self):
        for case in CASES:
            with self.subTest(case[:3]):
                self.check(*case)

    def test_cases_with_the_parts_table(self):
        for case in FROM_PARTS_TABLE:
            with self.subTest(case[:3]):
                self.check(*case)

    # Known gaps, for the next version (phases.md: Kinds of components). When one is solved, its test reports an unexpected success.
    # Then the line `expectedFailure` goes away.
    @unittest.expectedFailure
    def test_gap_relay(self):
        self.check('p462','Relay_THT:Relay_DPDT_Panasonic_JW2','K1','JW2',0,8,{},'THT')

    @unittest.expectedFailure
    def test_gap_connector_named_by_its_library(self):
        self.check('p912','Connector-new:HW4-SMD-2.0-90D','I2C_HOST','',4,0,{},'panel hardware SMD')

    @unittest.expectedFailure
    def test_gap_single_pad_in_a_bom(self):
        self.check('p381','SIL-1','SIL-1','Val**','','',{},'not a component')

    @unittest.expectedFailure
    def test_gap_hole_of_a_pot(self):
        self.check('p312','Eurorack:Mech-Potentiometer-Hole_level','RV1','',0,2,{},'not a component')


if __name__ == '__main__':
    unittest.main()
