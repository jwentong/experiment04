"""Create a browser preview and PDF from the generated WordprocessingML.

This is a structural and visual fallback for environments where the packaged
LibreOffice renderer and Word automation are unavailable.
"""
from __future__ import annotations

import base64
import html
import mimetypes
import re
import zipfile
from pathlib import Path
import xml.etree.ElementTree as ET


ROOT = Path(__file__).resolve().parents[1]
DOCX = ROOT / "实验四报告_郭梦真_2024280011.docx"
OUT = ROOT / ".report_work" / "browser_preview"
OUT.mkdir(parents=True, exist_ok=True)

W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
R = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
WP = "http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing"
PKG_REL = "http://schemas.openxmlformats.org/package/2006/relationships"


def q(ns, name):
    return f"{{{ns}}}{name}"


def text_of(element):
    return "".join(node.text or "" for node in element.iter(q(W, "t")))


def relationship_map(z):
    rels = ET.fromstring(z.read("word/_rels/document.xml.rels"))
    return {
        rel.get("Id"): rel.get("Target")
        for rel in rels.findall(q(PKG_REL, "Relationship"))
    }


def image_src(z, rel_id, rels):
    target = rels[rel_id]
    part = "word/" + target.lstrip("/")
    raw = z.read(part)
    mime = mimetypes.guess_type(part)[0] or "image/png"
    return f"data:{mime};base64,{base64.b64encode(raw).decode('ascii')}"


def para_html(p, z, rels):
    ppr = p.find(q(W, "pPr"))
    style = ""
    if ppr is not None:
        pstyle = ppr.find(q(W, "pStyle"))
        if pstyle is not None:
            style = pstyle.get(q(W, "val"))
        keep_next = ppr.find(q(W, "keepNext")) is not None
        page_break_before = ppr.find(q(W, "pageBreakBefore")) is not None
    else:
        keep_next = False
        page_break_before = False
    align_node = ppr.find(q(W, "jc")) if ppr is not None else None
    align = align_node.get(q(W, "val")) if align_node is not None else "left"

    if any(br.get(q(W, "type")) == "page" for br in p.iter(q(W, "br"))):
        return '<div class="page-break"></div>'

    pieces = []
    for run in p.findall(q(W, "r")):
        rpr = run.find(q(W, "rPr"))
        classes = []
        if rpr is not None:
            if rpr.find(q(W, "b")) is not None:
                classes.append("bold")
            if rpr.find(q(W, "i")) is not None:
                classes.append("italic")
            color = rpr.find(q(W, "color"))
            if color is not None:
                classes.append(f"color-{color.get(q(W, 'val'))}")
        drawing = run.find(q(W, "drawing"))
        if drawing is not None:
            inline = drawing.find(q(WP, "inline"))
            extent = inline.find(q(WP, "extent")) if inline is not None else None
            blip = next(iter(drawing.iter(q("http://schemas.openxmlformats.org/drawingml/2006/main", "blip"))), None)
            if extent is not None and blip is not None:
                width = int(extent.get("cx")) / 914400
                src = image_src(z, blip.get(q(R, "embed")), rels)
                pieces.append(f'<img src="{src}" style="width:{width:.2f}in">')
                continue
        text = "".join(t.text or "" for t in run.findall(q(W, "t")))
        if text:
            classes_attr = f' class="{" ".join(classes)}"' if classes else ""
            pieces.append(f"<span{classes_attr}>{html.escape(text)}</span>")

    if not pieces:
        return ""
    tag = {style: style.lower() if style else "normal"}.get(style, "normal")
    classes = [tag, align]
    if keep_next:
        classes.append("keep-next")
    if page_break_before:
        classes.append("page-break-before")
    cls = f' class="{" ".join(classes)}"'
    return f"<p{cls}>{''.join(pieces)}</p>"


def table_html(tbl, z, rels):
    grid = tbl.find(q(W, "tblGrid"))
    widths = [int(col.get(q(W, "w"))) for col in grid.findall(q(W, "gridCol"))]
    rows = []
    for index, tr in enumerate(tbl.findall(q(W, "tr"))):
        cells = []
        for width, tc in zip(widths, tr.findall(q(W, "tc"))):
            content = "".join(para_html(p, z, rels) for p in tc.findall(q(W, "p")))
            pct = width / sum(widths) * 100
            cls = "th" if index == 0 else ("alt" if index % 2 == 0 else "")
            cells.append(f'<td class="{cls}" style="width:{pct:.2f}%">{content}</td>')
        rows.append(f"<tr>{''.join(cells)}</tr>")
    cls = ' class="keep"' if len(rows) <= 9 else ""
    if len(rows) > 1:
        content = f'<thead>{rows[0]}</thead><tbody>{"".join(rows[1:])}</tbody>'
    else:
        content = "".join(rows)
    return f'<table{cls}>{content}</table>'


def main():
    with zipfile.ZipFile(DOCX) as z:
        rels = relationship_map(z)
        root = ET.fromstring(z.read("word/document.xml"))
        body = root.find(q(W, "body"))
        chunks = []
        for child in body:
            if child.tag == q(W, "p"):
                chunks.append(para_html(child, z, rels))
            elif child.tag == q(W, "tbl"):
                chunks.append(table_html(child, z, rels))

    css = """
    @page { size: A4 portrait; margin: 20mm 22mm 18mm 22mm; }
    * { box-sizing: border-box; }
    body { margin: 0; color: #222; font-family: "SimSun", "宋体", serif; }
    body { font-size: 10.5pt; line-height: 1.38; }
    p { margin: 0 0 6pt; text-align: left; orphans: 3; widows: 3; }
    .title { font-size: 25pt; font-weight: 500; letter-spacing: 2.5pt; text-align:center; margin-bottom: 9pt; }
    .subtitle { font-size: 12pt; font-style: italic; text-align:center; margin-bottom: 18pt; }
    .heading1 { font-size: 16pt; font-weight: 700; color:#183a60; margin: 20pt 0 6pt; break-after: avoid; }
    .heading2 { font-size: 12pt; font-weight: 700; color:#183a60; margin: 10pt 0 6pt; break-after: avoid; }
    .heading3 { font-size: 10.5pt; font-weight:700; color:#4f81bd; margin:10pt 0 0; break-after: avoid; }
    .center { text-align:center; }
    .bold { font-weight:700; }
    .italic { font-style:italic; }
    .page-break { break-after: page; height:0; }
    .keep-next { break-after: avoid; }
    .page-break-before { break-before: page; page-break-before: always; }
    table { width:100%; border-collapse:collapse; table-layout:fixed; margin:2pt 0 8pt; }
    table.keep { break-inside: avoid; }
    td { border:1px solid #d9d9d9; padding:4pt 5pt; vertical-align:middle; font-size:9pt; line-height:1.3; }
    td.th { background:#dce7f2; font-weight:700; text-align:center; }
    td.alt { background:#f7f9fb; }
    tr { break-inside: avoid; }
    img { max-width:100%; display:block; margin:4pt auto 2pt; break-inside:avoid; }
    p:has(img) { break-after: avoid; }
    .color-4B5563 { color:#4b5563; }
    """
    page = f"""<!doctype html>
    <html lang="zh-CN"><head><meta charset="utf-8"><title>实验四报告预览</title>
    <style>{css}</style></head><body>{''.join(chunks)}</body></html>"""
    target = OUT / "report_preview.html"
    target.write_text(page, encoding="utf-8")
    print(target)


if __name__ == "__main__":
    main()
