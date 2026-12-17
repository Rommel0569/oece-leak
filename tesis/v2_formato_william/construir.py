import re, os, subprocess, sys
from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.section import WD_SECTION
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
from copy import deepcopy
sys.path.insert(0,"/home/claude/t2"); from fichas import F as FICHAS
D="/home/claude/t2"; B="/home/claude/t2/build"; os.makedirs(B,exist_ok=True)
TITULO="Predicción de procesos de selección desiertos en la contratación pública peruana con validación temporal estricta y auditoría de fugas de datos (OECE/SEACE, 2018–2026)"
SISTEMA="Sistema de Predicción de Procesos de Selección Desiertos (oece-leak)"
md="".join(open(f"{D}/{f}",encoding="utf-8").read()+"\n\n" for f in ["00_pre.md","01_cap1.md","02_cap2.md","03_cap3.md","04_cap4.md","05_finales.md"])
# --- numeración en orden
figs={}; tabs={}; nf=nt=0
for line in md.splitlines():
    if line.startswith("FIGURA:"):
        nf+=1; p=[x.strip() for x in line[7:].split("|")]
        if len(p)>3: figs[p[3]]=nf
    elif line.startswith("TABLA:"):
        nt+=1; p=[x.strip() for x in line[6:].split("|")]
        if len(p)>1: tabs[p[1]]=nt
    elif line.startswith("FICHA:"):
        nt+=1
md=re.sub(r"\[\[F:(\w+)\]\]",lambda m:f"Figura {figs[m.group(1)]:02d}",md)
md=re.sub(r"\[\[T:(\w+)\]\]",lambda m:f"Tabla {tabs[m.group(1)]:02d}",md)
out=[]; nf=nt=0
for line in md.splitlines():
    if line.startswith("FIGURA:"):
        nf+=1; p=[x.strip() for x in line[7:].split("|")]
        out+=[f'::: {{custom-style="Leyenda Figura"}}',f"Figura {nf:02d}. {p[1]}",":::","",f"![]({D}/img/{p[0]}){{width={p[2]}cm}}","",'::: {custom-style="Fuente"}',"Fuente: Elaboración propia",":::"]
    elif line.startswith("TABLA:"):
        nt+=1; p=[x.strip() for x in line[6:].split("|")]
        out+=['::: {custom-style="Leyenda Tabla"}',f"Tabla {nt:02d}. {p[0]}",":::"]
    elif line.startswith("FICHA:"):
        nt+=1; rf=line[6:].strip()
        out+=[f"@@FICHA_{rf}@@","",'::: {custom-style="Leyenda Tabla"}',f"Tabla {nt:02d}. Requisito Funcional {int(rf[2:])}",":::"]
    else: out.append(line)
md="\n".join(out)
open(f"{B}/tesis.md","w",encoding="utf-8").write(md)
print("figuras",nf,"tablas",nt)
subprocess.run(["pandoc",f"{B}/tesis.md","-f","markdown+pipe_tables+fenced_divs+link_attributes","-o",f"{B}/cuerpo.docx"],check=True)
doc=Document(f"{B}/cuerpo.docx")
def sty(n):
    for s in doc.styles:
        if s.name==n: return s
def fuente(st,size=12,bold=None,italic=None):
    st.font.name="Arial"; st.font.size=Pt(size); st.font.color.rgb=RGBColor(0,0,0)
    rpr=st.element.get_or_add_rPr(); rf=rpr.find(qn("w:rFonts"))
    if rf is None: rf=OxmlElement("w:rFonts"); rpr.append(rf)
    for k in list(rf.attrib): del rf.attrib[k]
    for k in ("w:ascii","w:hAnsi","w:cs","w:eastAsia"): rf.set(qn(k),"Arial")
    if bold is not None: st.font.bold=bold
    if italic is not None: st.font.italic=italic
for n in ["Normal","Body Text","First Paragraph","Compact"]:
    s=sty(n)
    if s: fuente(s); pf=s.paragraph_format; pf.line_spacing=1.15; pf.space_after=Pt(8); pf.space_before=Pt(0); pf.alignment=WD_ALIGN_PARAGRAPH.JUSTIFY
for n,sz in [("Heading 1",14),("Heading 2",12),("Heading 3",12)]:
    s=sty(n); fuente(s,sz,bold=True,italic=False); pf=s.paragraph_format; pf.space_before=Pt(12); pf.space_after=Pt(10); pf.keep_with_next=True; pf.line_spacing=1.15
    pf.alignment=WD_ALIGN_PARAGRAPH.CENTER if n=="Heading 1" else WD_ALIGN_PARAGRAPH.LEFT
sty("Heading 1").paragraph_format.page_break_before=True
sty("Heading 3").paragraph_format.left_indent=Cm(1.27)
for n,al in [("Leyenda Figura",WD_ALIGN_PARAGRAPH.CENTER),("Leyenda Tabla",WD_ALIGN_PARAGRAPH.CENTER),("Fuente",WD_ALIGN_PARAGRAPH.CENTER)]:
    s=sty(n); fuente(s,12,bold=False); s.paragraph_format.alignment=al; s.paragraph_format.space_after=Pt(10); s.paragraph_format.space_before=Pt(4); s.paragraph_format.left_indent=Cm(0)
sty("Leyenda Figura").paragraph_format.keep_with_next=True
r=sty("Referencias"); fuente(r); r.paragraph_format.left_indent=Cm(1.27); r.paragraph_format.first_line_indent=Cm(-1.27); r.paragraph_format.alignment=WD_ALIGN_PARAGRAPH.LEFT; r.paragraph_format.line_spacing=1.15
sc=sty("Source Code")
if sc: sc.paragraph_format.alignment=WD_ALIGN_PARAGRAPH.LEFT
# --- sangrías según nivel de título y saltos en títulos de capítulo
nivel=0
for p in doc.paragraphs:
    sn=p.style.name if p.style is not None else ""
    if sn=="Heading 1":
        nivel=1; t=p.text
        if t.startswith("CAPÍTULO") and ":" in t:
            a,b2=t.split(":",1)
            for r_ in p.runs: r_.text=""
            run=p.runs[0] if p.runs else p.add_run(); run.text=a+":"; run.add_break(); run2=p.add_run(b2.strip()); run2.bold=True
        continue
    if sn=="Heading 2": nivel=2; continue
    if sn=="Heading 3": nivel=3; continue
    if sn in ("Leyenda Figura","Leyenda Tabla","Fuente","Referencias") or "Source" in sn: continue
    if p._p.getparent().tag!=qn("w:body"): continue
    if nivel==2: p.paragraph_format.left_indent=Cm(1.27)
    elif nivel==3: p.paragraph_format.left_indent=Cm(2.54)
# imágenes centradas
for p in doc.paragraphs:
    if p._p.findall(".//"+qn("w:drawing")): p.alignment=WD_ALIGN_PARAGRAPH.CENTER; p.paragraph_format.left_indent=Cm(0)
# --- tablas: bordes y encabezado gris
def bordes(tbl):
    tblPr=tbl._tbl.tblPr; b=OxmlElement("w:tblBorders")
    for e in ("top","left","bottom","right","insideH","insideV"):
        el=OxmlElement(f"w:{e}"); el.set(qn("w:val"),"single"); el.set(qn("w:sz"),"4"); el.set(qn("w:color"),"000000"); b.append(el)
    for old in tblPr.findall(qn("w:tblBorders")): tblPr.remove(old)
    tblPr.append(b)
def sombra(cell,color="D9D9D9"):
    tcPr=cell._tc.get_or_add_tcPr(); sh=OxmlElement("w:shd"); sh.set(qn("w:val"),"clear"); sh.set(qn("w:color"),"auto"); sh.set(qn("w:fill"),color); tcPr.append(sh)
def ancho_total(tbl):
    tblPr=tbl._tbl.tblPr
    for old in tblPr.findall(qn("w:tblW")): tblPr.remove(old)
    w=OxmlElement("w:tblW"); w.set(qn("w:w"),"5000"); w.set(qn("w:type"),"pct"); tblPr.append(w)
for tbl in doc.tables:
    bordes(tbl); ancho_total(tbl); tbl.alignment=WD_TABLE_ALIGNMENT.CENTER
    for i,row in enumerate(tbl.rows):
        for c in row.cells:
            if i==0: sombra(c)
            for p in c.paragraphs:
                p.paragraph_format.left_indent=Cm(0); p.paragraph_format.space_after=Pt(2); p.paragraph_format.line_spacing=1.0
                p.alignment=WD_ALIGN_PARAGRAPH.CENTER if i==0 else WD_ALIGN_PARAGRAPH.LEFT
                for r_ in p.runs:
                    r_.font.size=Pt(10); r_.font.name="Arial"
                    if i==0: r_.bold=True

def anchos(tbl,total=8500):
    ncol=len(tbl.columns); L=[0]*ncol
    for row in tbl.rows:
        for j,c in enumerate(row.cells[:ncol]): L[j]=max(L[j],min(len(c.text),55))
    w=[max(x+8,16) for x in L]; s_=sum(w); w=[int(total*x/s_) for x in w]
    tblPr=tbl._tbl.tblPr
    for old in tblPr.findall(qn("w:tblW")): tblPr.remove(old)
    tw=OxmlElement("w:tblW"); tw.set(qn("w:w"),str(total)); tw.set(qn("w:type"),"dxa"); tblPr.append(tw)
    lay=OxmlElement("w:tblLayout"); lay.set(qn("w:type"),"fixed"); tblPr.append(lay)
    grid=tbl._tbl.tblGrid
    for j,gc in enumerate(grid.findall(qn("w:gridCol"))): gc.set(qn("w:w"),str(w[j]))
    for row in tbl.rows:
        for j,c in enumerate(row.cells[:ncol]):
            tcPr=c._tc.get_or_add_tcPr()
            for old in tcPr.findall(qn("w:tcW")): tcPr.remove(old)
            e=OxmlElement("w:tcW"); e.set(qn("w:w"),str(w[j])); e.set(qn("w:type"),"dxa"); tcPr.insert(0,e)
for tbl in doc.tables: anchos(tbl)
# --- fichas
def celda(c,titulo=None,texto=None,lista=None,num=False,bold_all=False):
    c.paragraphs[0].text=""
    p=c.paragraphs[0]
    if titulo: r_=p.add_run(titulo); r_.bold=True; r_.font.size=Pt(10)
    def par(t):
        q=c.add_paragraph(); q.paragraph_format.space_after=Pt(2); rr=q.add_run(t); rr.font.size=Pt(10); rr.bold=bold_all; return q
    if texto:
        if titulo: par(texto)
        else: rr=p.add_run(texto); rr.font.size=Pt(10); rr.bold=bold_all
    if lista:
        for i,t in enumerate(lista): par((f"{i+1}. " if num else "• ")+t)
    for q in c.paragraphs: q.paragraph_format.left_indent=Cm(0); q.alignment=WD_ALIGN_PARAGRAPH.JUSTIFY; q.paragraph_format.line_spacing=1.0
def ficha(rf):
    f=FICHAS[rf]; t=doc.add_table(rows=9,cols=2); bordes(t); ancho_total(t)
    rows=t.rows
    celda(rows[0].cells[0],texto=SISTEMA,bold_all=True); celda(rows[0].cells[1],texto="Código",bold_all=True)
    celda(rows[1].cells[0],texto="UNSA, 2026"); celda(rows[1].cells[1],texto=rf,bold_all=True)
    for i,(tt,key) in enumerate([("Nombre del requisito","n"),("Descripción del requisito","d")]):
        a=rows[2+i].cells[0].merge(rows[2+i].cells[1]); celda(a,titulo=tt,texto=f[key])
    celda(rows[4].cells[0],titulo="Fecha de elaboración",texto="16 / 12 / 2026"); celda(rows[4].cells[1],titulo="N° de versión",texto="1.0")
    a=rows[5].cells[0].merge(rows[5].cells[1]); celda(a,titulo="Pre-condiciones",lista=f["pre"])
    celda(rows[6].cells[0],titulo="Acciones desarrolladas por el Sistema",lista=f["s"],num=True); celda(rows[6].cells[1],titulo="Acciones desarrolladas por el Usuario",texto=f["u"])
    a=rows[7].cells[0].merge(rows[7].cells[1]); celda(a,titulo="Pos-condiciones",texto=f["post"])
    a=rows[8].cells[0].merge(rows[8].cells[1]); celda(a,titulo="Flujo alternativo",texto=f["alt"])
    for row in rows:
        row.cells[0].width=Cm(10); row.cells[1].width=Cm(5)
    for c in rows[1].cells: 
        for q in c.paragraphs: q.alignment=WD_ALIGN_PARAGRAPH.CENTER if c is rows[1].cells[1] else WD_ALIGN_PARAGRAPH.LEFT
    rows[0].cells[1].paragraphs[0].alignment=WD_ALIGN_PARAGRAPH.CENTER
    return t
for p in list(doc.paragraphs):
    m=re.fullmatch(r"@@FICHA_(RF\d\d)@@",p.text.strip())
    if m:
        t=ficha(m.group(1)); p._p.addprevious(t._tbl); p._p.getparent().remove(p._p)
# --- índices
def campo(par,instr):
    for r_ in par.runs: r_.text=""
    r_=par.add_run(); a=OxmlElement("w:fldChar"); a.set(qn("w:fldCharType"),"begin"); r_._r.append(a)
    r_=par.add_run(); i=OxmlElement("w:instrText"); i.set(qn("xml:space"),"preserve"); i.text=instr; r_._r.append(i)
    r_=par.add_run(); a=OxmlElement("w:fldChar"); a.set(qn("w:fldCharType"),"separate"); r_._r.append(a)
    par.add_run("Clic derecho > Actualizar campo para generar el índice.")
    r_=par.add_run(); a=OxmlElement("w:fldChar"); a.set(qn("w:fldCharType"),"end"); r_._r.append(a)
for p in doc.paragraphs:
    t=p.text.strip()
    if t=="TOC_CONTENIDOS": campo(p,'TOC \\o "1-3" \\h \\z \\u')
    elif t=="TOC_FIGURAS": campo(p,'TOC \\h \\z \\t "Leyenda Figura,1"')
    elif t=="TOC_TABLAS": campo(p,'TOC \\h \\z \\t "Leyenda Tabla,1"')
# --- portada
body=doc.element.body; first=body[0]
def parr(texto="",bold=False,size=12,after=6,img=None,al=WD_ALIGN_PARAGRAPH.CENTER,ind=0):
    p=doc.add_paragraph(); p.alignment=al; p.paragraph_format.space_after=Pt(after); p.paragraph_format.line_spacing=1.15; p.paragraph_format.left_indent=Cm(ind)
    if img: p.add_run().add_picture(img,width=Cm(5.5))
    else: r_=p.add_run(texto); r_.bold=bold; r_.font.size=Pt(size); r_.font.name="Arial"
    first.addprevious(p._p)
parr("UNIVERSIDAD NACIONAL DE SAN AGUSTÍN DE AREQUIPA",True,16,4)
parr("FACULTAD DE INGENIERÍA DE PRODUCCIÓN Y SERVICIOS",True,13,2)
parr("ESCUELA PROFESIONAL DE INGENIERÍA DE SISTEMAS",True,13,14)
parr(img="/tmp/build/logo.png",after=14)
parr("TESIS",True,14,10)
parr(TITULO,True,14,30)
for t,b in [("Presentado por el bachiller:",False),("Rommel Chambi",True),("Para optar el título profesional de",False),("Ingeniero de Sistemas",True),("Asesor:",False),("Dr. Víctor Manuel Cornejo Aparicio",True)]:
    parr(t,b,12,2 if not b else 10,al=WD_ALIGN_PARAGRAPH.LEFT,ind=7.5)
parr("",after=30); parr("Arequipa – Perú",True,12,2); parr("2026",True,12,0)
# --- secciones: preliminares y cuerpo con numeración reiniciada
def pie(sec):
    sec.footer.is_linked_to_previous=False
    fp=sec.footer.paragraphs[0]; fp.text=""; fp.alignment=WD_ALIGN_PARAGRAPH.RIGHT
    for kind,txt in (("begin",None),(None,"PAGE"),("end",None)):
        r_=fp.add_run()
        if kind: a=OxmlElement("w:fldChar"); a.set(qn("w:fldCharType"),kind); r_._r.append(a)
        else: i=OxmlElement("w:instrText"); i.text=txt; r_._r.append(i)
cap1=None
for p in doc.paragraphs:
    if p.style is not None and p.style.name=="Heading 1" and p.text.startswith("CAPÍTULO I:"): cap1=p; break
prev=cap1._p.getprevious()
while prev is not None and prev.tag!=qn("w:p"): prev=prev.getprevious()
final_sectPr=body.find(qn("w:sectPr"))
sp=deepcopy(final_sectPr)
for ch in list(sp):
    if ch.tag in (qn("w:headerReference"),qn("w:footerReference"),qn("w:pgNumType"),qn("w:titlePg")): sp.remove(ch)
pPr=prev.get_or_add_pPr() if hasattr(prev,"get_or_add_pPr") else None
pPr=prev.find(qn("w:pPr"))
if pPr is None: pPr=OxmlElement("w:pPr"); prev.insert(0,pPr)
pPr.append(sp)
for s in doc.sections:
    s.page_width=Cm(21); s.page_height=Cm(29.7); s.left_margin=Cm(3); s.right_margin=Cm(3); s.top_margin=Cm(2.5); s.bottom_margin=Cm(2.5)
    pie(s)
s1,s2=doc.sections[0],doc.sections[-1]
s1.different_first_page_header_footer=True
pg=OxmlElement("w:pgNumType"); pg.set(qn("w:start"),"1"); s2._sectPr.append(pg)
cap1.paragraph_format.page_break_before=False
stg=doc.settings.element; z=stg.find(qn("w:zoom"))
if z is not None: stg.remove(z); stg.insert(0,z)
doc.save("/mnt/user-data/outputs/Tesis_Rommel_Chambi_UNSA.docx"); print("ok")
