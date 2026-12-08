"""Render the B02 document set as PDFs (all fictional): the IMU-T7 datasheet, 4 decoy datasheets, the ECN,
the FAIR and the receiving record. The NU-30B datasheet and the delay notice come from make_datasheet.py and
make_delay_notice.py.

Usage:  .venv/bin/python data_gen/make_docs.py    (writes data_gen/build/landing/docs/*.pdf; export_raw.py calls it)
"""
from datetime import date
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.units import inch
from reportlab.pdfgen import canvas

import config as C
import decoys as DC
import generate as G

OUT = Path(__file__).resolve().parent / "build" / "landing" / "docs"  # gitignored; dates roll with demo_today
W, H = letter
L, R = 0.65 * inch, W - 0.65 * inch
GREY = colors.HexColor("#5b6670")
FOOT = "FICTIONAL DOCUMENT FOR DEMONSTRATION. Export controlled under ITAR (22 CFR 120-130)."


def d(iso: str) -> date:
    return date.fromisoformat(iso) + C.SHIFT


def _wrap(c, x, y, text, width_chars=98, leading=13, font=("Helvetica", 9.5)):
    c.setFont(*font)
    line = ""
    for word in text.split():
        if len(line) + len(word) + 1 > width_chars:
            c.drawString(x, y, line)
            y -= leading
            line = word
        else:
            line = f"{line} {word}".strip()
    if line:
        c.drawString(x, y, line)
        y -= leading
    return y


def _letterhead(c, company, tagline, doc_kind, doc_ref, color):
    c.setFillColor(color)
    c.rect(0, H - 0.95 * inch, W, 0.95 * inch, fill=1, stroke=0)
    c.setFillColor(colors.white)
    c.setFont("Helvetica-Bold", 18)
    c.drawString(L, H - 0.5 * inch, company.upper())
    c.setFont("Helvetica", 9)
    c.drawString(L, H - 0.72 * inch, tagline)
    c.setFont("Helvetica-Bold", 10.5)
    c.drawRightString(R, H - 0.5 * inch, doc_kind)
    c.setFont("Helvetica", 8.5)
    c.drawRightString(R, H - 0.72 * inch, doc_ref)
    c.setFillColor(GREY)
    c.setFont("Helvetica", 7)
    c.drawString(L, 0.45 * inch, FOOT)
    c.setFillColor(colors.black)


def datasheet(fname, company, tagline, color, model, subtitle, intro, ids, labels, values):
    c = canvas.Canvas(str(OUT / fname), pagesize=letter)
    c.setTitle(f"{company} {model} datasheet")
    _letterhead(c, company, tagline, "PRODUCT DATASHEET", f"{model}  ·  Rev B  ·  Page 1 of 1", color)
    y = H - 1.45 * inch
    c.setFont("Helvetica-Bold", 22)
    c.drawString(L, y, model)
    c.setFont("Helvetica-Bold", 12)
    c.setFillColor(color)
    c.drawString(L, y - 0.28 * inch, subtitle)
    c.setFillColor(colors.black)
    y = _wrap(c, L, y - 0.6 * inch, intro)
    y -= 0.15 * inch
    c.setFont("Helvetica-Bold", 10)
    c.drawString(L, y, "IDENTIFICATION")
    y -= 0.2 * inch
    for k, v in ids:
        c.setFont("Helvetica", 9.5)
        c.setFillColor(GREY)
        c.drawString(L + 0.1 * inch, y, k)
        c.setFillColor(colors.black)
        c.drawString(L + 1.7 * inch, y, v)
        y -= 0.18 * inch
    y -= 0.2 * inch
    c.setFont("Helvetica-Bold", 10)
    c.drawString(L, y, "SPECIFICATIONS")
    y -= 0.08 * inch
    c.setStrokeColor(color)
    c.line(L, y, R, y)
    y -= 0.22 * inch
    for k, v in zip(labels, values):
        c.setFont("Helvetica", 9.5)
        c.drawString(L + 0.1 * inch, y, k)
        c.setFont("Helvetica-Bold", 9.5)
        c.drawRightString(R - 0.1 * inch, y, v)
        y -= 0.21 * inch
    c.showPage()
    c.save()
    return fname


def letter_doc(fname, company, tagline, color, kind, ref, title, fields, body):
    c = canvas.Canvas(str(OUT / fname), pagesize=letter)
    c.setTitle(title)
    _letterhead(c, company, tagline, kind, ref, color)
    y = H - 1.45 * inch
    c.setFont("Helvetica-Bold", 14)
    c.drawString(L, y, title)
    y -= 0.35 * inch
    for k, v in fields:
        c.setFont("Helvetica", 9.5)
        c.setFillColor(GREY)
        c.drawString(L, y, k)
        c.setFillColor(colors.black)
        c.drawString(L + 1.8 * inch, y, v)
        y -= 0.19 * inch
    y -= 0.2 * inch
    for para in body:
        y = _wrap(c, L, y, para) - 6
    c.showPage()
    c.save()
    return fname


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    parts = G.parts.set_index("part_id")
    sups = G.suppliers.set_index("supplier_id")
    made = []
    navy, slate, olive = colors.HexColor("#1d3557"), colors.HexColor("#3d4a5c"), colors.HexColor("#4a5d23")

    # Corvane IMU-T7 (CNV-T7-100): the hero part's own datasheet.
    made.append(datasheet(
        "Corvane_CNV-T7-100_Datasheet.pdf", "Corvane Navigation", "Nashua, NH  ·  CAGE 3KV71", colors.HexColor("#5a1f24"),
        "CNV-T7-100", "IMU-T7 Tactical Fiber-Optic Gyro IMU",
        "The CNV-T7-100 (IMU-T7) is a strapdown inertial measurement unit with three closed-loop fiber-optic gyros and "
        "three precision accelerometers, built for interceptor guidance sections.",
        [("Manufacturer P/N", "CNV-T7-100"), ("NSN", C.NSN), ("Built to", f"HDS SCD {C.SCD} Rev C"), ("Qualification", C.QTP)],
        DC.VENDOR_LABELS["corvane"], DC.HERO_SPEC))

    # Existing MEMS decoys.
    for pid, label in (("PRT-KCM-0047", "Navigation-grade MEMS IMU"), ("PRT-RAD-0066", "Industrial MEMS IMU")):
        p, s = parts.loc[pid], sups.loc[parts.loc[pid, "primary_supplier_id"]]
        made.append(datasheet(
            f"{s.supplier_name.replace(' ', '_')}_{p.supplier_part_number}_Datasheet.pdf", s.supplier_name,
            f"{s.hq_city}, {s.hq_state}  ·  CAGE {s.cage_code}", slate, p.supplier_part_number, label,
            f"The {p.supplier_part_number} is a compact MEMS inertial measurement unit for {label.split()[0].lower()} applications.",
            [("Manufacturer P/N", p.supplier_part_number)] + ([("NSN", p.nsn)] if isinstance(p.nsn, str) else []),
            DC.VENDOR_LABELS["mems"], DC.OLD_DECOY_SPEC[pid]))

    # New FOG decoys.
    for x in DC.NEW_DECOYS:
        made.append(datasheet(
            f"{x['supplier_name'].replace(' ', '_')}_{x['supplier_part_number']}_Datasheet.pdf", x["supplier_name"],
            f"CAGE {x['cage']}", olive, x["supplier_part_number"], "Tactical FOG Inertial Unit",
            f"The {x['supplier_part_number']} is a three-axis fiber-optic gyro inertial unit for tactical guidance.",
            [("Manufacturer P/N", x["supplier_part_number"])], DC.VENDOR_LABELS["generic"], x["spec"]))

    hds = ("Halcyon Defense Systems", "Engineering  ·  Configuration Management", navy)
    made.append(letter_doc(
        "ECN-24-0319.pdf", *hds, "ENGINEERING CHANGE NOTICE", "ECN-24-0319  ·  Class II",
        f"ECN-24-0319: Add second approved source to SCD {C.SCD}",
        [("Approved", f"{d('2024-09-12')}"), ("Affected drawing", f"{C.SCD} (IMU, tactical, fiber-optic gyro)"),
         ("Revision", "B to C"), ("Board", "Configuration Control Board")],
        [f"Source control drawing {C.SCD} is revised to Rev C to list two approved sources: (1) Corvane Navigation, "
         f"CAGE 3KV71, P/N CNV-T7-100; (2) Brightwater Inertial, CAGE 6BW42, P/N NU-30B.",
         f"Both sources are interchangeable for form, fit and function. Both are qualified to {C.QTP}."]))
    made.append(letter_doc(
        "FAIR-25-0412.pdf", "Halcyon Defense Systems", "Quality Assurance  ·  Tucson, AZ", navy,
        "FIRST ARTICLE INSPECTION (AS9102)", "FAIR 25-0412", "FAIR 25-0412: Brightwater NU-30B, TALON-SR",
        [("Part", "NU-30B, Brightwater Inertial, CAGE 6BW42"), ("Drawing", f"HDS SCD {C.SCD} Rev C"),
         ("Program", "TALON-SR"), ("Result", "ACCEPT")],
        ["62 of 62 characteristics accepted.",
         f"Functional acceptance per {C.QTP}: bias stability 0.041 deg/hr (requirement 0.05 deg/hr maximum)."]))
    made.append(letter_doc(
        "RCV-TSR-0724.pdf", "Halcyon Defense Systems", "Receiving Inspection  ·  Tucson, AZ", navy,
        "RECEIVING INSPECTION RECORD", "RCV-TSR-0724", "Receiving inspection: PO 4501-19734, 8x NU-30B",
        [("Received", f"{d('2026-07-24')}"), ("Quantity", "8"), ("Location", "TSR-BONDED-STORES-2")],
        ["CoC and ATP data packages complete.",
         # B08 (DECISIONS.md #34): no need date or work order here; both are masked cross-program fields.
         "Allocated to the TALON-SR Lot 5 guidance build."]))
    for f in made:
        print(OUT / f)


if __name__ == "__main__":
    main()
