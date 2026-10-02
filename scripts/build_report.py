"""Render editable report Markdown to a paginated English PDF using bundled Python."""
import re
from pathlib import Path
from xml.sax.saxutils import escape
from reportlab.lib import colors
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.utils import ImageReader
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Image, KeepTogether

root=Path(__file__).resolve().parents[1]

style=ParagraphStyle('Body',fontName='Helvetica',fontSize=10.5,leading=17,textColor=colors.HexColor('#253d35'),spaceAfter=8,wordWrap=None,allowWidows=0,allowOrphans=0)
h1=ParagraphStyle('Title',parent=style,fontSize=26,leading=36,spaceAfter=18)
h2=ParagraphStyle('Heading',parent=style,fontSize=16,leading=23,spaceBefore=20,spaceAfter=10,keepWithNext=True)
small=ParagraphStyle('Caption',parent=style,fontSize=8.5,leading=13,textColor=colors.HexColor('#68766d'))
source=root/'docs/report/report.md'
out=root/'docs/report/XXXX-report-draft.pdf'
story=[]
for block in source.read_text().split('\n\n'):
    block=block.strip()
    if not block:continue
    match=re.fullmatch(r'!\[(.*?)\]\((.*?)\)',block)
    if match:
        path=source.parent/match[2]; width,height=ImageReader(str(path)).getSize()
        img=Image(str(path),width=480,height=480*height/width)
        story.append(KeepTogether([Spacer(1,8),img,Paragraph(escape(match[1]),small)]))
        continue
    kind=h1 if block.startswith('# ') else h2 if block.startswith('## ') else style
    text=re.sub(r'^#{1,2} ','',block).replace('\n',' ')
    html = re.sub(r"(https?://[^\s。]+)", lambda m: f'<link href="{m[0]}" color="#285e72">{m[0]}</link>', escape(text))
    story.append(Paragraph(html,kind))

def footer(canvas, doc):
    canvas.setStrokeColor(colors.HexColor('#d5ddd5')); canvas.line(48,43,547,43)
    canvas.setFont('Helvetica',8);canvas.setFillColor(colors.HexColor('#68766d'))
    canvas.drawString(48,29,'DSC5003 / ParkLab / Draft: group details and final delivery links pending')
    canvas.drawRightString(547,29,str(doc.page))
SimpleDocTemplate(str(out),pagesize=(595.28,841.89),rightMargin=54,leftMargin=54,topMargin=45,bottomMargin=61,title='ParkLab DSC5003 Technical Report Draft',author='DSC5003 Project').build(story,onFirstPage=footer,onLaterPages=footer)
print(out)
