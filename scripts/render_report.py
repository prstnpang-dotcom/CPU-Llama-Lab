"""Render evidence-backed English Markdown reports to local PDFs (ReportLab)."""
import argparse, re
from pathlib import Path
from xml.sax.saxutils import escape
from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image, Preformatted

def inline(s):
    s=escape(s)
    s=re.sub(r'\[([^\]]+)\]\(([^)]+)\)',lambda m:f'<link href="{m[2]}" color="#245a87">{m[1]}</link>',s)
    s=re.sub(r'\*\*(.*?)\*\*',r'<b>\1</b>',s)
    s=re.sub(r'`([^`]+)`',r'<font name="Courier">\1</font>',s)
    return s

def render(source,output):
    source=Path(source);output=Path(output);output.parent.mkdir(parents=True,exist_ok=True)
    styles=getSampleStyleSheet()
    styles.add(ParagraphStyle(name='BodyReport',fontName='Helvetica',fontSize=9.5,leading=13,spaceAfter=7))
    styles.add(ParagraphStyle(name='CellReport',fontName='Helvetica',fontSize=8,leading=10,spaceAfter=0,wordWrap='CJK'))
    styles.add(ParagraphStyle(name='CodeReport',fontName='Courier',fontSize=7,leading=9,spaceAfter=8))
    styles['Title'].fontSize=21;styles['Title'].leading=25;styles['Title'].alignment=TA_LEFT
    styles['Heading1'].fontSize=14;styles['Heading1'].leading=18
    styles['Heading2'].fontSize=11;styles['Heading2'].leading=14
    flow=[];lines=source.read_text(encoding='utf8').splitlines();i=0
    width=7.05*inch
    while i<len(lines):
        line=lines[i].strip()
        if not line: i+=1;continue
        if line.startswith('```'):
            code=[];i+=1
            while i<len(lines) and not lines[i].strip().startswith('```'):code.append(lines[i]);i+=1
            flow.append(Preformatted('\n'.join(code),styles['CodeReport'],maxLineLength=95));i+=1;continue
        image=re.fullmatch(r'!\[([^\]]*)\]\(([^)]+)\)',line)
        if image:
            path=(source.parent/image[2]).resolve()
            obj=Image(str(path));factor=min(width/obj.imageWidth,4.5*inch/obj.imageHeight)
            obj.drawWidth=obj.imageWidth*factor;obj.drawHeight=obj.imageHeight*factor
            flow.extend([obj,Paragraph(inline(image[1]),styles['Caption'] if 'Caption' in styles else styles['BodyReport'])]);i+=1;continue
        if line.startswith('|'):
            rows=[]
            while i<len(lines) and lines[i].strip().startswith('|'):
                cells=lines[i].strip().strip('|').split('|')
                if not all(re.fullmatch(r'\s*:?-+:?\s*',c) for c in cells): rows.append([Paragraph(inline(c.strip()),styles['CellReport']) for c in cells])
                i+=1
            n=max(map(len,rows));rows=[r+[Paragraph('',styles['CellReport'])]*(n-len(r)) for r in rows]
            table=Table(rows,colWidths=[width/n]*n,repeatRows=1,hAlign='LEFT')
            table.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#e8eef3')),('VALIGN',(0,0),(-1,-1),'TOP'),('LINEBELOW',(0,0),(-1,0),.6,colors.HexColor('#a0acb7')),('BOTTOMPADDING',(0,0),(-1,-1),6),('TOPPADDING',(0,0),(-1,-1),6)]))
            flow.extend([table,Spacer(1,9)]);continue
        heading=re.match(r'^(#{1,4})\s+(.*)',line)
        if heading:
            level=len(heading[1]);style='Title' if level==1 else 'Heading1' if level==2 else 'Heading2'
            flow.append(Paragraph(inline(heading[2]),styles[style]));i+=1;continue
        if line in ['---','***']: flow.append(Spacer(1,8));i+=1;continue
        if re.match(r'^[-*] ',line):
            flow.append(Paragraph(inline(line[2:]),styles['BodyReport'],bulletText='-'));i+=1;continue
        paragraph=[line];i+=1
        while i<len(lines) and lines[i].strip() and not re.match(r'^(#|\||```|!\[|[-*] )',lines[i].strip()):paragraph.append(lines[i].strip());i+=1
        flow.append(Paragraph(inline(' '.join(paragraph)),styles['BodyReport']))
    def footer(canvas,doc):
        canvas.setFont('Helvetica',8);canvas.setFillColor(colors.HexColor('#5a6670'))
        canvas.drawString(40,25,'CPU-Llama-Lab | Technical report | AI-assisted work disclosed')
        canvas.drawRightString(572,25,str(doc.page))
    doc=SimpleDocTemplate(str(output),pagesize=(612,792),leftMargin=40,rightMargin=64,topMargin=38,bottomMargin=43,title=source.stem,author='CPU-Llama-Lab project')
    doc.build(flow,onFirstPage=footer,onLaterPages=footer)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--source',required=True);p.add_argument('--out',required=True)
    a=p.parse_args();render(a.source,a.out)
