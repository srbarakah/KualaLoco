# atlas 1536x1024: badan 1024, optik 512 (kanan atas), roda/pelekat 512 (kanan bawah). p: r=topeng cat g=kasar b=logam
import json,glob,numpy as np,os
from PIL import Image,ImageDraw,ImageFont,ImageFilter
FB=[f for f in glob.glob('/usr/share/fonts/**/*Bold*.ttf',recursive=True) if 'Obl' not in f and 'Ital' not in f and 'Mono' not in f and 'Serif' not in f][0]
o=lambda k:Image.open(f'tex/{k}.png')
P1={'kompak':(4,5,2,3),'coupe':(7,8,9,10),'hatch':(11,12,13,14),'mpv':(17,18,15,16),'pikap':(25,26,23,24),'sedan':(27,28,29,30),'suv':(35,36,23,24),'wagon':(37,38,29,30)}
P2={'ambulans':(0,1,3),'bas':(5,6,9),'bomba':(10,11,15),'sampah':(16,17,None),'polis':(20,21,25),'servis':(26,27,30),'sekolah':(31,32,35),'teksi':(36,37,40),'lori':(41,42,None),'van':(46,47,None)}
def optik(im,f):
    q=o(f).convert('RGB').resize((512,512),Image.LANCZOS);im.paste(q,(1024,0))
def tulis(D,box,t,fill,strk=None):
    x0,y0,x1,y1=[int(v) for v in box];w,h=x1-x0,y1-y0;F=ImageFont.truetype(FB,200);b=ImageDraw.Draw(Image.new('L',(9,9))).textbbox((0,0),t,font=F,stroke_width=8 if strk else 0);T=Image.new('RGBA',(b[2]-b[0],b[3]-b[1]),(0,0,0,0));ImageDraw.Draw(T).text((-b[0],-b[1]),t,font=F,fill=fill,stroke_width=8 if strk else 0,stroke_fill=strk);T=T.resize((w,h),Image.LANCZOS).transpose(Image.FLIP_TOP_BOTTOM)
    D.paste((222,0,0,255) if t=="HENTI" else (0,0,0,0),(x0-3,y0-3,x1+3,y1+3));D.paste(T,(x0,y0),T if t=="HENTI" else None)
W_,B_,Y_,U_=(255,255,255,255),(12,12,14,255),(255,190,20,255),(0,0,180,255)
DK={3:[((72,120,240,140),'AMBULANS',W_,0),((72,275,240,296),'AMBULANS',U_,0),((125,58,185,84),'KL 14',U_,0)],9:[((11,139,213,159),'KL SENTRAL',Y_,0)],15:[((10,24,210,47),'KECEMASAN',W_,B_),((8,103,302,127),'BOMBA & PENYELAMAT',W_,B_),((153,172,295,228),'999',W_,B_),((12,264,142,290),'JENTERA',W_,B_)],
 25:[((55,90,255,114),'POLIS',W_,0),((30,155,128,201),'999',W_,0),((32,204,137,218),'KECEMASAN',W_,0),((56,253,252,292),'POLIS',B_,0)],30:[((14,24,296,54),'BANTUAN JALAN',W_,B_)],35:[((110,61,200,109),'HENTI',W_,(222,0,0,255)),((10,218,298,242),'SEKOLAH KEBANGSAAN',B_,0),((80,270,228,298),'BAS SEKOLAH',B_,0)],40:[((72,8,220,34),'TEKSI',B_,0),((28,47,278,73),'TEKSI',W_,0)]}
def simpan(k,im,p):
    im=im.convert('RGBA') if k in DEC else im.convert('RGB');im.save(f'kel/v_{k}.webp',quality=84,alpha_quality=90,method=6);p.resize((768,512),Image.BILINEAR).save(f'kel/v_{k}p.webp',quality=86,method=6);print(k,os.path.getsize(f'kel/v_{k}.webp')//1024,os.path.getsize(f'kel/v_{k}p.webp')//1024)
def cat(c,p):
    c=np.asarray(c.convert('RGB').resize((1024,1024),Image.LANCZOS)).astype(float);q=np.asarray(p.convert('RGB').resize((1024,1024),Image.NEAREST)).astype(int);m=((q[:,:,1]>15)&(q[:,:,1]<46)&(q[:,:,2]<12)).astype(float);return c,q,m
DEC=set()
for k,(b,bp,w,wp) in P1.items():
    c,q,m=cat(o(f'a{b}'),o(f'a{bp}'));V=c.max(2);r=np.percentile(V[m>0],80);g=np.clip((V/r)**.62,.25,1.1)*226
    # kawasan cat -> putih berbayang, dan garisan panel kekal gelap
    c=c*(1-m[:,:,None])+g[:,:,None]*m[:,:,None];im=Image.new('RGB',(1536,1024));im.paste(Image.fromarray(np.clip(c,0,255).astype('u1')),(0,0));optik(im,'a6');im.paste(o(f'a{w}').convert('RGB').resize((512,512),Image.LANCZOS),(1024,512))
    P=np.zeros((1024,1536,3),'u1');P[:,:1024,0]=m*255;P[:,:1024,1]=np.where(m>0,62,np.clip(q[:,:,1],40,255));P[:,:1024,2]=q[:,:,2];P[:512,1024:]=(0,18,0);z=np.asarray(o(f'a{wp}').convert('RGB').resize((512,512),0)).copy();z[:,:,0]=0;z[:,:,1]=np.clip(z[:,:,1],50,255);P[512:,1024:]=z;simpan(k,im,Image.fromarray(P))
for k,(b,bp,d) in P2.items():
    c,q,m=cat(o(f'b{b}'),o(f'b{bp}'));yy,xx=np.mgrid[0:1024,0:1024]/1024;R=np.zeros_like(m)
    if k=='polis':
        t=(c.max(2)<75)&(np.ptp(c,axis=2)<14)&(m>0);c[t]=c[t]*[.55,.8,1]+np.array([4,20,72])*(c[t].max(1)/45)[:,None].clip(.2,1.5)
    if k=='teksi':
        t=(m>0)&(c[:,:,0]>c[:,:,2]+25);v=c[:,:,0][t]/255;c[t]=np.c_[v*196,v*16,v*18]
    if k=='van':
        t=(m>0);V=c.max(2);g=np.clip(V/np.percentile(V[t],70),.25,1.1)*226;c[t]=g[t][:,None];R=t*1.
    if d is not None:DEC.add(k)
    im=Image.new('RGBA',(1536,1024),(0,0,0,255));im.paste(Image.fromarray(np.clip(c,0,255).astype('u1')),(0,0));optik(im,'b4')
    if d is not None:
        D=o(f'b{d}').convert('RGBA');s=D.size[0]/310
        for bx,t,f,st in DK[d]:tulis(D,[v*s for v in bx],t,f,st or None)
        # warnakan piksel lutsinar supaya tepi tak hitam
        D=D.resize((512,512),Image.LANCZOS);im.paste(D,(1024,512));D.save(f'kel/d_{k}.png')
    P=np.zeros((1024,1536,3),'u1');P[:,:1024,0]=R*255;P[:,:1024,1]=np.where(m>0,64,np.clip(q[:,:,1],40,255));P[:,:1024,2]=q[:,:,2];P[:512,1024:]=(0,18,0);P[512:,1024:]=(0,110,0);simpan(k,im,Image.fromarray(P))
