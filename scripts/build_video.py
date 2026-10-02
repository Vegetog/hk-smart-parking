"""Generate a nine-minute narrated technical draft from evidence and editable narration.

macOS say supplies explicitly labelled synthetic English narration. No fabricated UI or timing.
"""
import json
import re
import subprocess
from pathlib import Path
from xml.sax.saxutils import escape
from reportlab.pdfgen import canvas
from reportlab.lib import colors
from reportlab.platypus import Paragraph
from reportlab.lib.styles import ParagraphStyle

root=Path(__file__).resolve().parents[1]
video=root/'docs/video';render=video/'render';render.mkdir(exist_ok=True)

chapters=[
 ('Real data, simulated parking','Government sources / Local vehicles and coins / No real-world reservations','english-home.png'),
 ('Source text to validated rules','Raw hashes and evidence / Distinct PASS and ERROR outcomes / Versioned rates','english-detail.png'),
 ('Seven classes, specific variants','Manufacturer height evidence / Versioned specifications / Auditable sources','english-garage.png'),
 ('Check again before parking','Source spaces minus local occupancy / Operator timestamp: 300-second limit / Recheck inside the transaction','english-detail.png'),
 ('One transaction, consistent results','Ordered locks and rediscovery / Unique database constraints / Replayable requests',None),
 ('Charges and operator income','Up to 600 seconds free / Longer stays: full duration, rounded up / Rate and recipient frozen at start','english-parking.png'),
 ('Reservations are time intervals','Half-open intervals / Capacity checked again at start / History retained after cleanup','english-reservations.png'),
 ('Reproducible database evidence','75 tests on real MySQL / 50,000 synthetic ledger rows / Same results before and after indexing',None),
 ('Delivery and review','Reproduction steps and source evidence / English report and video / Team details and publishing pending','english-mobile.png'),
]
c=canvas.Canvas(str(render/'chapters.pdf'),pagesize=(1280,720))
style=ParagraphStyle('body',fontName='Helvetica',fontSize=24,leading=39,textColor=colors.HexColor('#284f45'),wordWrap=None)
for i,(title,summary,picture) in enumerate(chapters,1):
 c.setFillColor(colors.HexColor('#f6f5ee'));c.rect(0,0,1280,720,fill=1,stroke=0)
 c.setFillColor(colors.HexColor('#e67835'));c.roundRect(50,635,62,42,8,fill=1,stroke=0)
 c.setFont('Helvetica',22);c.setFillColor(colors.white);c.drawCentredString(81,647,f'{i:02}')
 c.setFillColor(colors.HexColor('#284f45'));c.setFont('Helvetica',31);c.drawString(137,645,title)
 c.setStrokeColor(colors.HexColor('#d5ddd5'));c.line(50,611,1230,611)
 c.setFont('Helvetica',11);c.setFillColor(colors.HexColor('#6b786d'))
 c.drawString(50,30,'DSC5003 / ParkLab / TECHNICAL DRAFT · Synthetic narration · Team review pending')
 c.drawRightString(1230,30,f'{i:02}:00 / 09:00')
 p=Paragraph('<br/><br/>'.join(escape(x) for x in summary.split(' / ')),style)
 w,h=p.wrap(370,500);p.drawOn(c,55,540-h)
 c.setFillColor(colors.white);c.roundRect(465,87,760,493,15,fill=1,stroke=0)
 image=root/'docs/evidence'/picture if picture else None
 if image and image.exists():
  c.drawImage(str(image),480,105,width=730,height=455,preserveAspectRatio=True,anchor='c',mask='auto')
 elif i==5:
  c.setFont('Helvetica',24);c.setFillColor(colors.HexColor('#284f45'))
  lines=['Request ID > Player > Park > Vehicle','Rediscover resources after locking','Charge + Lines + Debit + Income','Any failure: roll back the transaction','Last real-source space: HTTP 201 / 409']
  for k,line in enumerate(lines):c.drawString(515,510-k*75,line)
 elif i==8:
  c.setFont('Helvetica',24);c.setFillColor(colors.HexColor('#284f45'));c.drawString(510,518,'Wallet query median / ms')
  for y,label,value,width in [(403,'No compound index',3.715,590),(267,'Player + time',.257,41)]:
   c.setFont('Helvetica',18);c.drawString(510,y+49,label);c.drawRightString(1170,y+49,f'{value:.3f} ms')
   c.setFillColor(colors.HexColor('#e67835' if width>100 else '#284f45'));c.roundRect(510,y,width,30,5,fill=1,stroke=0);c.setFillColor(colors.HexColor('#284f45'))
  c.setFont('Helvetica',16);c.drawString(510,157,'Seed 5003 · Warm cache · 30 runs · Same results')
 else:
  c.setFont('Helvetica',22);c.setFillColor(colors.HexColor('#284f45'));c.drawString(515,355,'Original records: docs/evidence')
 c.showPage()
c.save()
subprocess.run(['pdftoppm','-r','72','-png',str(render/'chapters.pdf'),str(render/'chapter')],check=True)
parts=re.split(r'\n## ',(video/'narration.md').read_text())[1:]
manifest=[]
for i,part in enumerate(parts,1):
 title,body=part.split('\n',1);body=body.split('\nVisual:')[0].strip()
 txt=video/f'voice-{i}.txt'
 if not txt.exists() or txt.read_text()!=body:txt.write_text(body)
 audio=video/f'voice-{i}.aiff'
 if not audio.exists() or audio.stat().st_mtime < txt.stat().st_mtime:subprocess.run(['say','-v','Daniel (英语（英国）)','-r','165','-f',str(txt),'-o',str(audio)],check=True)
 duration=float(subprocess.check_output(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0',str(audio)],text=True))
 ratio=duration/58
 if not .5<=ratio<=2:raise ValueError(f'Chapter {i} narration duration requires revision: {duration}')
 out=render/f'part-{i}.mp4'
 subprocess.run(['ffmpeg','-y','-v','error','-loop','1','-framerate','1','-i',str(render/f'chapter-{i}.png'),'-i',str(audio),'-t','60','-vf','scale=1280:720,format=yuv420p','-r','25','-c:v','libx264','-preset','veryfast','-crf','24','-af',f'atempo={ratio:.8f},apad','-c:a','aac','-b:a','128k','-movflags','+faststart',str(out)],check=True)
 manifest.append({'chapter':i,'title':title,'original_narration_seconds':duration,'playback_tempo':ratio,'video_seconds':60,'image':chapters[i-1][2]})
 print(f'Chapter {i} rendered',flush=True)
(render/'concat.txt').write_text('\n'.join(f"file 'part-{i}.mp4'" for i in range(1,10)))
subprocess.run(['ffmpeg','-y','-v','error','-f','concat','-safe','0','-i',str(render/'concat.txt'),'-c','copy','-movflags','+faststart',str(video/'parking-technical-demo-draft.mp4')],check=True)
(video/'manifest.json').write_text(json.dumps({'duration_seconds':540,'narration':'macOS Daniel synthetic English speech','status':'technical draft; team details and final distribution pending','chapters':manifest},ensure_ascii=False,indent=2))
print('9-minute technical draft rendered',flush=True)
