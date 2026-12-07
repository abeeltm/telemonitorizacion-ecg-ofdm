const fs = require("fs");
const D = require("docx");
const { Document, Packer, Paragraph, TextRun, Table, TableRow, TableCell, ImageRun, HeadingLevel, AlignmentType, WidthType, ShadingType, BorderStyle, LevelFormat, PageBreak, TableOfContents, Footer, PageNumber } = D;

const B = JSON.parse(fs.readFileSync("guia_content2.json", "utf8"));
const CW = 9638; // A4 con margenes 2 cm: 11906 - 2*1134 = 9638
const BLUE = "1F4E9C";
const TAGS = { VERIFICADO: "1B7A3A", SIMULADO: "1F4E9C", "DISEÑO": "7A4B00", PENDIENTE: "B02020" };

function runs(text, base = {}) {
  // **negrita**, `codigo`, *cursiva*, [ETIQUETA ...]
  const out = [];
  const re = /(\*\*[^*]+?\*\*|`[^`]+?`|\[(?:VERIFICADO|SIMULADO|DISEÑO|PENDIENTE)[^\]]*\]|(?<![\w*])\*[^*\n]+?\*(?![\w*]))/g;
  let last = 0, m;
  while ((m = re.exec(text)) !== null) {
    if (m.index > last) out.push(new TextRun({ text: text.slice(last, m.index), ...base }));
    const t = m[0];
    if (t.startsWith("**")) out.push(new TextRun({ text: t.slice(2, -2), bold: true, ...base }));
    else if (t.startsWith("`")) out.push(new TextRun({ text: t.slice(1, -1), font: "Consolas", ...base, size: (base.size || 21) - 2 }));
    else if (t.startsWith("[")) {
      const key = t.slice(1).match(/^(VERIFICADO|SIMULADO|DISEÑO|PENDIENTE)/)[1];
      out.push(new TextRun({ text: t, bold: true, color: TAGS[key], ...base }));
    } else out.push(new TextRun({ text: t.slice(1, -1), italics: true, ...base }));
    last = m.index + t.length;
  }
  if (last < text.length) out.push(new TextRun({ text: text.slice(last), ...base }));
  return out;
}

const border = { style: BorderStyle.SINGLE, size: 4, color: "B8C2D6" };
const borders = { top: border, bottom: border, left: border, right: border };

function mkTable(b) {
  const n = b.head.length;
  const w = b.w || Array(n).fill(1 / n);
  let cols = w.map((x) => Math.round(CW * x));
  cols[cols.length - 1] += CW - cols.reduce((a, c) => a + c, 0);
  const sz = b.small ? 17 : 19;
  const mk = (txt, i, head, shade) => new TableCell({
    width: { size: cols[i], type: WidthType.DXA }, borders,
    shading: head ? { fill: BLUE, type: ShadingType.CLEAR, color: "auto" } : shade ? { fill: "F1F5FB", type: ShadingType.CLEAR, color: "auto" } : undefined,
    margins: { top: 50, bottom: 50, left: 80, right: 80 },
    children: [new Paragraph({ children: runs(txt, head ? { bold: true, color: "FFFFFF", size: sz, font: "Arial" } : { size: sz, font: "Arial" }) })],
  });
  const rows = [new TableRow({ tableHeader: true, children: b.head.map((h, i) => mk(h, i, true)) })];
  b.rows.forEach((r, k) => rows.push(new TableRow({ cantSplit: true, children: r.map((c, i) => mk(c, i, false, k % 2 === 1)) })));
  return [new Table({ width: { size: CW, type: WidthType.DXA }, columnWidths: cols, rows }), new Paragraph({ spacing: { after: 120 }, children: [] })];
}

function mkBox(b) {
  const col = b.kind === "warn" ? { fill: "FFF3E0", line: "C25B00" } : { fill: "EAF2FF", line: BLUE };
  const nb = { style: BorderStyle.NONE, size: 0, color: "FFFFFF" };
  return [new Table({
    width: { size: CW, type: WidthType.DXA }, columnWidths: [CW],
    rows: [new TableRow({ cantSplit: true, children: [new TableCell({
      width: { size: CW, type: WidthType.DXA },
      borders: { top: nb, bottom: nb, right: nb, left: { style: BorderStyle.SINGLE, size: 24, color: col.line } },
      shading: { fill: col.fill, type: ShadingType.CLEAR, color: "auto" },
      margins: { top: 100, bottom: 100, left: 160, right: 140 },
      children: [new Paragraph({ spacing: { after: 60 }, children: [new TextRun({ text: b.title, bold: true, size: 20, font: "Arial" })] }),
                 new Paragraph({ children: runs(b.x, { size: 20, font: "Arial" }) })],
    })] })],
  }), new Paragraph({ spacing: { after: 120 }, children: [] })];
}

const kids = [];
const olRefs = [];
let tocDone = false;
for (const b of B) {
  const t = b.t;
  if (t === "cover") {
    kids.push(new Paragraph({ spacing: { before: 2800, after: 300 }, children: [new TextRun({ text: b.title, bold: true, size: 56, color: BLUE, font: "Arial" })] }));
    kids.push(new Paragraph({ spacing: { after: 1200 }, children: [new TextRun({ text: b.sub, size: 28, color: "333333", font: "Arial" })] }));
    for (const m of b.meta) kids.push(new Paragraph({ spacing: { after: 100 }, children: [new TextRun({ text: m, size: 22, color: "555555", font: "Arial" })] }));
  } else if (t === "pb") {
    if (tocDone) continue;
    kids.push(new Paragraph({ children: [new PageBreak()] }));
    kids.push(new Paragraph({ heading: HeadingLevel.HEADING_2, children: [new TextRun({ text: "Contenido" })] }));
    kids.push(new TableOfContents("Contenido", { hyperlink: true, headingStyleRange: "1-1" }));
    kids.push(new Paragraph({ children: [new PageBreak()] }));
    tocDone = true;
  } else if (t === "h1") kids.push(new Paragraph({ heading: HeadingLevel.HEADING_1, children: [new TextRun({ text: b.x })] }));
  else if (t === "h2") kids.push(new Paragraph({ heading: HeadingLevel.HEADING_2, children: [new TextRun({ text: b.x })] }));
  else if (t === "h3") kids.push(new Paragraph({ heading: HeadingLevel.HEADING_3, children: [new TextRun({ text: b.x })] }));
  else if (t === "p") kids.push(new Paragraph({ spacing: { after: 120, line: 288 }, children: runs(b.x, { size: 21, font: "Arial" }) }));
  else if (t === "ul") b.x.forEach((it) => kids.push(new Paragraph({ numbering: { reference: "bul", level: 0 }, spacing: { after: 60 }, children: runs(it, { size: 21, font: "Arial" }) })));
  else if (t === "ol") { const ref = "ol" + kids.length; olRefs.push(ref); b.x.forEach((it) => kids.push(new Paragraph({ numbering: { reference: ref, level: 0 }, spacing: { after: 60 }, children: runs(it, { size: 21, font: "Arial" }) }))); }
  else if (t === "table") kids.push(...mkTable(b));
  else if (t === "box") kids.push(...mkBox(b));
  else if (t === "img") {
    const wpx = Math.round(Math.min(b.cm, 16.9) / 2.54 * 96), hpx = Math.round(wpx * b.ar);
    kids.push(new Paragraph({ alignment: AlignmentType.CENTER, keepNext: true, spacing: { before: 80, after: 40 }, children: [new ImageRun({ type: "png", data: fs.readFileSync(b.p), transformation: { width: wpx, height: hpx }, altText: { title: "figura", description: b.cap, name: b.p } })] }));
    kids.push(new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 200 }, children: [new TextRun({ text: b.cap, italics: true, size: 17, color: "444444", font: "Arial" })] }));
  } else if (t === "code") {
    const ls = b.x.split("\n");
    ls.forEach((l, i) => kids.push(new Paragraph({ spacing: { after: 0 }, shading: { fill: "F4F4F4", type: ShadingType.CLEAR, color: "auto" }, indent: { left: 80, right: 80 }, keepNext: i < ls.length - 1, children: [new TextRun({ text: l || " ", font: "Consolas", size: 17 })] })));
    kids.push(new Paragraph({ spacing: { after: 120 }, children: [] }));
  } else if (t === "qa") {
    kids.push(new Paragraph({ keepNext: true, spacing: { before: 120, after: 40 }, children: [new TextRun({ text: `${b.n}. ${b.q}`, bold: true, color: BLUE, size: 21, font: "Arial" })] }));
    kids.push(new Paragraph({ indent: { left: 240 }, spacing: { after: 100 }, children: runs(b.a, { size: 20, font: "Arial" }) }));
  }
}

const numbering = { config: [
  { reference: "bul", levels: [{ level: 0, format: LevelFormat.BULLET, text: "\u2022", alignment: AlignmentType.LEFT, style: { paragraph: { indent: { left: 540, hanging: 270 } } } }] },
  ...olRefs.map((r) => ({ reference: r, levels: [{ level: 0, format: LevelFormat.DECIMAL, text: "%1.", alignment: AlignmentType.LEFT, style: { paragraph: { indent: { left: 540, hanging: 320 } } } }] })),
] };
const doc = new Document({
  creator: "", title: "Telemonitorizaci\u00f3n de ECG de extremo a extremo - gu\u00eda del proyecto",
  features: { updateFields: true },
  styles: {
    default: { document: { run: { font: "Arial", size: 21 } } },
    paragraphStyles: [
      { id: "Heading1", name: "Heading 1", basedOn: "Normal", next: "Normal", quickFormat: true, run: { font: "Arial", size: 36, bold: true, color: BLUE }, paragraph: { spacing: { before: 360, after: 200 }, keepNext: true, outlineLevel: 0 } },
      { id: "Heading2", name: "Heading 2", basedOn: "Normal", next: "Normal", quickFormat: true, run: { font: "Arial", size: 26, bold: true, color: "2B2B2B" }, paragraph: { spacing: { before: 240, after: 120 }, keepNext: true, outlineLevel: 1 } },
      { id: "Heading3", name: "Heading 3", basedOn: "Normal", next: "Normal", quickFormat: true, run: { font: "Arial", size: 22, bold: true }, paragraph: { spacing: { before: 160, after: 80 }, keepNext: true, outlineLevel: 2 } },
    ],
  },
  numbering,
  sections: [{
    properties: { page: { size: { width: 11906, height: 16838 }, margin: { top: 1134, bottom: 1134, left: 1134, right: 1134 } } },
    footers: { default: new Footer({ children: [new Paragraph({ alignment: AlignmentType.RIGHT, children: [new TextRun({ text: "Telemonitorizaci\u00f3n de ECG - gu\u00eda del proyecto   |   P\u00e1gina ", size: 16, color: "888888" }), new TextRun({ children: [PageNumber.CURRENT], size: 16, color: "888888" })] })] }) },
    children: kids,
  }],
});
Packer.toBuffer(doc).then((buf) => { fs.writeFileSync("Guia_Proyecto_ECG_OFDM.docx", buf); console.log("docx ok"); });
