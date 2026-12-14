import json,sys
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
root=Path(sys.argv[1]); frames=json.loads((root/'frames.json').read_text()); images=[]
f=ImageFont.truetype('DejaVuSansMono.ttf',19); small=ImageFont.truetype('DejaVuSansMono.ttf',15)
for i,frame in enumerate(frames):
 for phase in range(5 if frame['moves'] else 1):
  im=Image.new('RGB',(1280,720),'#10151d'); d=ImageDraw.Draw(im)
  def t(x,y,s,c='#d9e3ed',font=f): d.text((x,y),s,fill=c,font=font)
  t(24,20,'GITEV / FULL REFACTORING REPLAY'); t(890,20,'FIXTURE | MOCK LLM','#ffd166',small); t(24,60,f'{i+1:02d}/{len(frames)}  '+frame['title'],'#8bd5ff')
  marks={(p,k):m for m,p,k in frame['changes']}
  for j,p in enumerate(('semcod/project-a','semcod/parser','semcod/consumer')):
   x=24+j*416; d.rectangle((x,110,x+400,480),outline='#415368',width=2); t(x+12,125,p,'#8bd5ff',small)
   keys={k for pr,k in frame['tree'] if pr==p}|{k for pr,k in marks if pr==p}
   for n,k in enumerate(sorted(keys)):
    m=marks.get((p,k),' '); t(x+12,165+n*26,m+' '+k,{'+' :'#70df9a','-':'#ff7777','~':'#ffd166',' ':'#d9e3ed'}[m],small)
  if frame['moves']: t(32,440,'='*(phase*8+1)+'> '+frame['moves'][0]['source'][1],'#8bd5ff',small)
  d.rectangle((24,500,1256,645),outline='#415368',width=2); t(40,515,'RUNTIME / EVIDENCE','#8bd5ff'); t(40,560,frame['detail'][:125],'#ff7777' if 'FAIL' in frame['title'] else '#d9e3ed',small)
  t(40,602,'No publication | recorded fixture execution | not a live terminal capture',font=small)
  d.rectangle((24,670,1256,680),fill='#263445'); d.rectangle((24,670,24+int(1232*(i+1)/len(frames)),680),fill='#65b9ef'); images.append((im,250 if frame['moves'] else 1900))
images[0][0].save(root/'full-demo.gif',save_all=True,append_images=[x[0] for x in images[1:]],duration=[x[1] for x in images],loop=0)
