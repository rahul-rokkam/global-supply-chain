"""Render the one real unstructured document for the demo: a 2-page supplier datasheet (fictional)."""
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.units import inch
from reportlab.pdfgen import canvas

import config as C

OUT = Path(__file__).resolve().parents[1] / "assets" / "Brightwater_NU-30B_Datasheet.pdf"
NAVY = colors.HexColor("#0f2a44")
TEAL = colors.HexColor("#1f8a84")
GREY = colors.HexColor("#5b6670")
LIGHT = colors.HexColor("#eef2f5")
W, H = letter

SPECS = [
    ("Gyro", [("Bias stability (Allan, 1σ)", "≤ 0.05 °/hr"), ("Angle random walk", "≤ 0.012 °/√hr"),
              ("Scale factor error", "≤ 50 ppm"), ("Input range", "±1,000 °/s")]),
    ("Accelerometer", [("Bias", "≤ 50 µg"), ("Velocity random walk", "≤ 0.02 m/s/√hr"), ("Input range", "±40 g")]),
    ("Electrical / Interface", [("Input voltage", "28 VDC (18–36 VDC)"), ("Power", "12 W typical"),
                                ("Data interface", "RS-422, 2 kHz output"),
                                ("Connector", "MIL-DTL-38999 Series III, 37-pin")]),
    ("Physical / Environmental", [("Mass", "0.74 kg"), ("Envelope", "102 × 102 × 95 mm"),
                                  ("Operating temperature", "−54 °C to +85 °C"), ("Shock", "100 g, 6 ms half-sine"),
                                  ("Vibration", "20 g rms, 20–2,000 Hz")]),
]


def header(c, page):
    c.setFillColor(NAVY)
    c.rect(0, H - 1.05 * inch, W, 1.05 * inch, fill=1, stroke=0)
    c.setFillColor(colors.white)
    c.setFont("Helvetica-Bold", 20)
    c.drawString(0.6 * inch, H - 0.55 * inch, "BRIGHTWATER INERTIAL")
    c.setFont("Helvetica", 9.5)
    c.drawString(0.6 * inch, H - 0.78 * inch, "Precision navigation for defense and space  ·  Eden Prairie, MN  ·  CAGE 6BW42")
    c.setFont("Helvetica-Bold", 11)
    c.drawRightString(W - 0.6 * inch, H - 0.55 * inch, "PRODUCT DATASHEET")
    c.setFont("Helvetica", 9)
    c.drawRightString(W - 0.6 * inch, H - 0.78 * inch, f"Doc BWI-DS-0330  ·  Rev D  ·  Page {page} of 2")
    c.setFillColor(GREY)
    c.setFont("Helvetica", 7)
    c.drawString(0.6 * inch, 0.45 * inch,
                 "Export controlled: this document contains technical data controlled under ITAR (22 CFR 120-130). "
                 "FICTIONAL DOCUMENT FOR DEMONSTRATION.")


def page1(c):
    header(c, 1)
    y = H - 1.6 * inch
    c.setFillColor(NAVY)
    c.setFont("Helvetica-Bold", 26)
    c.drawString(0.6 * inch, y, "NU-30B")
    c.setFillColor(TEAL)
    c.setFont("Helvetica-Bold", 13)
    c.drawString(0.6 * inch, y - 0.3 * inch, "Tactical-Grade 3-Axis Fiber-Optic Gyro Navigation Unit")
    c.setFillColor(colors.black)
    c.setFont("Helvetica", 10)
    text = c.beginText(0.6 * inch, y - 0.65 * inch)
    text.setLeading(14)
    for line in [
        "The NU-30B is a strapdown inertial measurement unit combining three closed-loop fiber-optic gyros",
        "and three navigation-grade accelerometers in a sealed, ruggedized housing. It is designed for",
        "missile guidance, interceptor kill vehicles and precision munitions that need tactical-grade",
        "performance in high shock and vibration environments.",
    ]:
        text.textLine(line)
    c.drawText(text)

    # Identification box
    by = y - 1.95 * inch
    c.setFillColor(LIGHT)
    c.roundRect(0.6 * inch, by - 1.05 * inch, W - 1.2 * inch, 1.15 * inch, 6, fill=1, stroke=0)
    c.setFillColor(NAVY)
    c.setFont("Helvetica-Bold", 10)
    c.drawString(0.8 * inch, by - 0.12 * inch, "PART IDENTIFICATION")
    ids = [("Manufacturer P/N", "NU-30B"), ("NSN", C.NSN), ("Built to", f"HDS Source Control Drawing {C.SCD}, Rev C"),
           ("Qualification", f"{C.QTP} (HDS)  ·  MIL-STD-810H  ·  MIL-STD-461G"), ("Quality system", "AS9100D, ISO 9001:2015")]
    c.setFont("Helvetica", 9.5)
    for i, (k, v) in enumerate(ids):
        yy = by - 0.32 * inch - i * 0.15 * inch
        c.setFillColor(GREY)
        c.drawString(0.8 * inch, yy, k)
        c.setFillColor(colors.black)
        c.drawString(2.2 * inch, yy, v)

    # Spec tables
    sy = by - 1.45 * inch
    c.setFillColor(NAVY)
    c.setFont("Helvetica-Bold", 12)
    c.drawString(0.6 * inch, sy, "PERFORMANCE SPECIFICATIONS")
    sy -= 0.25 * inch
    for group, rows in SPECS:
        c.setFillColor(TEAL)
        c.setFont("Helvetica-Bold", 9.5)
        c.drawString(0.6 * inch, sy, group.upper())
        sy -= 0.05 * inch
        c.setStrokeColor(TEAL)
        c.line(0.6 * inch, sy, W - 0.6 * inch, sy)
        sy -= 0.18 * inch
        for k, v in rows:
            c.setFillColor(colors.black)
            c.setFont("Helvetica", 9.5)
            c.drawString(0.75 * inch, sy, k)
            c.setFont("Helvetica-Bold", 9.5)
            c.drawRightString(W - 0.75 * inch, sy, v)
            sy -= 0.19 * inch
        sy -= 0.12 * inch


def page2(c):
    header(c, 2)
    y = H - 1.55 * inch
    c.setFillColor(NAVY)
    c.setFont("Helvetica-Bold", 12)
    c.drawString(0.6 * inch, y, "OUTLINE (mm)")
    # simple outline drawing
    ox, oy, s = 1.0 * inch, y - 2.6 * inch, 1.9 * inch
    c.setStrokeColor(NAVY)
    c.setLineWidth(1.4)
    c.rect(ox, oy, s, s)
    c.circle(ox + s / 2, oy + s / 2, s * 0.18)
    for dx, dy in [(0.08, 0.08), (0.92, 0.08), (0.08, 0.92), (0.92, 0.92)]:
        c.circle(ox + s * dx, oy + s * dy, 3)
    c.rect(ox + s + 0.6 * inch, oy, s * 0.93, s)
    c.rect(ox + s + 0.6 * inch + s * 0.93, oy + s * 0.35, 0.25 * inch, s * 0.3)
    c.setFont("Helvetica", 8)
    c.setFillColor(GREY)
    c.drawCentredString(ox + s / 2, oy - 0.18 * inch, "102.0 ± 0.2")
    c.drawCentredString(ox + s + 0.6 * inch + s * 0.46, oy - 0.18 * inch, "95.0 ± 0.2")
    c.drawString(ox + s + 0.6 * inch + s * 0.93 + 0.3 * inch, oy + s / 2, "J1  MIL-DTL-38999 III, 37-pin")

    ty = oy - 0.65 * inch
    c.setFillColor(NAVY)
    c.setFont("Helvetica-Bold", 12)
    c.drawString(0.6 * inch, ty, "INTERCHANGEABILITY & PROGRAM USE")
    text = c.beginText(0.6 * inch, ty - 0.3 * inch)
    text.setFont("Helvetica", 10)
    text.setLeading(14)
    for line in [
        f"NU-30B is an approved source on HDS SCD {C.SCD} Rev C (ECN-24-0319). It is form, fit and function",
        "interchangeable with other approved sources on that drawing, including mounting pattern, connector",
        "pinout, data protocol and power interface. No software change is required.",
        "",
        "Fielded and production programs: tactical interceptors, cruise missile navigation and land-based",
        "air-defense stabilization. More than 4,200 units delivered since 2019.",
    ]:
        text.textLine(line)
    c.drawText(text)

    qy = ty - 1.55 * inch
    c.setFillColor(NAVY)
    c.setFont("Helvetica-Bold", 12)
    c.drawString(0.6 * inch, qy, "QUALIFICATION SUMMARY")
    rows = [("Acceptance test", f"Per {C.QTP}: bias, ARW, scale factor at -54/+25/+85 °C"),
            ("Environmental", "MIL-STD-810H: shock, random vibration, thermal cycling, humidity, altitude"),
            ("EMI / EMC", "MIL-STD-461G: CE102, CS101, CS114, RE102, RS103"),
            ("Reliability", "MTBF > 45,000 hr (MIL-HDBK-217F, AIF @ 40 °C)"),
            ("Lead time", "36 weeks ARO (production quantities)")]
    yy = qy - 0.3 * inch
    for k, v in rows:
        c.setFillColor(LIGHT)
        c.rect(0.6 * inch, yy - 0.07 * inch, W - 1.2 * inch, 0.24 * inch, fill=1, stroke=0)
        c.setFillColor(NAVY)
        c.setFont("Helvetica-Bold", 9.5)
        c.drawString(0.75 * inch, yy, k)
        c.setFillColor(colors.black)
        c.setFont("Helvetica", 9.5)
        c.drawString(2.2 * inch, yy, v)
        yy -= 0.3 * inch


if __name__ == "__main__":
    OUT.parent.mkdir(exist_ok=True)
    c = canvas.Canvas(str(OUT), pagesize=letter)
    c.setTitle("Brightwater Inertial NU-30B Datasheet Rev D")
    page1(c)
    c.showPage()
    page2(c)
    c.showPage()
    c.save()
    print(OUT)
