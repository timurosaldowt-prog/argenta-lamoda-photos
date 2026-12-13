# Simulate Lamoda's ruler check: bbox of non-white pixels must sit inside the ruler box.
import sys,glob,os,json,numpy as np
from PIL import Image
def check(f,thr=245):
    im=np.asarray(Image.open(f).convert('L')); h,w=im.shape; k=w/1524
    border=np.concatenate([im[:5].ravel(),im[-5:].ravel(),im[:,:5].ravel(),im[:,-5:].ravel()])
    if np.median(border)<200: return 'lifestyle',None
    ys,xs=np.where(im<thr)
    if len(xs)==0: return 'empty',None
    bb=(xs.min()/k,ys.min()/k,(w-1-xs.max())/k,(h-1-ys.max())/k)  # left,top,right,bottom margins at 1524 scale
    return 'pack',[round(v) for v in bb]
if __name__=='__main__':
    res={}
    for f in sorted(glob.glob(sys.argv[1]+'/*/*/*.jpg')):
        t,bb=check(f); res[f]=(t,bb)
    json.dump(res,open('eancheck/check.json','w'))
    import collections
    bad=collections.Counter()
    for f,(t,bb) in res.items():
        if t!='pack': continue
        l,tp,r,b=bb
        if min(l,r)<135 or b<355 or (tp<355 and tp>5): bad[f.split('/')[-3]]+=1
    print({k:v for k,v in bad.items()}, 'of', sum(1 for v in res.values() if v[0]=='pack'),'packshots')
