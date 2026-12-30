"""Draws the cover and link preview: builds the word "skills" from toy bricks.

    pip install numpy pillow scipy
    python docs/cover/cover.py docs/social-preview.png

glyphs.txt holds letter shapes from Inter (https://github.com/rsms/inter), under the
SIL Open Font License in INTER-LICENSE.txt. GitHub doesn't read the preview from the
repository: after a change, upload it under Settings, Social preview.
"""
import os,sys
import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import gaussian_filter
from scipy.spatial import cKDTree
W,H,K=1280,640,1280/1920   # positions below are for a picture 1920 wide
rng=np.random.default_rng(11)
HERE=os.path.dirname(os.path.abspath(__file__))
GLYPHS='glyphs.txt'
GL={}
for line in open(os.path.join(HERE,GLYPHS)):
    v=list(map(int,line.split())); at=4; cs=[]
    for _ in range(v[3]):
        n=v[at]; cs.append(np.array(v[at+1:at+1+2*n],float).reshape(-1,2)/1e4); at+=1+2*n
    GL[v[0],v[1]]=(v[2]/1e4,cs)
def rgb(h): return (np.array([int(h[i:i+2],16) for i in (1,3,5)])/255)**2.2
def width(font,s,size,track=0): return sum((GL[font,ord(c)][0]+track)*size for c in s)
def text_mask(font,s,x,y,size,track,w=W,h=H,scale=K,ss=4):
    tot=np.zeros((h*ss,w*ss),np.int8)
    for ch in s:
        adv,cs=GL[font,ord(ch)]
        for c in cs:
            p=np.c_[x+c[:,0]*size,y-c[:,1]*size]*scale*ss
            area=np.sum(c[:,0]*np.roll(c[:,1],-1)-np.roll(c[:,0],-1)*c[:,1])
            im=Image.new('1',(w*ss,h*ss)); ImageDraw.Draw(im).polygon([tuple(q) for q in p],fill=1)
            tot+=np.array(im).astype(np.int8)*(1 if area>0 else -1)
        x+=(adv+track)*size
    return (tot!=0).reshape(h,ss,w,ss).mean((1,3))
def write(img,font,s,x,y,size,col,track=-.014):
    img+=(col-img)*text_mask(font,s,x,y,size,track)[...,None]
unit=lambda a:np.array(a,float)/np.linalg.norm(a)
def ramp(a,b,x): t=np.clip((x-a)/(b-a),0,1); return t*t*(3-2*t)
KEY,WIN,STR=unit([-.55,.75,.65]),unit([-.5,.72,.55]),unit([.75,-.35,.45])
def shade(N,base,gloss,metal=False):
    L=.20+.95*np.clip((N@KEY+.35)/1.35,0,1)+.22*(.5+.5*N[:,1])
    R=np.stack([2*N[:,2]*N[:,0],2*N[:,2]*N[:,1],2*N[:,2]**2-1],-1)
    win,strip=ramp(.80,.93,R@WIN),ramp(.93,.985,R@STR); rim=(1-np.clip(N[:,2],0,1))**4
    if metal:
        sky=.50+.62*ramp(-.7,.9,R[:,1]-.45*R[:,0])+.9*win+.35*strip
        return base*sky[:,None]*(.55+.55*L[:,None])+(win*.40+rim*.10)[:,None]*np.array([1,.93,.72])
    return base*L[:,None]+((win+.35*strip+.45*rim)*gloss)[:,None]*np.array([1,.97,.94])
def put(img,cx,cy,rx,ry,rot,fn,ss=3,shadow=.35,metal=False,drop=(5,8),soft=5):
    """Draws one object. fn takes points in the object's own space (y up) and gives mask, normal, colour, gloss."""
    c,s=np.cos(rot),np.sin(rot); ex=abs(rx*c)+abs(ry*s)+3; ey=abs(rx*s)+abs(ry*c)+3
    pad=soft*3+max(drop) if shadow else 0
    x0,x1=max(0,int((cx-ex-pad)*K)),min(W,int((cx+ex+pad)*K)+2); y0,y1=max(0,int((cy-ey-pad)*K)),min(H,int((cy+ey+pad)*K)+2)
    if x1<=x0 or y1<=y0: return
    X,Y=np.meshgrid((np.arange((x1-x0)*ss)+.5)/ss+x0,(np.arange((y1-y0)*ss)+.5)/ss+y0)
    dx,dy=X/K-cx,cy-Y/K; u,v=c*dx+s*dy,-s*dx+c*dy
    near=(abs(u)<=rx+2)&(abs(v)<=ry+2); m=np.zeros(u.shape,bool); col=np.zeros(u.shape+(3,))
    mm,N,alb,gl=fn(u[near],v[near]); m[near]=mm; N=N[mm]; N=N/(np.linalg.norm(N,axis=-1,keepdims=True)+1e-9)
    N=np.stack([c*N[:,0]-s*N[:,1],s*N[:,0]+c*N[:,1],N[:,2]],-1)
    col[m]=shade(N,alb[mm],gl[mm] if np.ndim(gl) else gl,metal)
    f=lambda a:a.reshape(y1-y0,ss,x1-x0,ss,-1).sum((1,3)); n=f(m.astype(float)); a=n/ss**2
    p=img[y0:y1,x0:x1]
    if shadow:
        sh=gaussian_filter(np.pad(a[...,0],20),soft*K); sh=np.roll(sh,(round(drop[1]*K),round(drop[0]*K)),(0,1))[20:-20,20:-20,None]
        p+=(p*.25-p)*sh*shadow
    p+=(f(col)/np.maximum(n,1)-p)*a
def backdrop(c,fx=.5,fy=.4,fall=.30):
    X,Y=np.meshgrid(np.arange(W)/W,np.arange(H)/H)
    return (1-fall*np.clip(((X-fx)*1.5)**2+((Y-fy)**2)*1.2,0,1))[...,None]*rgb(c)
def cast(img,m,amount=.4,dx=7,dy=11,soft=9):
    """A soft shadow behind a whole word; m is a full-size mask."""
    s=np.roll(gaussian_filter(m,soft*K),(round(dy*K),round(dx*K)),(0,1))[...,None]; img-=img*.8*s*amount
def save(img,path):
    o=np.clip(img,0,1)**.4545*255+rng.uniform(-.5,.5,(H,W,1)); Image.fromarray(o.clip(0,255).round().astype('uint8')).save(path,optimize=True)
# ---- Toy bricks, seen from the side
U,RH=44,40
def brick(n,paint,studs,h=RH,label=None):
    """n studs wide, centred; studs lists which ones stick out on top."""
    w=n*U-1.6; hh=h-1.6
    def fn(u,v):
        def dist(u,v): x=abs(u)-w/2+3; y=abs(v)-hh/2+3; return np.hypot(np.maximum(x,0),np.maximum(y,0))+np.minimum(np.maximum(x,y),0)-3
        d=dist(u,v); m=d<=0; b=np.clip(1+d/4.5,0,1)
        gx=(dist(u+.5,v)-dist(u-.5,v)); gy=(dist(u,v+.5)-dist(u,v-.5))
        N=np.stack([gx*b*.95,gy*b*.95+.06,np.sqrt(np.clip(1-(b*.95)**2,.08,1))],-1)
        for i in studs:
            c=(i+.5)*U-n*U/2; q=(u-c)/(U*.31); s=(abs(q)<1)&(v>hh/2-1)&(v<hh/2+U*.20)&~m
            top=ramp(hh/2+U*.12,hh/2+U*.20,v)
            N[s]=np.stack([q*.92,top*.8,np.sqrt(np.clip(1-(q*.92)**2,.05,1))],-1)[s]; m=m|s
        alb=np.repeat(paint[None],len(u),0)
        if label is not None:
            i=((u+w/2)*4).astype(int).clip(0,label.shape[1]-1); j=((hh/2-v)*4).astype(int).clip(0,label.shape[0]-1)
            t=(label[j,i]*(d<=0))[:,None]; ink=rgb('#ffffff') if paint.mean()<.45 else rgb('#15161a'); alb=alb*(1-t)+ink*t
        return m,N,alb,.55
    return fn
FONT={'s':['.XXXXXX.','XXXXXXXX','XXX.....','XXXXXXX.','.XXXXXXX','.....XXX','XXXXXXXX','.XXXXXX.'],
 'k':['XXX......']*3+['XXX..XXXX','XXX.XXXX.','XXXXXXX..','XXXXXX...','XXXXXX...','XXXXXXX..','XXX.XXXX.','XXX..XXXX'],
 'i':['XXX','XXX','...']+['XXX']*8,'l':['XXX']*11}
BLUES=[rgb(c) for c in ('#1f5fd6','#2a72ea','#1a4fb8','#2f80f5')]; POP=[rgb(c) for c in ('#e8372c','#ffffff','#16a06a')]
def card(ss=3):
    img=backdrop('#ffcb2e',.5,.35,.22); ink=rgb('#15161a'); G=np.zeros((13,40),bool); at=0
    for ch in 'skills':
        r=FONT[ch]
        for j,row in enumerate(r):
            for i,c in enumerate(row): G[13-len(r)+j,at+i]=c=='X'
        at+=len(r[0])+1
    x0=102; bottom=800; write(img,0,'agent-',88,262,250,ink,-.022)
    full=np.kron(G[:,:39],np.ones((RH,U))); sh=np.zeros((960,1920)); y0=bottom-13*RH; sh[y0:bottom,x0:x0+full.shape[1]]=full
    cast(img,np.array(Image.fromarray((sh*255).astype('uint8')).resize((W,H),Image.BOX))/255,.55)
    for j in range(12,-1,-1):
        i=0
        while i<39:
            if not G[j,i]: i+=1; continue
            e=i
            while e<39 and G[j,e]: e+=1
            left=e-i; n=min(left,int(rng.choice([1,2,2,3,4])))
            if left-n==1 and n<4: n+=1
            paint=(POP[rng.integers(3)] if rng.random()<.13 else BLUES[rng.integers(4)])*rng.uniform(.93,1.05)
            studs=[k for k in range(n) if j==0 or not G[j-1,i+k]]
            put(img,x0+(i+n/2)*U,bottom-(12-j+.5)*RH,n*U/2,RH/2+U*.22,0,brick(n,paint,studs),ss,0); i+=n
    for x,y,r,s,c in [(1015,92,-.10,'/code-review',BLUES[1]),(1395,62,.09,'/ssot-check',POP[0]),(1735,112,-.13,'/recover',POP[1]),(1590,196,.06,'/reconcile',BLUES[2]),(1130,214,.12,'/eval-integrity',POP[2])]:
        h=62; f=36; tw=width(1,s,f,0); n=int(np.ceil((tw+34)/U)); w=n*U-1.6
        lab=np.array(Image.fromarray((text_mask(1,s,(w-tw)/2,h/2+f*.25,f,0,(int(w)+1)*4,h*4,4,2)*255).astype('uint8')))/255
        put(img,x,y,n*U/2,h/2+U*.22,r,brick(n,c,list(range(n)),h,lab),4,.6,drop=(9,15),soft=8)
    s='Workflows you can install into a coding agent.'; write(img,1,s,94,896,min(66,1720/width(1,s,1,-.014)),ink)
    return img
if __name__=='__main__': save(card(),sys.argv[1])
