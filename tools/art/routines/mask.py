import sys, json, numpy as np
sys.path.insert(0,'/home/user/herencia/tools/validator')
from PIL import Image, ImageDraw
from pathlib import Path
R=Path('/home/user/herencia/content/village_greybox')
def poly_mask(s):
    w,h=s['size']; im=Image.new('L',(w,h),0); d=ImageDraw.Draw(im)
    for p in s['ground']: d.polygon([tuple(q) for q in p],fill=255)
    m=np.array(im)>0
    for r in s.get('solids',[]): m[max(0,r['y']):r['y']+r['h'], max(0,r['x']):r['x']+r['w']]=False
    for sp in s.get('spots',[]):
        if sp.get('solid'):
            x,y=sp['at']; m[max(0,y-7):y+7, max(0,x-12):x+12]=False
    return m
def section(name):
    d=json.load(open(R/f'painted/{name}.json'))
    W=max(s['origin'][0]+s['size'][0] for s in d['screens']); H=max(s['origin'][1]+s['size'][1] for s in d['screens'])
    full=np.zeros((H,W),bool); img=Image.new('RGBA',(W,H))
    for s in d['screens']:
        ox,oy=s['origin']; m=poly_mask(s); full[oy:oy+m.shape[0],ox:ox+m.shape[1]]|=m
        img.alpha_composite(Image.open(R/s['image']).convert('RGBA'),(ox,oy))
    return full,img,d
if __name__=='__main__':
    name=sys.argv[1]; full,img,_=section(name)
    ov=np.array(img).copy(); ov[~full]=(ov[~full]*0.35).astype(np.uint8)
    im=Image.fromarray(ov); d=ImageDraw.Draw(im)
    for x in range(0,im.width,50): d.line([(x,0),(x,4)],fill=(255,255,0,255)); d.text((x+1,5),str(x),fill=(255,255,0,255))
    for y in range(0,im.height,50): d.line([(0,y),(4,y)],fill=(255,255,0,255)); d.text((5,y-5),str(y),fill=(255,255,0,255))
    im.save(sys.argv[2])
