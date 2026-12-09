"""Render the supplier delay notice attached to the hero email (EM-1001): a 1-page PDF (fictional)."""
from datetime import date, timedelta
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.units import inch
from reportlab.pdfgen import canvas

import config as C

OUT = Path(__file__).resolve().parents[1] / "assets" / "Corvane_Delay_Notice_4501-22817.pdf"
MAROON = colors.HexColor("#5a1f24")
RED = colors.HexColor("#b3261e")
GREY = colors.HexColor("#5b6670")
LIGHT = colors.HexColor("#f3f0ee")
W, H = letter
L = 0.7 * inch
R = W - 0.7 * inch

def d(iso: str) -> date:  # story date shifted to demo_today (same rule as generate.py)
    return date.fromisoformat(iso) + C.SHIFT


def dm(iso: str) -> str:  # "1 December"
    x = d(iso)
    return f"{x.day} {x:%B}"


ORIGINAL = d("2026-12-14")  # matches IMU_PROMISE in generate.py
REVISED = ORIGINAL + timedelta(days=C.DELAY_DAYS)


def main(out: Path = OUT):
    out.parent.mkdir(parents=True, exist_ok=True)
    c = canvas.Canvas(str(out), pagesize=letter)
    c.setTitle(f"Corvane Navigation - Supplier Delay Notice - PO {C.HERO_PO}")

    # Letterhead
    c.setFillColor(MAROON)
    c.rect(0, H - 1.0 * inch, W, 1.0 * inch, fill=1, stroke=0)
    c.setFillColor(colors.white)
    c.setFont("Helvetica-Bold", 19)
    c.drawString(L, H - 0.52 * inch, "CORVANE NAVIGATION")
    c.setFont("Helvetica", 9)
    c.drawString(L, H - 0.74 * inch, "Inertial systems  ·  14 Industrial Way, Nashua, NH 03062  ·  CAGE 4CV17")
    c.setFont("Helvetica-Bold", 11)
    c.drawRightString(R, H - 0.52 * inch, "SUPPLIER DELAY NOTICE")
    c.setFont("Helvetica", 9)
    c.drawRightString(R, H - 0.74 * inch, f"Notice CNV-DN-{C.TODAY.year}-114  ·  Page 1 of 1")

    # Addressing
    y = H - 1.45 * inch
    c.setFillColor(colors.black)
    c.setFont("Helvetica", 9.5)
    for label, value in [("Date", f"{C.TODAY.day} {C.TODAY:%B %Y}"), ("To", "Alex Morgan, Program Manager, Halcyon Defense Systems"),
                         ("From", "Mark Hollis, Director, Customer Programs"), ("Re", f"Revised ship date, PO {C.HERO_PO}")]:
        c.setFont("Helvetica-Bold", 9.5)
        c.drawString(L, y, f"{label}:")
        c.setFont("Helvetica", 9.5)
        c.drawString(L + 0.55 * inch, y, value)
        y -= 0.2 * inch

    # Status banner
    y -= 0.12 * inch
    c.setFillColor(colors.HexColor("#fbe9e7"))
    c.setStrokeColor(RED)
    c.rect(L, y - 0.42 * inch, R - L, 0.5 * inch, fill=1, stroke=1)
    c.setFillColor(RED)
    c.setFont("Helvetica-Bold", 12)
    c.drawString(L + 0.15 * inch, y - 0.24 * inch, f"SHIP DATE MOVES {C.DELAY_DAYS} DAYS:  {ORIGINAL:%d %b %Y}  ->  {REVISED:%d %b %Y}")
    y -= 0.75 * inch

    # Order details table
    rows = [
        ("Customer PO / line", f"{C.HERO_PO} / 10"),
        ("Corvane part", "CNV-T7-100  IMU-T7 inertial measurement unit"),
        ("Customer part", "VGP-IMU-T7  (VANGUARD program)"),
        ("Quantity affected", "8 units (entire line)"),
        ("Original ship date", f"{ORIGINAL:%d %B %Y}"),
        ("Revised ship date", f"{REVISED:%d %B %Y}"),
        ("Expedite possible", "No. Maximum recovery is about 4 days."),
        ("Finished-goods stock", "None of this configuration"),
    ]
    c.setFont("Helvetica-Bold", 10)
    c.setFillColor(MAROON)
    c.drawString(L, y, "ORDER DETAILS")
    y -= 0.12 * inch
    for i, (k, v) in enumerate(rows):
        if i % 2 == 0:
            c.setFillColor(LIGHT)
            c.rect(L, y - 0.2 * inch, R - L, 0.24 * inch, fill=1, stroke=0)
        c.setFillColor(GREY)
        c.setFont("Helvetica", 9.5)
        c.drawString(L + 0.1 * inch, y - 0.13 * inch, k)
        c.setFillColor(RED if k == "Revised ship date" else colors.black)
        c.setFont("Helvetica-Bold" if k == "Revised ship date" else "Helvetica", 9.5)
        c.drawString(L + 2.0 * inch, y - 0.13 * inch, v)
        y -= 0.24 * inch

    def para(title, lines):
        nonlocal y
        y -= 0.25 * inch
        c.setFont("Helvetica-Bold", 10)
        c.setFillColor(MAROON)
        c.drawString(L, y, title)
        c.setFont("Helvetica", 9.5)
        c.setFillColor(colors.black)
        for ln in lines:
            y -= 0.18 * inch
            c.drawString(L, y, ln)

    para("ROOT CAUSE", [
        "On Monday 30 November the fiber-optic gyro (FOG) coil winding line in Nashua went down after a failure",
        "in the precision winding spindle. The replacement spindle comes from a single overseas source. The line",
        "must be requalified before production restarts, which we expect to take about five weeks.",
    ])
    para("RECOVERY PLAN", [
        f"1.  Replacement spindle ordered {dm('2026-12-01')}; expected on site {dm('2026-12-21')}.",
        f"2.  Line requalification and first-article inspection: {dm('2027-01-04')} to {dm('2027-01-15')}.",
        f"3.  Build and acceptance test of the 8 units; ship {REVISED.day} {REVISED:%B %Y}.",
        "4.  Weekly status updates to Halcyon every Friday until shipment.",
    ])
    para("CUSTOMER ACTION REQUESTED", [
        "Please confirm receipt of this notice and advise whether partial shipments would help your schedule.",
    ])

    # Signature
    y -= 0.5 * inch
    c.setFont("Helvetica-Oblique", 13)
    c.drawString(L, y, "Mark Hollis")
    c.setFont("Helvetica", 9.5)
    c.drawString(L, y - 0.2 * inch, "Director, Customer Programs  ·  m.hollis@corvane-nav.example  ·  (603) 555-0148")

    c.setFillColor(GREY)
    c.setFont("Helvetica", 7)
    c.drawString(L, 0.45 * inch, "Corvane Navigation proprietary. FICTIONAL DOCUMENT FOR DEMONSTRATION.")
    c.showPage()
    c.save()
    print(out)


if __name__ == "__main__":
    main()
