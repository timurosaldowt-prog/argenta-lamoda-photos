"""Fit transparent-background (cutout) jewelry photos to Lamoda rulers and crop model shots to 3:4.

Usage: python process_cutouts.py src_dir out_dir categories.json urls.json
categories.json: {"<SKU>": "Кольцо|Колье|Кулон|Серьги|Браслет"}; urls.json from match_and_download.py.
Skips shots whose file name index is _9 (Ti Sento dimension drawings) and shots of other SKUs.
"""
import json,glob,os,sys
from PIL import Image,ImageOps
W,H=1524,2200; BG=(242,242,242)
MARG={'large':(140,360),'small':(360,360)}
src,dst,meta=sys.argv[1],sys.argv[2],json.load(open(sys.argv[3]))
urls=json.load(open(sys.argv[4]))
import re
def load(f):
    im=Image.open(f)
    if im.mode=='P' or 'transparency' in im.info: im=im.convert('RGBA')
    return im
def is_cut(im):
    if im.mode!='RGBA': return False
    a=im.getchannel('A'); w,h=a.size
    return all(a.getpixel(c)<10 for c in [(2,2),(w-3,2),(2,h-3),(w-3,h-3)])
def border_mean(im):
    rgb=im.convert('RGB'); w,h=rgb.size; px=[rgb.getpixel((x,y)) for x in (5,w-6) for y in range(5,h-5,max(1,h//20))]
    return tuple(sum(c[i] for c in px)/len(px) for i in range(3))
def green(im):
    r,g,b=border_mean(im); return g>r+20 and g>b+20
def packshot(im,cls):
    a=im.getchannel('A'); bb=a.point(lambda v:255 if v>20 else 0).getbbox()
    obj=im.crop(bb); ow,oh=obj.size; sx,sy=MARG[cls]
    bw,bh=W-2*sx,H-2*sy
    s=min(bw/ow,bh/oh); nw,nh=max(1,round(ow*s)),max(1,round(oh*s))
    obj=obj.resize((nw,nh),Image.LANCZOS)
    x=(W-nw)//2; y=(H-nh)//2
    if bb[1]<=0.02*im.size[1]:  # chain cut at top of source: let it hang from top of frame
        s=min((W-2*sx)/ow,(H-sy)/oh); nw,nh=max(1,round(ow*s)),max(1,round(oh*s))
        obj=im.crop(bb).resize((nw,nh),Image.LANCZOS); x=(W-nw)//2; y=H-sy-nh
    can=Image.new('RGB',(W,H),BG); can.paste(obj,(x,y),obj); return can
def lifestyle(im):
    return ImageOps.fit(im.convert('RGB'),(W,H),Image.LANCZOS,centering=(0.5,0.45))
report={}
for d in sorted(glob.glob(f'{src}/*')):
    sku=os.path.basename(d); cat=meta.get(sku,'')
    files=sorted(glob.glob(f'{d}/*')); cuts=[];life=[];skipped=0
    names=[u.split('?')[0].split('/')[-1] for u in urls.get(sku,urls.get(sku.replace('_','/'),[]))]
    for f,n in zip(files,names):
        m=re.match(r'([0-9]+[A-Z]+)_(\d+)',n)
        if not m or m.group(1)!=sku.split('_')[0] or m.group(2)=='9': skipped+=1; continue
        im=load(f)
        if is_cut(im): cuts.append(im)
        elif green(im): skipped+=1
        else: life.append(im)
    out=[]
    for im in cuts:
        cls='small'
        if cat in ('Колье','Браслет','Цепочка'): cls='large'
        elif cat=='Серьги':
            bb=im.getchannel('A').getbbox(); cls='large' if (bb[3]-bb[1])>1.6*(bb[2]-bb[0]) else 'small'
        out.append(packshot(im,cls))
    out+= [lifestyle(im) for im in life]
    od=f'{dst}/{sku}'; os.makedirs(od,exist_ok=True)
    for i,im in enumerate(out[:12],1):
        im.save(f'{od}/{sku}_{i:02d}.jpg','JPEG',quality=92,dpi=(72,72))
    report[sku]=dict(cat=cat,cut=len(cuts),life=len(life),skipped_green=skipped,saved=min(len(out),12))
json.dump(report,open(f'{dst}/report.json','w'),ensure_ascii=False,indent=1)
print(json.dumps(report,ensure_ascii=False))
