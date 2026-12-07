# -*- coding: utf-8 -*-
import json, re
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import cm
from reportlab.lib import colors
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.enums import TA_LEFT, TA_CENTER
from reportlab.platypus import (BaseDocTemplate, PageTemplate, Frame, Paragraph, Spacer, Table, TableStyle,
                                Image, PageBreak, Preformatted, KeepTogether, CondPageBreak)
from reportlab.platypus.tableofcontents import TableOfContents

B = json.load(open("guia_content2.json", encoding="utf-8"))
W, Hh = A4
LM = RM = 2.0 * cm
CW = W - LM - RM
BLUE = colors.HexColor("#1f4e9c")
st = {
 "p": ParagraphStyle("p", fontName="Helvetica", fontSize=10, leading=14, spaceAfter=6),
 "h1": ParagraphStyle("h1", fontName="Helvetica-Bold", fontSize=18, leading=22, textColor=BLUE, spaceBefore=4, spaceAfter=10, keepWithNext=1),
 "h2": ParagraphStyle("h2", fontName="Helvetica-Bold", fontSize=13, leading=16, textColor=colors.HexColor("#2b2b2b"), spaceBefore=10, spaceAfter=5, keepWithNext=1),
 "h3": ParagraphStyle("h3", fontName="Helvetica-Bold", fontSize=11, leading=14, spaceBefore=6, spaceAfter=3, keepWithNext=1),
 "li": ParagraphStyle("li", fontName="Helvetica", fontSize=10, leading=13.5, leftIndent=14, bulletIndent=2, spaceAfter=3),
 "cell": ParagraphStyle("cell", fontName="Helvetica", fontSize=9, leading=11.5),
 "cells": ParagraphStyle("cells", fontName="Helvetica", fontSize=8, leading=10),
 "head": ParagraphStyle("head", fontName="Helvetica-Bold", fontSize=9, leading=11.5, textColor=colors.white),
 "heads": ParagraphStyle("heads", fontName="Helvetica-Bold", fontSize=8, leading=10, textColor=colors.white),
 "cap": ParagraphStyle("cap", fontName="Helvetica-Oblique", fontSize=8.5, leading=11, textColor=colors.HexColor("#444444"), spaceAfter=10, alignment=TA_CENTER),
 "code": ParagraphStyle("code", fontName="Courier", fontSize=8, leading=10),
 "qa_q": ParagraphStyle("qa_q", fontName="Helvetica-Bold", fontSize=10, leading=13, textColor=BLUE, spaceBefore=6, spaceAfter=2, keepWithNext=1),
 "qa_a": ParagraphStyle("qa_a", fontName="Helvetica", fontSize=9.5, leading=13, leftIndent=10, spaceAfter=4),
 "bt": ParagraphStyle("bt", fontName="Helvetica-Bold", fontSize=9.5, leading=12, spaceAfter=2),
 "bx": ParagraphStyle("bx", fontName="Helvetica", fontSize=9.5, leading=13),
 "ct": ParagraphStyle("ct", fontName="Helvetica-Bold", fontSize=28, leading=34, textColor=BLUE, alignment=TA_LEFT),
 "cs": ParagraphStyle("cs", fontName="Helvetica", fontSize=14, leading=19, textColor=colors.HexColor("#333333")),
 "cm": ParagraphStyle("cm", fontName="Helvetica", fontSize=11, leading=16, textColor=colors.HexColor("#555555")),
}

def esc(s):
    s = s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    s = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", s)
    s = re.sub(r"`(.+?)`", r'<font name="Courier" size="8.5">\1</font>', s)
    s = re.sub(r"(?<![\w*])\*([^*\n]+?)\*(?![\w*])", r"<i>\1</i>", s)
    s = re.sub(r"\[(VERIFICADO[^\]]*)\]", r'<font color="#1b7a3a"><b>[\1]</b></font>', s)
    s = re.sub(r"\[(SIMULADO[^\]]*)\]", r'<font color="#1f4e9c"><b>[\1]</b></font>', s)
    s = re.sub(r"\[(DISE\xd1O[^\]]*)\]", r'<font color="#7a4b00"><b>[\1]</b></font>', s)
    s = re.sub(r"\[(PENDIENTE[^\]]*)\]", r'<font color="#b02020"><b>[\1]</b></font>', s)
    return s

class Doc(BaseDocTemplate):
    def __init__(self, fn, **kw):
        super().__init__(fn, pagesize=A4, leftMargin=LM, rightMargin=RM, topMargin=2.0 * cm, bottomMargin=1.8 * cm, **kw)
        fr = Frame(LM, 1.8 * cm, CW, Hh - 3.8 * cm, id="f", leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0)
        self.addPageTemplates([PageTemplate(id="p", frames=[fr], onPage=self.deco)])
    def deco(self, c, d):
        if d.page > 1:
            c.setFont("Helvetica", 8); c.setFillColor(colors.grey)
            c.drawString(LM, 1.1 * cm, "Telemonitorizacion de ECG - guia del proyecto")
            c.drawRightString(W - RM, 1.1 * cm, f"Pagina {d.page}")
    def afterFlowable(self, f):
        if isinstance(f, Paragraph) and f.style.name == "h1":
            self.notify("TOCEntry", (0, re.sub(r"<[^>]+>", "", f.getPlainText()), self.page))

def table(b):
    small = b.get("small")
    cs, hs = (st["cells"], st["heads"]) if small else (st["cell"], st["head"])
    n = len(b["head"])
    w = b.get("w") or [1.0 / n] * n
    data = [[Paragraph(esc(h), hs) for h in b["head"]]]
    for r in b["rows"]:
        data.append([Paragraph(esc(c), cs) for c in r])
    t = Table(data, colWidths=[CW * x for x in w], repeatRows=1)
    t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), BLUE), ("VALIGN", (0, 0), (-1, -1), "TOP"),
                           ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#b8c2d6")),
                           ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f1f5fb")]),
                           ("LEFTPADDING", (0, 0), (-1, -1), 4), ("RIGHTPADDING", (0, 0), (-1, -1), 4),
                           ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 3)]))
    return [t, Spacer(1, 8)]

def box(b):
    col = {"info": ("#eaf2ff", "#1f4e9c"), "warn": ("#fff3e0", "#c25b00")}[b["kind"]]
    inner = [Paragraph(esc(b["title"]), st["bt"]), Paragraph(esc(b["x"]), st["bx"])]
    t = Table([[inner]], colWidths=[CW])
    t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), colors.HexColor(col[0])), ("LINEBEFORE", (0, 0), (0, -1), 3, colors.HexColor(col[1])),
                           ("LEFTPADDING", (0, 0), (-1, -1), 8), ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                           ("TOPPADDING", (0, 0), (-1, -1), 6), ("BOTTOMPADDING", (0, 0), (-1, -1), 6)]))
    return [t, Spacer(1, 8)]

story = []
toc_inserted = False
for b in B:
    t = b["t"]
    if t == "cover":
        story += [Spacer(1, 5 * cm), Paragraph(esc(b["title"]), st["ct"]), Spacer(1, 0.6 * cm), Paragraph(esc(b["sub"]), st["cs"]), Spacer(1, 2.5 * cm)]
        for m in b["meta"]: story += [Paragraph(esc(m), st["cm"])]
    elif t == "pb":
        if toc_inserted: continue
        story.append(PageBreak())
        if not toc_inserted:
            toc = TableOfContents(); toc.levelStyles = [ParagraphStyle("t1", fontName="Helvetica", fontSize=10.5, leading=17, leftIndent=0)]
            story += [Paragraph("Contenido", st["h1"]), toc, PageBreak()]; toc_inserted = True
    elif t == "h1": story.append(Paragraph(esc(b["x"]), st["h1"]))
    elif t == "h2": story.append(Paragraph(esc(b["x"]), st["h2"]))
    elif t == "h3": story.append(Paragraph(esc(b["x"]), st["h3"]))
    elif t == "p": story.append(Paragraph(esc(b["x"]), st["p"]))
    elif t == "ul":
        for it in b["x"]: story.append(Paragraph(esc(it), st["li"], bulletText="-"))
        story.append(Spacer(1, 4))
    elif t == "ol":
        for i, it in enumerate(b["x"], 1): story.append(Paragraph(esc(it), st["li"], bulletText=f"{i}."))
        story.append(Spacer(1, 4))
    elif t == "table": story += table(b)
    elif t == "img":
        w = min(b["cm"] * cm, CW); h = w * b["ar"]
        story.append(KeepTogether([Image(b["p"], width=w, height=h), Spacer(1, 3), Paragraph(esc(b["cap"]), st["cap"])]))
    elif t == "code":
        pre = Preformatted(b["x"], st["code"])
        tb = Table([[pre]], colWidths=[CW]); tb.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#f4f4f4")), ("BOX", (0, 0), (-1, -1), 0.4, colors.HexColor("#cccccc")),
                                                                     ("LEFTPADDING", (0, 0), (-1, -1), 6), ("TOPPADDING", (0, 0), (-1, -1), 5), ("BOTTOMPADDING", (0, 0), (-1, -1), 5)]))
        story += [tb, Spacer(1, 8)]
    elif t == "box": story += box(b)
    elif t == "qa":
        story.append(KeepTogether([Paragraph(f"{b['n']}. {esc(b['q'])}", st["qa_q"]), Paragraph(esc(b["a"]), st["qa_a"])]))

doc = Doc("Guia_Proyecto_ECG_OFDM.pdf", title="Telemonitorizacion de ECG de extremo a extremo - guia del proyecto", author="")
doc.multiBuild(story)
print("PDF ok")
