"""Planted decoy parts and the spec sheets behind every datasheet PDF (B02).

The two new FOG decoys are added after the seeded generation (no shared RNG draws), so the
original data and the hero numbers are unchanged. Specs here are the ground truth B05 must extract.
"""
import config as C

SPEC_ATTRS = ["Gyro bias stability", "Angle random walk", "Accelerometer bias", "Sensing axes", "Mass",
              "Power", "Input voltage", "Connector", "Operating temperature", "Envelope", "Data interface", "Shock"]

HERO_SPEC = ["0.05 deg/hr", "0.012 deg/rt-hr", "50 ug", "3 gyro + 3 accel", "0.75 kg", "12 W", "28 VDC",
             "MIL-DTL-38999 Ser III 37-pin", "-54 to +85 C", "102 x 102 x 95 mm", "RS-422 @ 2 kHz", "100 g, 6 ms"]

# New decoys. Neither nomenclature contains "IMU-T7" or "Corvane", so the keyword search still finds nothing.
NEW_DECOYS = [
    dict(part_id="PRT-ORN-0090", program_id="ORION-TRK", part_number="ORN-NAV-1190",
         nomenclature="NAVIGATION UNIT, FOG, TACTICAL", supplier_part_number="HX-3300", cage="4HX19",
         supplier_name="Halvorsen Inertial", lead_time_weeks=38, unit_cost_usd=171_000.0, qty_on_hand=4,
         nsn=None, scd=None,
         # Identical to IMU-T7 except operating temperature: the "fails one spec" decoy.
         spec=HERO_SPEC[:8] + ["-40 to +70 C"] + HERO_SPEC[9:],
         why="Spec match except operating temperature (-40 to +70 C vs -54 to +85 C); no NSN, SCD, ECN or qualification."),
    dict(part_id="PRT-KCM-0090", program_id="KESTREL-CM", part_number="KCM-FOG-0790",
         nomenclature="INERTIAL UNIT, FOG, 3-AXIS", supplier_part_number="TQ-120", cage="7TQ55",
         supplier_name="Tarquin Sensors", lead_time_weeks=40, unit_cost_usd=188_000.0, qty_on_hand=3,
         nsn=None, scd=None,
         # Every spec within tolerance, but no paperwork: the "looks right, not approved" decoy.
         spec=HERO_SPEC[:4] + ["0.76 kg"] + HERO_SPEC[5:],
         why="All 12 specs within tolerance, but no NSN, SCD citation, ECN approval or qualification record."),
]

# Existing decoys (already in parts_master) and their datasheet specs.
OLD_DECOY_SPEC = {
    "PRT-KCM-0047": ["1.0 deg/hr", "0.15 deg/rt-hr", "500 ug", "3 gyro + 3 accel", "0.31 kg", "4 W", "28 VDC",
                     "Micro-D 25-pin", "-40 to +85 C", "64 x 64 x 48 mm", "RS-422 @ 400 Hz", "50 g, 11 ms"],
    "PRT-RAD-0066": ["10 deg/hr", "0.3 deg/rt-hr", "2 mg", "3 gyro + 3 accel", "0.18 kg", "2 W", "5-36 VDC",
                     "M12 8-pin", "-40 to +70 C", "50 x 50 x 32 mm", "CAN 2.0B", "30 g, 11 ms"],
}

# Each vendor labels specs its own way, so extraction has to map them to the 12 canonical attributes.
VENDOR_LABELS = {
    "corvane": ["Bias stability (1 sigma)", "Angle random walk", "Accel bias (1 sigma)", "Axes", "Weight", "Power draw",
                "Supply voltage", "Electrical connector", "Operating temp range", "Dimensions (L x W x H)", "Output", "Mechanical shock"],
    "generic": SPEC_ATTRS,
    "mems": ["Gyro in-run bias", "ARW", "Accelerometer bias", "Sensors", "Mass", "Power consumption", "Input power",
             "Connector", "Temperature, operating", "Size", "Interface", "Shock survival"],
}

DONOR_SPEC = HERO_SPEC[:4] + ["0.74 kg"] + HERO_SPEC[5:]  # NU-30B, matches the existing datasheet PDF

PART_SPEC_TRUTH = {C.HERO_PART_ID: HERO_SPEC, C.DONOR_PART_ID: DONOR_SPEC, **OLD_DECOY_SPEC, **{x["part_id"]: x["spec"] for x in NEW_DECOYS}}
