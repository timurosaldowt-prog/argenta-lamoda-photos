"""Fit white-background jewelry photos to Lamoda rulers (762x1100 for low-res sources), crop lifestyle shots to 3:4.

Usage: python process_white_bg.py src_dir out_dir categories.json [skip_regex]
Example skip_regex: RCONF (packaging shots).
"""
# Fit white-background packshots to Lamoda jewelry rulers; lifestyle -> 3:4 crop. Skips packaging shots.
import json,glob,os,sys,re
from PIL import Image,ImageOps,ImageChops,ImageCms
W,H=1524,2200; MARG={'large':(140,360),'small':(360,360)}
src,dst,cat=sys.argv[1],sys.argv[2],json.load(open(sys.argv[3])); skip=re.compile(sys.argv[4]) if len(sys.argv)>4 else None
prof=ImageCms.ImageCmsProfile(ImageCms.createProfile('sRGB')).tobytes()
def bpx(im):
    w,h=im.size
    return [im.getpixel((x,y)) for x in (3,w-4) for y in range(3,h-3,max(1,h//25))]+[im.getpixel((x,y)) for y in (3,h-4) for x in range(3,w-3,max(1,w//25))]
def bgcol(im):
    px=bpx(im); return tuple(sorted(c[i] for c in px)[len(px)//2] for i in range(3))
def border_white(im):
    bg=bgcol(im); px=bpx(im)
    return min(bg)>=220 and max(max(abs(c[i]-bg[i]) for i in range(3)) for c in px)<=14
import numpy as np,cv2
def bbox(im):
    a=np.asarray(im,dtype=np.int16); bg=np.array(bgcol(im),dtype=np.int16)
    m=(np.abs(a-bg).max(axis=2)>28).astype(np.uint8)
    m=cv2.morphologyEx(m,cv2.MORPH_CLOSE,np.ones((9,9),np.uint8))
    n,lab,st,_=cv2.connectedComponentsWithStats(m,8)
    keep=[i for i in range(1,n) if st[i,4]>=0.0004*m.size]
    if not keep: return (0,0)+im.size
    x0=min(st[i,0] for i in keep); y0=min(st[i,1] for i in keep)
    x1=max(st[i,0]+st[i,2] for i in keep); y1=max(st[i,1]+st[i,3] for i in keep)
    pad=6; w,h=im.size
    return (max(0,x0-pad),max(0,y0-pad),min(w,x1+pad),min(h,y1+pad))
def pack(im,cls):
    bb=bbox(im); obj=im.crop(bb); ow,oh=obj.size; sx,sy=MARG[cls]
    top=bb[1]<=0.01*im.size[1]
    s=min((W-2*sx)/ow,((H-sy) if top else (H-2*sy))/oh)
    k=1 if s<=1.15 else 0.5   # low-res source: use Lamoda's 762x1100 instead of upscaling
    cw,ch,sx2,sy2=round(W*k),round(H*k),sx*k,sy*k; s*=k
    nw,nh=round(ow*s),round(oh*s); obj=obj.resize((nw,nh),Image.LANCZOS)
    c=Image.new('RGB',(cw,ch),bgcol(im)); y=round(ch-sy2-nh) if top else (ch-nh)//2
    c.paste(obj,((cw-nw)//2,y)); return c,round(s,2)
rep={}
for d in sorted(glob.glob(f'{src}/*')):
    sku=os.path.basename(d); ct=cat.get(sku,''); out=[];ups=[];sk=0
    for f in sorted(glob.glob(f'{d}/*')):
        if skip and skip.search(os.path.basename(f)): sk+=1; continue
        im=Image.open(f).convert('RGB')
        if border_white(im):
            cls='large' if ct in ('Колье','Браслет','Цепочка') else 'small'
            if ct in ('Серьги','Серьга'):
                bb=bbox(im); cls='large' if (bb[3]-bb[1])>1.6*(bb[2]-bb[0]) else 'small'
            c,s=pack(im,cls); out.insert(len(ups),c); ups.append(round(s,2))
        else:
            k=1 if min(im.size)>=W*0.9 else 0.5
            out.append(ImageOps.fit(im,(round(W*k),round(H*k)),Image.LANCZOS,centering=(0.5,0.45)))
    os.makedirs(f'{dst}/{sku}',exist_ok=True)
    for i,im in enumerate(out[:12],1): im.save(f'{dst}/{sku}/{sku}_{i:02d}.jpg','JPEG',quality=92,dpi=(72,72),icc_profile=prof)
    rep[sku]=dict(cat=ct,saved=len(out),skipped=sk,upscale=ups)
json.dump(rep,open(f'{dst}/report.json','w'),ensure_ascii=False,indent=1); print(json.dumps(rep,ensure_ascii=False))
