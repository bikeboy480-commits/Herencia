# Dialogue panel frame v2 (Matt approved 2026-12-13). Run from the repo root.
# Dialogue panel frame v2: same geometry as v1 (rows 0-15 / 144-159 fixed, band 60-130 plain),
# village palette, wood frame, talavera corner tiles.
from PIL import Image, ImageDraw
W,H=624,160
INK='#1b1725'; W0,W1,W2,W3='#3f2a22','#5f3f2d','#83593b','#b38a5e'
GOLD,GOLDL='#e0a92f','#f4d36a'; PAPER='#f1e6d2'; RULE='#ddcdb7'; PAPERS='#e5dccb'
BLUE,BLUED,BLUEL,WHITE='#3452a8','#1f3170','#5f82d0','#f7f1e3'
im=Image.new('RGBA',(W,H),(0,0,0,0)); d=ImageDraw.Draw(im)
def rr(x0,y0,x1,y1,c,cut):  # rect with cut corners
    d.rectangle((x0+cut,y0,x1-cut,y1),fill=c); d.rectangle((x0,y0+cut,x1,y1-cut),fill=c)
    for i in range(cut): d.line((x0+cut-i,y0+i,x1-cut+i,y0+i),fill=c); d.line((x0+cut-i,y1-i,x1-cut+i,y1-i),fill=c)
rr(0,0,W-1,H-1,INK,3)
rr(1,1,W-2,H-2,W1,3)
# wood grain: light top/left edge, dark bottom/right
d.line((4,1,W-5,1),fill=W2); d.line((1,4,1,H-5),fill=W2)
d.line((4,H-2,W-5,H-2),fill=W0); d.line((W-2,4,W-2,H-5),fill=W0)
import random; random.seed(7)
for _ in range(90):
    x=random.randrange(6,W-6); y=random.choice([2,3,H-4,H-3]); d.point((x,y),fill=random.choice([W0,W2]))
for _ in range(30):
    y=random.randrange(6,H-6); x=random.choice([2,3,W-4,W-3]); d.point((x,y),fill=random.choice([W0,W2]))
rr(4,4,W-5,H-5,INK,2)
rr(5,5,W-6,H-6,GOLD,2)
d.line((7,5,W-8,5),fill=GOLDL)
rr(6,6,W-7,H-7,W3,1)
rr(7,7,W-8,H-8,PAPER,1)
# soft inner shadow under the frame
d.line((8,8,W-9,8),fill=PAPERS); d.line((8,8,8,H-9),fill=PAPERS)
for y in (23,55,132): d.line((16,y,W-17,y),fill=RULE)
# talavera corner tiles 13x13
TILE=Image.new('RGBA',(13,13),(0,0,0,0)); t=ImageDraw.Draw(TILE)
t.rectangle((0,0,12,12),fill=INK); t.rectangle((1,1,11,11),fill=WHITE)
t.rectangle((2,2,10,10),outline=BLUE)
t.polygon([(6,3),(9,6),(6,9),(3,6)],fill=BLUE); t.point((6,6),fill=GOLDL)
for p in [(6,4),(4,6),(8,6),(6,8)]: t.point(p,fill=BLUEL)
for p in [(3,3),(9,3),(3,9),(9,9)]: t.point(p,fill=BLUED)
for x,y in [(0,0),(W-13,0),(0,H-13),(W-13,H-13)]: im.alpha_composite(TILE,(x,y))
import sys
im.save(sys.argv[1] if len(sys.argv) > 1 else 'game/assets/ui/dialogue_panel.png')
raise SystemExit  # preview below needs a local screen crop
# preview over a painted screen crop with text stand-in
bg=Image.open('/home/user/herencia/content/village_greybox/assets/painted/square/screen_01.png').convert('RGBA').crop((0,0,640,360))
bg.alpha_composite(im,(8,196))
dd=ImageDraw.Draw(bg)
dd.text((8+12,196+9),'c005',fill='#743b3b'); dd.text((8+12,196+28),'(dialogue text)',fill='#191d27'); dd.text((8+12,196+62),'> reply 1      reply 2      reply 3',fill='#191d27')
bg.resize((1280,720),0).save('ui/panel_preview_2x.png')
im.resize((W*3,H*3),0).crop((0,0,600,480)).save('ui/panel_corner_3x.png')
