"""Optional ReportLab page furniture. Distances are in points on a portrait page."""
from reportlab.graphics import renderPDF
from reportlab.graphics.barcode.qr import QrCodeWidget
from reportlab.graphics.shapes import Drawing
from reportlab.lib.colors import HexColor
from reportlab.lib.utils import ImageReader

from resolve_brand import ROOT, PROFILES


def identity(job):
    profile = PROFILES[job["brand_id"]]
    for field in ("brand", "website", "support_url", "logo", "palette"):
        if job.get(field) != profile[field]:
            raise ValueError(f"{field} conflicts with the selected brand")
    return profile


def page_brand(canvas, job, page, pages, size, margin=43, font="Helvetica"):
    """Reserve the left header (128 x 48) and draw a linked footer. Supply the real page count."""
    p = identity(job)
    width, height = size
    image = ImageReader(str(ROOT / p["logo"]))
    w, h = image.getSize()
    scale = min(128 / w, 48 / h)
    if page == 1:
        canvas.setAuthor(p["brand"])
        canvas.setTitle(f"{p['brand']} | {job['product_name']} | {job['mode'].title()}")
    canvas.saveState()
    canvas.drawImage(image, margin, height - 47 - h*scale/2, w*scale, h*scale, mask="auto")
    canvas.setStrokeColor(HexColor(p["palette"]["accent"]))
    canvas.setLineWidth(.75)
    for y in (height - 79, 50):
        canvas.line(margin, y, width-margin, y)
    canvas.setFont(font, 8.6)
    canvas.setFillColor(HexColor(p["palette"]["ink"]))
    label = p["brand"] + "    /    " + p["website"].split("://")[1]
    canvas.drawString(margin, 30, label)
    right = margin + canvas.stringWidth(label, font, 8.6)
    canvas.linkURL(p["website"], (margin, 27, right, 40), thickness=0)
    canvas.drawRightString(width-margin, 30, f"{page} OF {pages}")
    canvas.restoreState()


def support_qr(canvas, job, x, y, size=66):
    """Place a clickable code at bottom-left coordinates after destination verification."""
    p = identity(job)
    if job.get("support_url_verified") is not True or job.get("qr_url") != p["support_url"]:
        raise ValueError("Verify the selected contact page before adding a QR")
    qr = QrCodeWidget(p["support_url"], barLevel="M", barBorder=4)
    left, bottom, right, top = qr.getBounds()
    drawing = Drawing(size, size, transform=[size/(right-left), 0, 0, size/(top-bottom), 0, 0])
    drawing.add(qr)
    renderPDF.draw(drawing, canvas, x, y)
    canvas.linkURL(p["support_url"], (x, y, x+size, y+size), thickness=0)
