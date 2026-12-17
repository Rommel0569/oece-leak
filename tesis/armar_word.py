import re, os, shutil, subprocess
from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

OUT="/mnt/user-data/outputs"; B="/tmp/build"
APA={"Lyra 2022":("Lyra et al.","2022"),"Gallego 2021":("Gallego et al.","2021"),"Salazar 2024":("Salazar et al.","2024"),
"Fazekas 2017":("Fazekas y Kocsis","2020"),"Decarolis 2022":("Decarolis y Giorgiantonio","2022"),"Acikalin 2023":("Acikalin et al.","2024"),
"OSCE 2011":("OSCE","2011"),"Flores Milla y Castillo Peralta 2024":("Flores Milla y Castillo Peralta","2023"),
"Bonnett Escobar 2025":("Bonnett Escobar","2025"),"Kapoor 2023":("Kapoor y Narayanan","2023"),
"Rodríguez Saavedra 2026":("Rodríguez Saavedra et al.","2026"),"Kaufman 2012":("Kaufman et al.","2012"),
"Moreno-Torres 2012":("Moreno-Torres et al.","2012"),"Gama 2014":("Gama et al.","2014"),"Tashman 2000":("Tashman","2000"),
"Friedman 2001":("Friedman","2001"),"Lundberg 2020":("Lundberg et al.","2020"),"Salton 1988":("Salton y Buckley","1988"),
"Saito 2015":("Saito y Rehmsmeier","2015"),"Van Calster 2019":("Van Calster et al.","2019"),"Cameron 2008":("Cameron et al.","2008")}
def cites(s):
    def rep(m):
        key=m.group(1); pre=s[max(0,m.start()-2):m.start()]
        if key not in APA: return m.group(0)
        a,y=APA[key]
        if pre.endswith("(") or pre.endswith("; "): return f"{a}, {y}"
        return f"{a} ({y})"
    return re.sub(r"\[([^\]]+?)\]\((?:https?://)[^)]+\)",rep,s)

def limpiar(s):
    s=re.sub(r"^Autor: .*\n","",s,flags=re.M)
    s=re.sub(r"^\*\*Título provisional:\*\*.*\n","",s,flags=re.M)
    s=re.sub(r"^\*\*Autor:\*\*.*\n","",s,flags=re.M)
    s=re.sub(r"^\*Pendiente para el Capítulo II:\*.*\n","",s,flags=re.M)
    # quitar notas de cabecera (blockquotes iniciales tras el título)
    s=re.sub(r"^> (Borrador 1|Fuente de todas|Los parámetros|Pendiente antes)[^\n]*\n(>[^\n]*\n)*",'',s,flags=re.M)
    s=re.sub(r"^---\s*$\n","",s,flags=re.M)
    # figuras: imagen + "**Figura X.** texto" -> imagen con pie
    s=re.sub(r"!\[[^\]]*\]\(([^)]+)\)\n\n\*\*(Figura [\d.]+)\.\*\* ([^\n]+)",lambda m:f"![{m.group(2)}. {m.group(3)}]({m.group(1)}){{width={'10cm' if 'carga' in m.group(1) else '15cm'}}}",s)
    # tablas: "**Tabla X.** texto" + tabla -> tabla con caption pandoc
    def tab(m):
        cap=f"{m.group(1)}. {m.group(2)}"; table=m.group(3)
        return f"{table}\nTable: {cap}\n"
    s=re.sub(r"\*\*(Tabla [\d.]+)\.\*\* ([^\n]+)\n\n((?:\|[^\n]*\n)+)",tab,s)
    return cites(s)

partes=["Preliminares.md","Capitulo_I.md","Capitulo_II.md","Capitulo_III.md","Capitulo_IV.md","Conclusiones_Recomendaciones.md","Finales.md"]
md=""
for p in partes:
    t=open(os.path.join(OUT,p),encoding="utf-8").read()
    md+=limpiar(t)+"\n\n"
# capítulos de conclusiones sin numerar
md=md.replace("# CONCLUSIONES\n","# CONCLUSIONES {.unnumbered}\n").replace("# RECOMENDACIONES\n","# RECOMENDACIONES {.unnumbered}\n")
# índices: marcadores tras el abstract
md=md.replace("# INTRODUCCIÓN {.unnumbered}","# ÍNDICE DE CONTENIDOS {.unnumbered}\n\nTOC_CONTENIDOS\n\n# ÍNDICE DE FIGURAS {.unnumbered}\n\nTOC_FIGURAS\n\n# ÍNDICE DE TABLAS {.unnumbered}\n\nTOC_TABLAS\n\n# INTRODUCCIÓN {.unnumbered}",1)
os.makedirs(B,exist_ok=True)
open(f"{B}/tesis.md","w",encoding="utf-8").write(md)

# documento de referencia
subprocess.run(["pandoc","-o",f"{B}/ref.docx","--print-default-data-file","reference.docx"],check=True,stdout=open(f"{B}/ref.docx","wb"))
ref=Document(f"{B}/ref.docx")
def fuente(st,size,bold=None,italic=None,color=True):
    st.font.name="Arial"; st.font.size=Pt(size)
    rpr=st.element.get_or_add_rPr(); rf=rpr.find(qn("w:rFonts"))
    if rf is None: rf=OxmlElement("w:rFonts"); rpr.append(rf)
    for k in ("w:ascii","w:hAnsi","w:cs","w:eastAsia"): rf.set(qn(k),"Arial")
    for k in ("w:asciiTheme","w:hAnsiTheme","w:cstheme","w:eastAsiaTheme"):
        if rf.get(qn(k)) is not None: del rf.attrib[qn(k)]
    if bold is not None: st.font.bold=bold
    if italic is not None: st.font.italic=italic
    if color: st.font.color.rgb=RGBColor(0,0,0)
S=ref.styles
class _SS:
    def __init__(s,st): s.st=st
    def __getitem__(s,n):
        for x in s.st:
            if x.name==n: return x
        raise KeyError(n)
    def __iter__(s): return iter(s.st)
    def add_style(s,*a): return s.st.add_style(*a)
S=_SS(ref.styles)
for n in ["Normal","Body Text","First Paragraph","Compact","Block Text"]:
    if n in [s.name for s in S]:
        st=S[n]; fuente(st,12)
        pf=st.paragraph_format; pf.line_spacing=1.5; pf.space_after=Pt(6); pf.space_before=Pt(0)
        if n!="Compact": pf.alignment=WD_ALIGN_PARAGRAPH.JUSTIFY
for n,sz,al in [("Heading 1",14,WD_ALIGN_PARAGRAPH.CENTER),("Heading 2",12,WD_ALIGN_PARAGRAPH.LEFT),("Heading 3",12,WD_ALIGN_PARAGRAPH.LEFT),("Title",16,WD_ALIGN_PARAGRAPH.CENTER)]:
    st=S[n]; fuente(st,sz,bold=True,italic=(n=="Heading 3"))
    pf=st.paragraph_format; pf.alignment=al; pf.space_before=Pt(12); pf.space_after=Pt(12); pf.keep_with_next=True; pf.line_spacing=1.15
S["Heading 1"].paragraph_format.page_break_before=True
for n in ["Image Caption","Table Caption","Caption"]:
    if n in [s.name for s in S]:
        st=S[n]; fuente(st,10,italic=False); st.paragraph_format.alignment=WD_ALIGN_PARAGRAPH.CENTER; st.paragraph_format.space_after=Pt(12)
for n in ["Source Code","Verbatim Char"]:
    if n in [s.name for s in S]: S[n].font.size=Pt(9)
from docx.enum.style import WD_STYLE_TYPE
r=S.add_style("Referencias",WD_STYLE_TYPE.PARAGRAPH); r.base_style=S["Normal"]; fuente(r,12)
r.paragraph_format.left_indent=Cm(1.27); r.paragraph_format.first_line_indent=Cm(-1.27); r.paragraph_format.alignment=WD_ALIGN_PARAGRAPH.LEFT
for sec in ref.sections:
    sec.page_width=Cm(21); sec.page_height=Cm(29.7); sec.left_margin=Cm(3); sec.right_margin=Cm(3); sec.top_margin=Cm(2.5); sec.bottom_margin=Cm(2.5)
ref.save(f"{B}/ref.docx")

subprocess.run(["pandoc",f"{B}/tesis.md","-f","markdown+pipe_tables+fenced_divs","-o",f"{B}/cuerpo.docx",f"--reference-doc={B}/ref.docx",f"--resource-path={OUT}"],check=True)

doc=Document(f"{B}/cuerpo.docx")
def campo(par,instr):
    r=par.add_run(); f1=OxmlElement("w:fldChar"); f1.set(qn("w:fldCharType"),"begin"); r._r.append(f1)
    r2=par.add_run(); it=OxmlElement("w:instrText"); it.set(qn("xml:space"),"preserve"); it.text=instr; r2._r.append(it)
    r3=par.add_run(); f2=OxmlElement("w:fldChar"); f2.set(qn("w:fldCharType"),"separate"); r3._r.append(f2)
    par.add_run("Clic derecho > Actualizar campo para generar el índice.")
    r4=par.add_run(); f3=OxmlElement("w:fldChar"); f3.set(qn("w:fldCharType"),"end"); r4._r.append(f3)
for p in doc.paragraphs:
    t=p.text.strip()
    if t in ("TOC_CONTENIDOS","TOC_FIGURAS","TOC_TABLAS"):
        for r in p.runs: r.text=""
        campo(p,{"TOC_CONTENIDOS":'TOC \\o "1-3" \\h \\z \\u',"TOC_FIGURAS":'TOC \\h \\z \\t "Image Caption,1"',"TOC_TABLAS":'TOC \\h \\z \\t "Table Caption,1"'}[t])

# portada al inicio
body=doc.element.body; first=body[0]
def parr(texto="",bold=False,size=12,after=6,img=None):
    p=doc.add_paragraph(); p.alignment=WD_ALIGN_PARAGRAPH.CENTER; p.paragraph_format.space_after=Pt(after); p.paragraph_format.line_spacing=1.15
    if img: p.add_run().add_picture(img,width=Cm(5.5))
    else:
        r=p.add_run(texto); r.bold=bold; r.font.size=Pt(size); r.font.name="Arial"
    first.addprevious(p._p); return p
for t,b,sz in [("UNIVERSIDAD NACIONAL DE SAN AGUSTÍN DE AREQUIPA",True,14),("FACULTAD DE INGENIERÍA DE PRODUCCIÓN Y SERVICIOS",True,13),("ESCUELA PROFESIONAL DE INGENIERÍA DE SISTEMAS",True,13)]:
    parr(t,b,sz)
parr(after=12,img=f"{B}/logo.png")
parr("TESIS",True,14,12)
parr("Predicción de procesos de selección desiertos en la contratación pública peruana con validación temporal estricta y auditoría de fugas de datos (OECE/SEACE, 2018–2026)",True,14,18)
for t in ["Presentado por el bachiller:","Rommel Chambi","Para optar el título profesional de","Ingeniero de Sistemas","Asesor:","[Pendiente]"]:
    parr(t, t in ("Rommel Chambi","Ingeniero de Sistemas","[Pendiente]"),12,2)
parr("",after=24)
parr("Arequipa – Perú",True,12,2); parr("2026",True,12,0)
# numeración de página en pie
sec=doc.sections[0]
for s in doc.sections:
    s.page_width=Cm(21); s.page_height=Cm(29.7); s.left_margin=Cm(3); s.right_margin=Cm(3); s.top_margin=Cm(2.5); s.bottom_margin=Cm(2.5)
    fp=s.footer.paragraphs[0]; fp.alignment=WD_ALIGN_PARAGRAPH.CENTER
    r=fp.add_run(); a=OxmlElement("w:fldChar"); a.set(qn("w:fldCharType"),"begin"); r._r.append(a)
    r=fp.add_run(); i=OxmlElement("w:instrText"); i.text="PAGE"; r._r.append(i)
    r=fp.add_run(); c=OxmlElement("w:fldChar"); c.set(qn("w:fldCharType"),"end"); r._r.append(c)
    s.different_first_page_header_footer=True
for p in doc.paragraphs:
    if p.style is not None and p.style.name in ("Source Code",):
        p.alignment=WD_ALIGN_PARAGRAPH.LEFT
# actualizar campos al abrir
pass
stg=doc.settings.element
z=stg.find(qn("w:zoom"))
if z is not None:
    stg.remove(z); stg.insert(0,z)
doc.save(f"{OUT}/Tesis_Rommel_Chambi_borrador.docx")
print("ok")
