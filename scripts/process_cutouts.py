import json,glob,os,sys
from PIL import Image,ImageOps
W,H=1524,2200; BG=(255,255,255)
import numpy as np,cv2
from PIL import ImageCms,ImageFilter
PROF=ImageCms.ImageCmsProfile(ImageCms.createProfile('sRGB')).tobytes()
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
    a=np.asarray(im.getchannel('A'),dtype=np.float32)/255
    bb=Image.fromarray(((a>0.01)*255).astype(np.uint8)).getbbox()
    pad=40; x0,y0=max(0,bb[0]-pad),max(0,bb[1]-pad); x1,y1=min(im.size[0],bb[2]+pad),min(im.size[1],bb[3]+pad)
    rgb=np.asarray(im.convert('RGB'),dtype=np.float32)[y0:y1,x0:x1]/255; a=a[y0:y1,x0:x1].copy()
    if ((a>0.02)&(a<0.98)).mean()<0.002:          # hard 1-bit mask: feather the contour
        a=cv2.erode(a,np.ones((3,3),np.uint8)); a=cv2.GaussianBlur(a,(0,0),1.6)
    ow,oh=bb[2]-bb[0],bb[3]-bb[1]; sx,sy=MARG[cls]
    top=bb[1]<=0.02*im.size[1]
    s=min((W-2*sx)/ow,((H-sy) if top else (H-2*sy))/oh)
    nw,nh=max(1,round((x1-x0)*s)),max(1,round((y1-y0)*s))
    interp=cv2.INTER_AREA if s<1 else cv2.INTER_CUBIC
    pm=cv2.resize(rgb*a[...,None],(nw,nh),interpolation=interp); ar=np.clip(cv2.resize(a,(nw,nh),interpolation=interp),0,1)
    col=np.clip(np.where(ar[...,None]>1e-3,pm/np.maximum(ar[...,None],1e-3),1),0,1)
    sw,sh_=round(ow*s),round(oh*s)
    ox=(W-sw)//2-round((bb[0]-x0)*s)
    oy=(-round((bb[1]-y0)*s)) if top else (H-sh_)//2-round((bb[1]-y0)*s)
    full=np.zeros((H,W),np.float32); colf=np.ones((H,W,3),np.float32)
    cx0,cy0=max(0,ox),max(0,oy); cx1,cy1=min(W,ox+nw),min(H,oy+nh)
    full[cy0:cy1,cx0:cx1]=ar[cy0-oy:cy1-oy,cx0-ox:cx1-ox]; colf[cy0:cy1,cx0:cx1]=col[cy0-oy:cy1-oy,cx0-ox:cx1-ox]
    can=np.ones((H,W,3),np.float32)
    if False:                                     # no synthetic shadow: Lamoda measures every non-white pixel
        sh=cv2.GaussianBlur(full,(0,0),max(6,0.012*sh_)); M=np.float32([[1,0,0],[0,1,max(4,0.01*sh_)]])
        sh=cv2.warpAffine(sh,M,(W,H)); can*=1-0.16*sh[...,None]
    can=can*(1-full[...,None])+colf*full[...,None]
    out=Image.fromarray(np.clip(can*255+0.5,0,255).astype(np.uint8))
    return out.filter(ImageFilter.UnsharpMask(radius=1.2,percent=40,threshold=2))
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
        elif int(m.group(2))>=10: life.append(im)   # on-model shots only; dimension/text shots are skipped
        else: skipped+=1
    out=[]
    for im in cuts:
        cls='small'
        if cat in ('Колье','Браслет','Цепочка'): cls='large'
        elif cat.startswith('Серьг'):
            cls='large'   # Lamoda checks all earrings against the large rulers
        out.append(packshot(im,cls))
    out+= [lifestyle(im) for im in life]
    od=f'{dst}/{sku}'; os.makedirs(od,exist_ok=True)
    for i,im in enumerate(out[:12],1):
        im.save(f'{od}/{sku}_{i:02d}.jpg','JPEG',quality=94,dpi=(72,72),icc_profile=PROF,subsampling=0)
    report[sku]=dict(cat=cat,cut=len(cuts),life=len(life),skipped_green=skipped,saved=min(len(out),12))
json.dump(report,open(f'{dst}/report.json','w'),ensure_ascii=False,indent=1)
print(json.dumps(report,ensure_ascii=False))
