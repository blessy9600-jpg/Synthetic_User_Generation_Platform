"""PDF report (ReportLab). Every piece of user text is escaped before it reaches the PDF layout engine."""
from __future__ import annotations

import io
import os
from datetime import datetime
from xml.sax.saxutils import escape

from config import Config
from reportlab.graphics.charts.piecharts import Pie
from reportlab.graphics.shapes import Circle, Drawing, Rect, String
from reportlab.pdfgen import canvas as pdfcanvas
from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (HRFlowable, KeepTogether, ListFlowable, ListItem, Paragraph, SimpleDocTemplate,
                                Spacer, Table, TableStyle)

INK = colors.HexColor("#101A2E")
NAVY = colors.HexColor("#1B3566")
INDIGO = colors.HexColor("#2563C9")
VIOLET = colors.HexColor("#5B93F0")
LAVENDER = colors.HexColor("#A9C6F7")
ROSE = colors.HexColor("#E0457B")
MIST = colors.HexColor("#F4F6FA")
LINE = colors.HexColor("#DCE3EF")
MUTED = colors.HexColor("#56637E")
VERDICT_COLOR = {"Promising Product": colors.HexColor("#12805C"), "Needs Improvement": colors.HexColor("#B26A00"),
                 "High Risk": colors.HexColor("#C6285B")}

_FONT_CANDIDATES = [  # (regular, bold)
    ("C:/Windows/Fonts/segoeui.ttf", "C:/Windows/Fonts/segoeuib.ttf"),
    ("C:/Windows/Fonts/arial.ttf", "C:/Windows/Fonts/arialbd.ttf"),
    ("/Library/Fonts/Arial.ttf", "/Library/Fonts/Arial Bold.ttf"),
    ("/System/Library/Fonts/Supplemental/Arial.ttf", "/System/Library/Fonts/Supplemental/Arial Bold.ttf"),
    ("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"),
    ("/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
     "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"),
]
_fonts: tuple | None = None


def _setup_fonts() -> tuple[str, str, bool]:
    """(regular, bold, is_unicode). Uses a system TrueType font when there is one, else built-in Helvetica."""
    global _fonts
    if _fonts is None:
        _fonts = ("Helvetica", "Helvetica-Bold", False)
        for regular, bold in _FONT_CANDIDATES:
            if os.path.exists(regular) and os.path.exists(bold):
                try:
                    pdfmetrics.registerFont(TTFont("PP", regular))
                    pdfmetrics.registerFont(TTFont("PP-Bold", bold))
                    pdfmetrics.registerFontFamily("PP", normal="PP", bold="PP-Bold", italic="PP", boldItalic="PP-Bold")
                    _fonts = ("PP", "PP-Bold", True)
                    break
                except Exception:  # noqa: BLE001 - try the next candidate
                    continue
    return _fonts


def _text(value, unicode_ok: bool) -> str:
    """Escape for ReportLab markup. Built-in fonts cannot show every character, so unknown ones become '?'."""
    text = str(value or "").replace("₹", "Rs. ").replace("\u00a0", " ")
    if not unicode_ok:
        text = text.encode("cp1252", "replace").decode("cp1252")
    return escape(text)


def _styles(regular: str, bold: str) -> dict:
    base = ParagraphStyle("base", fontName=regular, fontSize=9.5, leading=14, textColor=INK, alignment=TA_LEFT)
    return {
        "base": base,
        "small": ParagraphStyle("small", parent=base, fontSize=8, leading=11, textColor=MUTED),
        "h1": ParagraphStyle("h1", parent=base, fontName=bold, fontSize=22, leading=26, spaceAfter=2),
        "h2": ParagraphStyle("h2", parent=base, fontName=bold, fontSize=13, leading=17, spaceBefore=14, spaceAfter=5,
                             textColor=INDIGO),
        "h3": ParagraphStyle("h3", parent=base, fontName=bold, fontSize=10.5, leading=14, spaceAfter=1),
        "label": ParagraphStyle("label", parent=base, fontName=bold, fontSize=8, leading=11, textColor=MUTED),
        "big": ParagraphStyle("big", parent=base, fontName=bold, fontSize=26, leading=30, textColor=INDIGO),
        "note": ParagraphStyle("note", parent=base, fontSize=8.5, leading=12, textColor=INK, backColor=MIST,
                               borderPadding=(6, 8, 6, 8), borderColor=LINE, borderWidth=0.6, spaceBefore=4,
                               spaceAfter=8),
    }


def _bullets(items, st, unicode_ok):
    flow = [ListItem(Paragraph(_text(i, unicode_ok), st["base"]), leftIndent=10) for i in items]
    return ListFlowable(flow, bulletType="bullet", start="•", leftIndent=10, bulletFontSize=8, bulletColor=INDIGO)


def _pie(sentiment: dict, regular: str, bold: str) -> Drawing:
    d = Drawing(190, 120)
    pie = Pie()
    pie.x, pie.y, pie.width, pie.height = 10, 8, 104, 104
    values = [sentiment["positive"], sentiment["neutral"], sentiment["negative"]]
    pie.data = [v if v > 0 else 0.0001 for v in values]
    pie.sideLabels = False
    pie.slices.strokeColor = colors.white
    pie.slices.strokeWidth = 1.5
    for i, c in enumerate((INDIGO, LAVENDER, ROSE)):
        pie.slices[i].fillColor = c
    d.add(pie)
    for i, (name, c) in enumerate((("Positive", INDIGO), ("Neutral", LAVENDER), ("Negative", ROSE))):
        y = 84 - i * 24
        d.add(Rect(126, y, 9, 9, fillColor=c, strokeColor=None))
        d.add(String(141, y + 1, f"{name} {values[i]}%", fontName=regular, fontSize=8.5, fillColor=INK))
    return d


def _bars(rows: list, regular: str, bold: str, maximum: float, width: int = 330, label_w: int = 150) -> Drawing:
    """Horizontal bars. rows = [(label, value, text)]."""
    h = 20 * len(rows) + 8
    d = Drawing(width + label_w + 60, h)
    for i, (label, value, text) in enumerate(rows):
        y = h - 20 * (i + 1)
        d.add(String(0, y + 3, str(label), fontName=regular, fontSize=8, fillColor=INK))
        d.add(Rect(label_w, y, width, 10, fillColor=MIST, strokeColor=None))
        d.add(Rect(label_w, y, max(2, width * min(max(value, 0) / maximum, 1)), 10, fillColor=INDIGO, strokeColor=None))
        d.add(String(label_w + 6 + width, y + 2, str(text), fontName=bold, fontSize=7.5, fillColor=MUTED))
    return d


def _ring(score: int, color, regular: str, bold: str) -> Drawing:
    from reportlab.graphics.shapes import Wedge
    d = Drawing(110, 110)
    d.add(Circle(55, 55, 46, fillColor=MIST, strokeColor=None))
    d.add(Wedge(55, 55, 46, 90 - 3.6 * max(score, 1), 90, fillColor=color, strokeColor=None))
    d.add(Circle(55, 55, 33, fillColor=colors.white, strokeColor=None))
    d.add(String(55, 50, str(score), fontName=bold, fontSize=22, fillColor=INK, textAnchor="middle"))
    d.add(String(55, 38, "of 100", fontName=regular, fontSize=7.5, fillColor=MUTED, textAnchor="middle"))
    return d


class _NumberedCanvas(pdfcanvas.Canvas):
    """Canvas that can print 'Page n of N' (needs one pass to learn N)."""
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._saved = []

    def showPage(self):
        self._saved.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        total = len(self._saved)
        for state in self._saved:
            self.__dict__.update(state)
            self._draw_total(total)
            super().showPage()
        super().save()

    def _draw_total(self, total):
        w, _ = A4
        self.setFont("Helvetica", 7.5)
        self.setFillColor(MUTED)
        self.drawRightString(w - 20 * mm, 10 * mm, f"Page {self._pageNumber} of {total}")


def build_pdf(a: dict, extras_data: dict | None = None) -> bytes:
    """Build the report for one saved analysis (as returned by Database.get()) and return the PDF bytes."""
    regular, bold, uni = _setup_fonts()
    st = _styles(regular, bold)
    r, meta = a["result"], a["meta"]
    t = lambda v: _text(v, uni)  # noqa: E731
    P = lambda v, s="base": Paragraph(t(v), st[s])  # noqa: E731
    story = []

    verdict = r["recommendation"]["verdict"]
    story += [P(a["product_name"], "h1"),
              P(f"{a['category']}  |  Expected price Rs. {a['price']:,.0f}  |  Analysed {str(a['created_at'])[:10]}", "small"),
              Spacer(1, 8)]

    pi = r["purchase_interest"]
    kpi = Table([[P("PURCHASE INTEREST", "label"), P("INTEREST LEVEL", "label"), P("FINAL RECOMMENDATION", "label")],
                 [Paragraph(f"{pi['score']}<font size=11 color='#5F5A85'> / 100</font>", st["big"]),
                  Paragraph(t(pi["level"]), ParagraphStyle("lv", parent=st["big"], fontSize=20, leading=30)),
                  Paragraph(t(verdict), ParagraphStyle("vd", parent=st["big"], fontSize=14, leading=30,
                                                       textColor=VERDICT_COLOR.get(verdict, INK)))]],
                colWidths=[55 * mm, 45 * mm, 70 * mm])
    kpi.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), MIST), ("BOX", (0, 0), (-1, -1), 0.6, LINE),
                             ("LEFTPADDING", (0, 0), (-1, -1), 10), ("TOPPADDING", (0, 0), (-1, -1), 6),
                             ("BOTTOMPADDING", (0, 0), (-1, -1), 6), ("VALIGN", (0, 0), (-1, -1), "MIDDLE")]))
    story += [kpi, Spacer(1, 6),
              P("This is an AI-generated, simulated analysis. The customers are fictional personas, not surveyed people, "
                "and the figures are not statistically validated market research.", "note")]

    story += [P("Product information", "h2")]
    info = [["Product", a["product_name"]], ["Category", a["category"]], ["Expected price", f"Rs. {a['price']:,.0f}"],
            ["Target audience", a["target_audience"]], ["Description", a["description"]],
            ["Main features", a["features"] or "Not provided"], ["Unique selling point", a["usp"] or "Not provided"],
            ["Competitors", a["competitors"] or "Not provided"]]
    tbl = Table([[P(k, "label"), P(v)] for k, v in info], colWidths=[38 * mm, 132 * mm])
    tbl.setStyle(TableStyle([("LINEBELOW", (0, 0), (-1, -1), 0.4, LINE), ("VALIGN", (0, 0), (-1, -1), "TOP"),
                             ("TOPPADDING", (0, 0), (-1, -1), 4), ("BOTTOMPADDING", (0, 0), (-1, -1), 4)]))
    story.append(tbl)

    story += [P("Customer sentiment", "h2")]
    s = r["sentiment"]
    split = Table([[_pie(s, regular, bold), P(pi["explanation"])]], colWidths=[75 * mm, 95 * mm])
    split.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "MIDDLE")]))
    story += [split]

    story += [P("Simulated customer personas", "h2"),
              P("These five people are invented by the AI to show how different customers might react.", "small"),
              Spacer(1, 4)]
    for p in r["personas"]:
        block = [P(f"{p['name']}  -  {p['purchase_interest']} purchase interest", "h3"), P(p["profile"], "small"),
                 Spacer(1, 2), P(p["reaction"])]
        if p.get("quote"):
            block.append(P(f"In their words: “{p['quote']}”", "small"))
        cols = Table([[P("Positive points", "label"), P("Concerns", "label")],
                      [_bullets(p["positives"], st, uni), _bullets(p["concerns"], st, uni)]],
                     colWidths=[85 * mm, 85 * mm])
        cols.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 0)]))
        story.append(KeepTogether(block + [Spacer(1, 3), cols, HRFlowable(width="100%", color=LINE, spaceBefore=6,
                                                                          spaceAfter=6)]))

    for title, key in (("Product strengths", "strengths"), ("Potential risks: why customers may reject it", "problems"),
                       ("Recommendations", "improvements")):
        story += [KeepTogether([P(title, "h2"), _bullets(r[key], st, uni)])]

    mo = r["market_opportunity"]
    story += [KeepTogether([P(f"Market opportunity: {mo['level']}", "h2"), P(mo["assessment"])])]

    try:  # extra sections; never let them stop the report
        from services import intel
        from utils import insights
        mr = intel.market_readiness(a)
        ring_col = (colors.HexColor("#16A34A") if mr["score"] >= 80 else INDIGO if mr["score"] >= 60
                    else colors.HexColor("#F59E0B") if mr["score"] >= 40 else ROSE)
        side = Table([[_ring(mr["score"], ring_col, regular, bold),
                       [P(mr["category"], "h3"), Spacer(1, 3),
                        P("AI-generated assessment from simulated customers. Not a statistically validated probability of success.",
                          "small")]]], colWidths=[40 * mm, 130 * mm])
        side.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "MIDDLE")]))
        story += [KeepTogether([P("AI Market Readiness Score", "h2"), side,
                                _bars([(f["name"], f["points"], f"{f['points']:.0f} / {f['weight']}") for f in mr["factors"]],
                                      regular, bold, 25)])]
        own_s = [x for x in mr["strengths"] if x not in r["strengths"]]
        own_w = [x for x in mr["weaknesses"] if x not in r["problems"]]
        story += [KeepTogether([P("What drives the score", "h3"),
                                _bullets(["Strong: " + x for x in own_s] + ["Weak: " + x for x in own_w] or
                                         ["No factor stood out."], st, uni)])]
        sw = insights.swot(a)
        story += [P("SWOT analysis", "h2")]
        grid = [[[P("Strengths", "h3"), _bullets(sw["Strengths"], st, uni)],
                 [P("Weaknesses", "h3"), _bullets(sw["Weaknesses"], st, uni)]],
                [[P("Opportunities", "h3"), _bullets(sw["Opportunities"], st, uni)],
                 [P("Threats", "h3"), _bullets(sw["Threats"], st, uni)]]]
        gt = Table(grid, colWidths=[85 * mm, 85 * mm])
        gt.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("BOX", (0, 0), (-1, -1), 0.6, LINE),
                                ("INNERGRID", (0, 0), (-1, -1), 0.6, LINE), ("BACKGROUND", (0, 0), (0, 0), colors.HexColor("#ECFDF3")),
                                ("BACKGROUND", (1, 0), (1, 0), colors.HexColor("#FFF7E6")),
                                ("BACKGROUND", (0, 1), (0, 1), colors.HexColor("#F3EEFF")),
                                ("BACKGROUND", (1, 1), (1, 1), colors.HexColor("#FFEEF3")),
                                ("TOPPADDING", (0, 0), (-1, -1), 6), ("BOTTOMPADDING", (0, 0), (-1, -1), 6)]))
        story.append(gt)
        ex = extras_data or {}
        comp = ex.get("competitors")
        if comp:
            head = [P("Competitor analysis", "h2"),
                    P("Lines marked 'You entered' came from the user. Lines marked 'AI suggestion' are generated and not "
                      "verified facts about any company.", "small")]
            if comp.get("pricing"):
                rows = [[P(h, "label") for h in ("Competitor", "Their price", "Your price", "Difference")]]
                rows += [[P(x["Competitor"]), P(f"Rs. {x['Their price']:,.0f}"), P(f"Rs. {x['Your price']:,.0f}"),
                          P(f"{x['Difference %']:+.0f}%")] for x in comp["pricing"]]
                pt = Table(rows, colWidths=[50 * mm, 40 * mm, 40 * mm, 40 * mm])
                pt.setStyle(TableStyle([("LINEBELOW", (0, 0), (-1, -1), 0.4, LINE), ("BACKGROUND", (0, 0), (-1, 0), MIST)]))
                head.append(pt)
            story.append(KeepTogether(head))
            for title, key in (("Product advantages", "advantages"), ("Competitor advantages", "competitor_advantages"),
                               ("Differentiation opportunities", "opportunities"), ("Competitor recommendations", "recommendations")):
                if comp.get(key):
                    tagged = [("[You entered] " if i["source"] == "you" else "[AI suggestion] ") + i["text"] for i in comp[key]]
                    story += [KeepTogether([P(title, "h3"), _bullets(tagged, st, uni)])]
        pr = ex.get("pricing")
        if pr:
            story += [P("Pricing insights", "h2"),
                      P("Suggested prices come from simulated customers and the cost you entered. They are not verified market prices.",
                        "small"),
                      P(f"Suitability: {pr['suitability']}. Price sensitivity: {pr['sensitivity']}. Margin per unit: "
                        f"Rs. {pr['margin']:,.0f} ({pr['margin_pct']:.0f}%).")]
            sc = pr["scenarios"]
            story.append(_bars([(f"{x['scenario'].split(' / ')[0]} (Rs. {x['price']:,})", x["intent"], f"{x['intent']:.0f}% buy")
                                for x in sc], regular, bold, max(100, max(x["intent"] for x in sc)), 200, 190))
            story += [KeepTogether([P("Pricing risks", "h3"), _bullets(pr["risks"], st, uni),
                                    P("Pricing recommendations", "h3"), _bullets(pr["recommendations"], st, uni)])]
        rd = insights.readiness(a)
        story += [KeepTogether([P(f"Launch checklist: {rd['score']} / 100 ({rd['verdict']})", "h2"),
                                _bullets([f"{c['name']}: {c['points']:.0f} / {c['max']}. {c['detail']}"
                                          for c in rd["checks"]], st, uni)])]
        story += [KeepTogether([P("Final AI assessment", "h2"),
                                P(f"Final recommendation: <b>{t(verdict)}</b>. Market readiness: <b>{mr['score']} / 100 "
                                  f"({t(mr['category'])})</b>."),
                                P(r["recommendation"]["explanation"]),
                                P("Before launch, test the idea with real customers. This report is a simulation and cannot replace that.",
                                  "small")])]
    except Exception:  # noqa: BLE001 - keep the core report even if an extra section fails
        story += [KeepTogether([P("Final AI assessment", "h2"), P(f"Final recommendation: <b>{t(verdict)}</b>."),
                                P(r["recommendation"]["explanation"])])]

    sim = r.get("simulation")
    if sim:
        rows = [["Customers simulated", str(sim["n"])], ["Simulated purchase intent", f"{sim['purchase_intent']:.0f}%"],
                ["Average simulated rating", f"{sim['avg_rating']:.1f} / 5"],
                ["Best revenue index at price", f"Rs. {sim['best_revenue_price']:,}"],
                ["Most common drop-off step", sim.get("drop_step") or "None"]]
        t2 = Table([[P(k, "label"), P(v)] for k, v in rows], colWidths=[60 * mm, 110 * mm])
        t2.setStyle(TableStyle([("LINEBELOW", (0, 0), (-1, -1), 0.4, LINE), ("TOPPADDING", (0, 0), (-1, -1), 3),
                                ("BOTTOMPADDING", (0, 0), (-1, -1), 3)]))
        story += [KeepTogether([P("Simulation evidence", "h2"), P(sim["label"], "small"), Spacer(1, 3), t2])]

    mode = "Gemini (" + meta.get("model", "") + ")" if meta.get("mode") == "gemini" else "Demo engine (rule-based)"
    story += [Spacer(1, 10), P(f"Generated by: {mode}. {r.get('disclaimer', '')}", "small")]

    def decorate(canvas, doc):
        canvas.saveState()
        w, h = A4
        canvas.setFillColor(INDIGO)
        canvas.rect(0, h - 14 * mm, w, 14 * mm, stroke=0, fill=1)
        canvas.setFillColor(VIOLET)
        canvas.rect(w * 0.62, h - 14 * mm, w * 0.38, 14 * mm, stroke=0, fill=1)
        canvas.setFillColor(colors.white)
        canvas.setFont(bold, 11)
        canvas.drawString(20 * mm, h - 9 * mm, Config.APP_NAME)
        canvas.setFont(regular, 9)
        canvas.drawRightString(w - 20 * mm, h - 9 * mm, "Product validation report")
        canvas.setFillColor(MUTED)
        canvas.setFont(regular, 7.5)
        canvas.drawString(20 * mm, 10 * mm, f"Simulated analysis. Not real survey data.   Generated {datetime.now():%d %b %Y %H:%M}")
        canvas.restoreState()

    buf = io.BytesIO()
    SimpleDocTemplate(buf, pagesize=A4, leftMargin=20 * mm, rightMargin=20 * mm, topMargin=24 * mm,
                      bottomMargin=18 * mm, title=f"Product validation report - {a['product_name']}",
                      author=Config.APP_NAME).build(story, onFirstPage=decorate, onLaterPages=decorate, canvasmaker=_NumberedCanvas)
    return buf.getvalue()
