"""Generate a nine-minute narrated technical draft from evidence and editable narration.

macOS say supplies explicitly labelled synthetic narration. No fabricated UI or timing.
"""
import json
import re
import subprocess
from pathlib import Path
from xml.sax.saxutils import escape
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib import colors
from reportlab.platypus import Paragraph
from reportlab.lib.styles import ParagraphStyle

root=Path(__file__).resolve().parents[1]
video=root/'docs/video';render=video/'render';render.mkdir(exist_ok=True)
pdfmetrics.registerFont(TTFont('CJK','/System/Library/Fonts/Supplemental/Arial Unicode.ttf'))
chapters=[
 ('真实数据，独立模拟','政府数据 / 本地车辆与金币 / 不向现实车场留位','home.png'),
 ('原文 → Gemini → 程序校验','原始哈希与证据 / PASS 与 ERROR 分开 / 费用版本可追溯','container-home.png'),
 ('七种车型，具体版本','政府分类与原厂规格 / 不能用座高替代车高 / 已购车辆固定版本','garage.png'),
 ('停车前，锁内重新判断','准确空位减本地占用 / 来源超过 300 秒即陈旧 / 禁止停在自己的车场','paid-start.png'),
 ('一次事务，一致结果','固定锁序与二次发现 / 唯一约束防重复 / 幂等键绑定请求内容',None),
 ('收费、付款与经营收益','600 秒以内免费 / 超过按完整时长计费 / 开始时冻结费用与经营者','paid-settlement.png'),
 ('预约是时间区间','半开区间不重复占位 / 到时重新校验 / 清退保留全部历史','reservation-completed.png'),
 ('可重复的数据库证据','真实 MySQL：72 项自动测试 / 5 万条流水 / 索引前后结果一致',None),
 ('交付与验证边界','README 与容器启动 / Schema、原始样本、来源 / 团队与线上链接待补','mobile.png'),
]
c=canvas.Canvas(str(render/'chapters.pdf'),pagesize=(1280,720))
style=ParagraphStyle('body',fontName='CJK',fontSize=24,leading=39,textColor=colors.HexColor('#284f45'),wordWrap='CJK')
for i,(title,summary,picture) in enumerate(chapters,1):
 c.setFillColor(colors.HexColor('#f6f5ee'));c.rect(0,0,1280,720,fill=1,stroke=0)
 c.setFillColor(colors.HexColor('#e67835'));c.roundRect(50,635,62,42,8,fill=1,stroke=0)
 c.setFont('CJK',22);c.setFillColor(colors.white);c.drawCentredString(81,647,f'{i:02}')
 c.setFillColor(colors.HexColor('#284f45'));c.setFont('CJK',31);c.drawString(137,645,title)
 c.setStrokeColor(colors.HexColor('#d5ddd5'));c.line(50,611,1230,611)
 c.setFont('CJK',11);c.setFillColor(colors.HexColor('#6b786d'))
 c.drawString(50,30,'DSC5003 / 泊嶼 / 技术演示草稿 · 系统合成旁白 · 待组员复核')
 c.drawRightString(1230,30,f'{i:02}:00 / 09:00')
 p=Paragraph('<br/><br/>'.join(escape(x) for x in summary.split(' / ')),style)
 w,h=p.wrap(370,500);p.drawOn(c,55,540-h)
 c.setFillColor(colors.white);c.roundRect(465,87,760,493,15,fill=1,stroke=0)
 image=root/'docs/evidence'/picture if picture else None
 if image and image.exists():
  c.drawImage(str(image),480,105,width=730,height=455,preserveAspectRatio=True,anchor='c',mask='auto')
 elif i==5:
  c.setFont('CJK',24);c.setFillColor(colors.HexColor('#284f45'))
  lines=['请求键 → 玩家 → 车场 → 车辆','锁后重新发现资源集合','收费单 + 明细 + 付款 + 收入','任何一步失败 → 全部回滚','真实剩余 1 位 → 并发 201 / 409']
  for k,line in enumerate(lines):c.drawString(515,510-k*75,line)
 elif i==8:
  c.setFont('CJK',24);c.setFillColor(colors.HexColor('#284f45'));c.drawString(510,518,'钱包查询中位耗时 / ms')
  for y,label,value,width in [(403,'无联合索引',3.715,590),(267,'玩家 + 时间',.257,41)]:
   c.setFont('CJK',18);c.drawString(510,y+49,label);c.drawRightString(1170,y+49,f'{value:.3f} ms')
   c.setFillColor(colors.HexColor('#e67835' if width>100 else '#284f45'));c.roundRect(510,y,width,30,5,fill=1,stroke=0);c.setFillColor(colors.HexColor('#284f45'))
  c.setFont('CJK',16);c.drawString(510,157,'固定种子 5003 · 热缓存 · 30 次 · 相同结果')
 else:
  c.setFont('CJK',22);c.setFillColor(colors.HexColor('#284f45'));c.drawString(515,355,'对应原始证据见项目 docs/evidence')
 c.showPage()
c.save()
subprocess.run(['pdftoppm','-r','72','-png',str(render/'chapters.pdf'),str(render/'chapter')],check=True)
parts=re.split(r'\n## ',(video/'narration.md').read_text())[1:]
manifest=[]
for i,part in enumerate(parts,1):
 title,body=part.split('\n',1);body=body.split('\n画面：')[0].strip()
 txt=video/f'voice-{i}.txt'
 if not txt.exists() or txt.read_text()!=body:txt.write_text(body)
 audio=video/f'voice-{i}.aiff'
 if not audio.exists() or audio.stat().st_mtime < txt.stat().st_mtime:subprocess.run(['say','-v','Tingting (中文（中国大陆）)','-r','180','-f',str(txt),'-o',str(audio)],check=True)
 duration=float(subprocess.check_output(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0',str(audio)],text=True))
 ratio=duration/58
 if not .5<=ratio<=2:raise ValueError(f'Chapter {i} narration duration requires revision: {duration}')
 out=render/f'part-{i}.mp4'
 subprocess.run(['ffmpeg','-y','-v','error','-loop','1','-framerate','1','-i',str(render/f'chapter-{i}.png'),'-i',str(audio),'-t','60','-vf','scale=1280:720,format=yuv420p','-r','25','-c:v','libx264','-preset','veryfast','-crf','24','-af',f'atempo={ratio:.8f},apad','-c:a','aac','-b:a','128k','-movflags','+faststart',str(out)],check=True)
 manifest.append({'chapter':i,'title':title,'original_narration_seconds':duration,'playback_tempo':ratio,'video_seconds':60,'image':chapters[i-1][2]})
 print(f'Chapter {i} rendered',flush=True)
(render/'concat.txt').write_text('\n'.join(f"file 'part-{i}.mp4'" for i in range(1,10)))
subprocess.run(['ffmpeg','-y','-v','error','-f','concat','-safe','0','-i',str(render/'concat.txt'),'-c','copy','-movflags','+faststart',str(video/'parking-technical-demo-draft.mp4')],check=True)
(video/'manifest.json').write_text(json.dumps({'duration_seconds':540,'narration':'macOS Tingting synthetic speech','status':'technical draft; team details and final distribution pending','chapters':manifest},ensure_ascii=False,indent=2))
print('9-minute technical draft rendered',flush=True)
