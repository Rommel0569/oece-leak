import re, sys
from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
from refs import REFS

SRC = "articulo.md"; OUT = sys.argv[1] if len(sys.argv) > 1 else "Articulo_Springer.docx"
FONT = "Times New Roman"
lines = open(SRC, encoding="utf-8").read().split("\n")

doc = Document()
sec = doc.sections[0]
sec.page_height, sec.page_width = Cm(29.7), Cm(21.0)
sec.left_margin = sec.right_margin = Cm(2.5); sec.top_margin = sec.bottom_margin = Cm(2.5)
st = doc.styles["Normal"]; st.font.name = FONT; st.font.size = Pt(11)
st.element.rPr.rFonts.set(qn("w:eastAsia"), FONT)
pf = st.paragraph_format; pf.space_after = Pt(6); pf.space_before = Pt(0); pf.line_spacing = 1.15

# page number footer
fp = sec.footer.paragraphs[0]; fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = fp.add_run()
for t, txt in (("begin", None), (None, "PAGE"), ("end", None)):
    if t:
        e = OxmlElement("w:fldChar"); e.set(qn("w:fldCharType"), t); r._r.append(e)
    else:
        e = OxmlElement("w:instrText"); e.set(qn("xml:space"), "preserve"); e.text = txt; r._r.append(e)
r.font.size = Pt(9)

cited = []
def num(k):
    if k not in cited: cited.append(k)
    return cited.index(k) + 1
def cite_text(keys, narrative=False):
    if narrative:
        k = keys[0]; a, y, _ = REFS[k]; return f"{a} [{num(k)}]"
    return "[" + ", ".join(str(num(k)) for k in keys) + "]"

def resolve_cites(s):
    s = re.sub(r"\[((?:@[A-Za-z0-9]+;?\s*)+)\]", lambda m: cite_text(re.findall(r"@([A-Za-z0-9]+)", m.group(1))), s)
    s = re.sub(r"@([A-Z][A-Za-z0-9]+)", lambda m: cite_text([m.group(1)], True), s)
    return s

def add_runs(p, text, size=None, bold=None, italic=None):
    text = resolve_cites(text)
    tokens = re.split(r"(\*\*[^*]+\*\*|\*[^*]+\*|`[^`]+`|\^[^^]+\^|~[^~]+~)", text)
    for t in tokens:
        if not t: continue
        if t.startswith("**"): r = p.add_run(t[2:-2]); r.bold = True
        elif t.startswith("*"): r = p.add_run(t[1:-1]); r.italic = True
        elif t.startswith("`"): r = p.add_run(t[1:-1]); r.font.name = "Courier New"; r.font.size = Pt((size or 11) - 1)
        elif t.startswith("^"): r = p.add_run(t[1:-1]); r.font.superscript = True
        elif t.startswith("~"): r = p.add_run(t[1:-1]); r.font.subscript = True
        else: r = p.add_run(t)
        if size and not t.startswith("`"): r.font.size = Pt(size)
        if bold is not None and not t.startswith("**"): r.bold = bold
        if italic is not None and not t.startswith("*"): r.italic = italic
    return p

def para(text="", align=WD_ALIGN_PARAGRAPH.JUSTIFY, **kw):
    p = doc.add_paragraph(); p.alignment = align
    if text: add_runs(p, text, **kw)
    return p

def borders(cell, top=None, bottom=None):
    tcPr = cell._tc.get_or_add_tcPr(); b = OxmlElement("w:tcBorders")
    for side, val in (("top", top), ("bottom", bottom), ("left", None), ("right", None)):
        e = OxmlElement(f"w:{side}")
        if val: e.set(qn("w:val"), "single"); e.set(qn("w:sz"), str(val)); e.set(qn("w:color"), "000000")
        else: e.set(qn("w:val"), "nil")
        b.append(e)
    tcPr.append(b)

import subprocess, zipfile, copy, os
from lxml import etree
def omml(tex):
    open("_eq.md","w").write("$$" + tex + "$$\n")
    subprocess.run(["pandoc","_eq.md","-o","_eq.docx"],check=True)
    x = etree.fromstring(zipfile.ZipFile("_eq.docx").read("word/document.xml"))
    M = "http://schemas.openxmlformats.org/officeDocument/2006/math"
    om = x.find(".//{%s}oMath" % M)
    return copy.deepcopy(om)

tcount = fcount = 0; sec_n = sub_n = 0
i = 0; pending_table = None
while i < len(lines):
    L = lines[i]
    if L.startswith("TITLE:"):
        p = para(L[6:].strip(), align=WD_ALIGN_PARAGRAPH.LEFT, size=16, bold=True); p.paragraph_format.space_after = Pt(12)
    elif L.startswith("AUTHORS:"):
        p = para(L[8:].strip(), align=WD_ALIGN_PARAGRAPH.LEFT, size=12)
    elif L.startswith("AFFIL:"):
        para(L[6:].strip(), align=WD_ALIGN_PARAGRAPH.LEFT, size=9.5, italic=False)
    elif L.startswith("CORR:"):
        p = para(L[5:].strip(), align=WD_ALIGN_PARAGRAPH.LEFT, size=9.5); p.paragraph_format.space_after = Pt(14)
    elif L.startswith("ABSTRACT:"):
        p = para(align=WD_ALIGN_PARAGRAPH.JUSTIFY); r = p.add_run("Abstract"); r.bold = True; r.font.size = Pt(10)
        p.paragraph_format.space_after = Pt(2)
        p = para(L[9:].strip(), size=10); p.paragraph_format.left_indent = Cm(0.8); p.paragraph_format.right_indent = Cm(0.8)
    elif L.startswith("KEYWORDS:"):
        p = para(align=WD_ALIGN_PARAGRAPH.LEFT); p.paragraph_format.left_indent = Cm(0.8)
        r = p.add_run("Keywords: "); r.bold = True; r.font.size = Pt(10)
        add_runs(p, L[9:].strip().replace("; ", " · "), size=10); p.paragraph_format.space_after = Pt(16)
    elif L.startswith("# "):
        sec_n += 1; sub_n = 0
        p = para(f"{sec_n}\u2003{L[2:].strip()}", align=WD_ALIGN_PARAGRAPH.LEFT, size=12, bold=True)
        p.paragraph_format.space_before = Pt(14); p.paragraph_format.keep_with_next = True
    elif L.startswith("## "):
        sub_n += 1
        p = para(f"{sec_n}.{sub_n}\u2003{L[3:].strip()}", align=WD_ALIGN_PARAGRAPH.LEFT, size=11, bold=True)
        p.paragraph_format.space_before = Pt(10); p.paragraph_format.keep_with_next = True
    elif L.strip() == "DECLARATIONS":
        p = para("Declarations", align=WD_ALIGN_PARAGRAPH.LEFT, size=12, bold=True)
        p.paragraph_format.space_before = Pt(14); p.paragraph_format.keep_with_next = True
    elif L.strip() == "REFERENCES":
        p = para("References", align=WD_ALIGN_PARAGRAPH.LEFT, size=12, bold=True)
        p.paragraph_format.space_before = Pt(14)
        for n, k in enumerate(cited, 1):
            q = para(f"{n}. " + REFS[k][2], align=WD_ALIGN_PARAGRAPH.LEFT, size=9.5)
            q.paragraph_format.left_indent = Cm(0.6); q.paragraph_format.first_line_indent = Cm(-0.6)
            q.paragraph_format.space_after = Pt(3)
    elif L.startswith("|"):
        rows = []
        while i < len(lines) and lines[i].startswith("|"):
            rows.append([c.strip() for c in lines[i].strip().strip("|").split("|")]); i += 1
        rows = [r for r in rows if not re.match(r"^:?-+:?$", r[0])]
        j = i
        while j < len(lines) and not lines[j].strip(): j += 1
        cap = lines[j] if j < len(lines) and lines[j].startswith("TABLE:") else None
        if cap: i = j
        tcount += 1
        p = para(align=WD_ALIGN_PARAGRAPH.LEFT); p.paragraph_format.keep_with_next = True
        p.paragraph_format.space_before = Pt(8); p.paragraph_format.space_after = Pt(4)
        r = p.add_run(f"Table {tcount}"); r.bold = True; r.font.size = Pt(9.5)
        if cap: add_runs(p, "  " + cap[6:].split("|")[0].strip(), size=9.5)
        t = doc.add_table(rows=len(rows), cols=len(rows[0])); t.alignment = WD_TABLE_ALIGNMENT.CENTER
        n = len(rows)
        for ri, row in enumerate(rows):
            for ci, val in enumerate(row):
                c = t.cell(ri, ci); c.text = ""; cp = c.paragraphs[0]
                cp.paragraph_format.space_after = Pt(1); cp.paragraph_format.space_before = Pt(1)
                cp.paragraph_format.line_spacing = 1.0
                cp.alignment = WD_ALIGN_PARAGRAPH.LEFT if ci == 0 else WD_ALIGN_PARAGRAPH.CENTER
                add_runs(cp, val, size=9, bold=True if row[0].startswith('Paired differences') else None)
                borders(c, top=8 if ri == 0 else (4 if ri == 1 else None), bottom=8 if ri == n - 1 else None)
        sp = doc.add_paragraph(); sp.paragraph_format.space_after = Pt(2)
        # widths proportional to content, keep table on one page
        lens=[max(len(r[c]) for r in rows) for c in range(len(rows[0]))]
        lens=[min(max(l,11),60) for l in lens]; tot=sum(lens)
        t.autofit=False
        ws=[Cm(16.0*l/tot) for l in lens]
        grid=t._tbl.tblGrid
        for gc,w in zip(grid.findall(qn("w:gridCol")),ws): gc.set(qn("w:w"),str(int(w.twips)))
        for ci,w in enumerate(ws):
            for cell in t.columns[ci].cells: cell.width=w
        for row in t.rows:
            trPr=row._tr.get_or_add_trPr(); cs=OxmlElement("w:cantSplit"); trPr.append(cs)
            for c in row.cells:
                for q in c.paragraphs: q.paragraph_format.keep_with_next=True
        if cap: i += 1
        continue
    elif L.startswith("FIGURE:"):
        f, cap, w, key = [x.strip() for x in L[7:].split("|")]
        fcount += 1
        p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER; p.paragraph_format.keep_with_next = True
        p.paragraph_format.space_before = Pt(8)
        p.add_run().add_picture(f, width=Cm(float(w)))
        p = para(align=WD_ALIGN_PARAGRAPH.JUSTIFY); p.paragraph_format.space_after = Pt(10)
        r = p.add_run(f"Fig. {fcount}"); r.bold = True; r.font.size = Pt(9.5)
        add_runs(p, "  " + cap, size=9.5)
    elif L.startswith("NOTE:"):
        p = para(align=WD_ALIGN_PARAGRAPH.JUSTIFY); p.paragraph_format.space_after = Pt(10)
        r = p.add_run("Note. "); r.italic = True; r.font.size = Pt(8.5)
        add_runs(p, L[5:].strip(), size=8.5)
        # remove the empty spacer before the note
        prev = p._p.getprevious()
        if prev is not None and prev.tag == qn("w:p") and not "".join(prev.itertext()).strip():
            prev.getparent().remove(prev)
    elif L.startswith("EQ:"):
        tex, n = [x.strip() for x in L[3:].rsplit("|", 1)]
        p = doc.add_paragraph(); p.paragraph_format.space_before = Pt(4); p.paragraph_format.space_after = Pt(6)
        ts = p.paragraph_format.tab_stops
        from docx.enum.text import WD_TAB_ALIGNMENT
        ts.add_tab_stop(Cm(8.0), WD_TAB_ALIGNMENT.CENTER); ts.add_tab_stop(Cm(16.0), WD_TAB_ALIGNMENT.RIGHT)
        p.add_run("\t")
        p._p.append(omml(tex))
        r = p.add_run(f"\t({n})")
    elif L.strip() == "BACKMATTER":
        pass
    elif L.strip() and not L.startswith("TABLE:"):
        para(L.strip())
    i += 1

missing = [k for k in REFS if k not in cited]
print("tables", tcount, "figures", fcount, "refs cited", len(cited), "uncited", missing)
doc.save(OUT); print("saved", OUT)
