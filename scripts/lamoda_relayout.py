# Final pass: re-place every white-background packshot by its visible (non-white) bbox on Lamoda rulers.
import sys,glob,os,json,numpy as np,cv2
from PIL import Image,ImageCms
W,H=1524,2200; INSET=12; PROF=ImageCms.ImageCmsProfile(ImageCms.createProfile('sRGB')).tobytes()
LARGE={'Колье','Браслет','Цепочка','Серьги','Серьга'}; TOP={'Колье','Подвеска','Кулон','Цепочка'}
def is_white_pack(a):
    b=np.concatenate([a[:6].reshape(-1,3),a[-6:].reshape(-1,3),a[:,:6].reshape(-1,3),a[:,-6:].reshape(-1,3)])
    return np.percentile(b.min(axis=1),5)>=236
def relayout(f,cat):
    im=Image.open(f).convert('RGB'); a=np.asarray(im)
    if not is_white_pack(a): return 'skip'
    g=a.min(axis=2); m=(g<248).astype(np.uint8); m=cv2.morphologyEx(m,cv2.MORPH_CLOSE,np.ones((7,7),np.uint8))
    n,lab,st,_=cv2.connectedComponentsWithStats(m,8); keep=[i for i in range(1,n) if st[i,4]>=0.0002*m.size]
    if not keep: return 'empty'
    x0=min(st[i,0] for i in keep); y0=min(st[i,1] for i in keep); x1=max(st[i,0]+st[i,2] for i in keep); y1=max(st[i,1]+st[i,3] for i in keep)
    obj=a[y0:y1,x0:x1].astype(np.float32)
    obj=np.where(obj.min(axis=2,keepdims=True)>=250,255,obj)   # pure white around the piece
    sx,sy=(140,360) if cat in LARGE else (360,360)
    sx+=INSET; sy+=INSET   # stay clearly inside the rulers: Lamoda rejects even 1-2 px of overlap
    top=cat in TOP and (x1-x0)>0 and y0<=0.02*a.shape[0]+2
    oh,ow=obj.shape[:2]
    s=min((W-2*sx)/ow,((H-sy) if top else (H-2*sy))/oh)
    nw,nh=max(1,round(ow*s)),max(1,round(oh*s))
    r=cv2.resize(obj,(nw,nh),interpolation=cv2.INTER_AREA if s<1 else cv2.INTER_CUBIC)
    can=np.full((H,W,3),255,np.float32); x=(W-nw)//2; y=0 if top else (H-nh)//2
    can[y:y+nh,x:x+nw]=r
    out=Image.fromarray(np.clip(can,0,255).astype(np.uint8))
    out.save(f,'JPEG',quality=94,dpi=(72,72),icc_profile=PROF,subsampling=0); return 'ok'
if __name__=='__main__':
    root,catf=sys.argv[1],sys.argv[2]; cat=json.load(open(catf)); st={}
    for f in sorted(glob.glob(root+'/*/*/*.jpg')):
        sku=f.split('/')[-2]; r=relayout(f,cat.get(sku,'')); st[r]=st.get(r,0)+1
    print(st)
