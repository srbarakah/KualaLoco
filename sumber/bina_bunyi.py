# bank bunyi enjin: gelung mono 16-bit 24 kHz tanpa sambungan, satu fail .bin setiap enjin
import numpy as np,subprocess,json,glob,re,os
SR=24000;TP='src/tp/static/sounds/';ST='src/st/public/audio/engines/'
def dec(f):return np.frombuffer(subprocess.run(['ffmpeg','-v','error','-i',f,'-ac','1','-ar',str(SR),'-f','f32le','-'],capture_output=True).stdout,'<f4').astype(float)
def rms(x):return np.sqrt((x**2).mean())
def nada(x,lo,hi):
    y=x-np.convolve(x,np.ones(480)/480,'same');Y=np.abs(np.fft.rfft(y,2**17))**2;a=np.fft.irfft(Y);a/=a[0];n=np.arange(int(SR/hi),int(SR/lo));k=n[a[n].argmax()];return SR/k,a[k]
def gelung(x,mn=.45):
    """cari titik sambung paling serupa, silang 50 ms"""
    f=int(.05*SR);best=(-9,0);a=x[:f]
    for e in range(int(max(mn*SR,len(x)*.6)),len(x)-f,3):
        b=x[e:e+f];c=(a@b)/(np.sqrt((a@a)*(b@b))+1e-9)
        if c>best[0]:best=(c,e)
    c,e=best;t=(np.arange(f)+.5)/f;p=1 if c>.6 else .5;o=x[:e].copy();o[:f]=x[:f]*t**p+x[e:e+f]*(1-t)**p;return o,c
def rata(y):
    e=np.sqrt(np.convolve(np.r_[y[-1440:],y,y[:1440]]**2,np.hanning(1440)/np.hanning(1440).sum(),'same')[1440:-1440]);return y/(e+.15*e.mean())*e.mean()
def panjang(y,sec=2.6):
    """sambung cebisan pada fasa yang sepadan supaya gelung pendek tak berdenyut"""
    y=rata(y);z=np.r_[y,y,y];n=len(y);f=int(.035*SR);rg=np.random.default_rng(7);o=z[:int(.3*SR)].copy();t=(np.arange(f)+.5)/f
    while len(o)<sec*SR:
        g=int(rg.uniform(.22,.4)*SR);a=o[-f:];s0=int(rg.uniform(0,n));C=[(a@z[s0+k:s0+k+f])/np.sqrt((z[s0+k:s0+k+f]**2).sum()+1e-9) for k in range(0,700,2)];k=s0+2*int(np.argmax(C));k%=n
        o=np.r_[o[:-f],a*(1-t)+z[k:k+f]*t,z[k+f:k+g]]
    return gelung(o,1.8)[0]
def bank(nm,L,meta):
    """L: (rpm,layer 0=on 1=off,data,aras)"""
    H=[];D=[];n=0
    for r,l,x,g in L:
        x=x-x.mean();x=x/rms(x)*g;pk=np.abs(x).max();x=np.tanh(x*1.0)/1.0 if pk>.95 else x;H.append([round(float(r),1),l,n,len(x)]);D.append(np.round(np.clip(x,-1,1)*32767).astype('<i2'));n+=len(x)
    h=json.dumps(dict(sr=SR,L=H,**meta)).encode();h+=b' '*((4-(len(h)+4)%4)%4);open(f'keluar/{nm}.bin','wb').write(np.uint32(len(h)).tobytes()+h+b''.join(d.tobytes() for d in D));print(nm,[(a[0],a[1],round(a[3]/SR,2)) for a in H],round(n*2/1e6,2),'MB')
os.makedirs('keluar',exist_ok=True)
G=lambda r,idle,red,l:(.085+.10*((r-idle)/(red-idle))**.7)*(1 if l==0 else .62)
# --- rakaman sebenar ---
for nm,cyl,red in(('petrol',4,6200),('diesel',4,3200),('van',6,3600)):
    L=[];P=[]
    for f in sorted(glob.glob(ST+nm+'/*-on.m4a'),key=lambda f:int(re.search(r'(\d+)-on',f)[1])):
        r=int(re.search(r'(\d+)-on',f)[1]);x=dec(f)[int(.03*SR):-int(.03*SR)];ff=r*cyl/120;f0,c=nada(x,ff*.62,ff*1.6);rr=f0*120/cyl;print(' ',nm,r,'-> diukur',round(rr),'yakin',round(c,2));y,c2=gelung(x,.35);y=panjang(y) if len(y)<2*SR else rata(y);P.append((r,rr if c>.15 else r,y))
    q=[p[1] for p in P]
    if any(b<a*1.1 for a,b in zip(q,q[1:])):q=[p[0] for p in P]
    for (r,_,y),rr in zip(P,q):
        L.append((rr,0,y,G(rr,q[0],red,0)));Y=np.fft.rfft(y);w=np.fft.rfftfreq(len(y),1/SR);L.append((rr,1,np.fft.irfft(Y/np.sqrt(1+(w/1500)**4),len(y)),G(rr,q[0],red,1)))
    bank(nm,L,dict(idle=q[0],red=red,cyl=cyl))
# --- enjin prestasi: simulasi fizik engine-sim ---
for nm,src,idle,red,on,off in(('v8','v8',690,6500,(1200,1800,2500,3200,4000,4800,5600,6300),(1200,2500,4000,5600)),('v10','lfa',901,9000,(1300,2000,2800,3700,4600,5600,6700,7800,8800),(1300,2800,4600,6700,8800)),('v8s','f136',1058,9000,(1300,2000,2800,3700,4600,5600,6700,7800,8800),(1300,2800,4600,6700,8800)),('flat6','gt3',923,9000,(1400,2100,2900,3800,4800,5800,6800,7800,8800),(1400,2900,4800,6800,8800)),('i6','i6',1023,6500,(1300,1700,2200,2800,3500,4200,5000,5700,6400),(1300,2200,3500,5000,6400)),('boxer','boxer',750,6500,(1000,1500,2200,2800,3500,4300,5300,6400),(1000,2200,3500,5300)),('i4','i4',748,8400,(1000,1500,2200,2900,3800,4900,6300,8200),(1000,2200,3800,6300)),('v12','v12',1406,9000,(1900,2500,3200,4000,4900,5900,7000,8000,8900),(1900,3200,4900,7000,8900)),('f1','f1',3770,17000,(4900,6300,8000,10000,12300,14800,16800),(4900,8000,12300,16800))):
    L=[];x=dec(TP+f'{src}-ex-idle.ogg')[int(.02*SR):];x=x[:int(3.2*SR)];y,_=gelung(x,2);L+=[(idle,0,y,.085),(idle,1,y,.07)]
    for l,R in((0,on),(1,off)):
        for r in R:
            k='on' if l==0 else 'off';x=.7*dec(TP+f'{src}-ex-{k}-{r}.ogg');z=dec(TP+f'{src}-es-{k}-{r}.ogg');m=min(len(x),len(z));x=x[:m]+.5*z[:m];a=int(.02*SR);cy=120/r;n=round(max(1,round(1.5/cy))*cy*SR);n=min(n,m-a-10);y=x[a:a+n];L.append((r,l,y,G(r,idle,red,l)))
    s=dec(TP+f'{src}-ex-start.ogg');s=s[:int(3*SR)];s[-6000:]*=np.linspace(1,0,6000);L.append((-1,2,s,.09));bank(nm,L,dict(idle=idle,red=red))
# --- kapcai / skuter: satu silinder, denyut ekzos melalui gema enjin sebenar (ir MIT) ---
ir=dec('src/tp/static/live/ir-engine.wav');ir=ir[:int(.12*SR)]*np.exp(-np.arange(int(.12*SR))/(.03*SR)) if len(ir)>int(.12*SR) else ir;ir/=np.abs(ir).sum()**.5
rg=np.random.default_rng(4)
def satu(r,l,sk,sec=1.6):
    cy=120/r;n=round(sec/cy);N=round(n*cy*SR);x=np.zeros(N*2);t=np.arange(int(.05*SR))/SR
    for i in range(2*n):
        j=i%n;a=1+.12*np.sin(j*2.1)+.08*np.sin(j*5.3);f=150+sk*50;p=a*(np.exp(-t/.0045)*np.sin(2*np.pi*f*t)+.55*np.exp(-t/.011)*np.sin(2*np.pi*(f*.47)*t));rr=np.random.default_rng(100+j);z=rr.normal(size=len(t))*np.exp(-t/(.004 if l==0 else .0025))*(.32 if l==0 else .14);p=p+z
        for q,w in((.0,1),(.5*cy,.13)):   # injap/rantai pada pusingan kosong
            k=int(round((i*cy+q)*SR));m=min(len(t),len(x)-k)
            if m>0:x[k:k+m]+=p[:m]*w
    m=np.sin(2*np.pi*r/60*np.arange(len(x))/SR)*.05+np.sin(2*np.pi*r/60*(11+sk*3)*np.arange(len(x))/SR)*.018;x+=m*(r/9000);y=np.convolve(x,ir)[:len(x)];y=y/rms(y)+.5*x/rms(x);return y[N:2*N]
for nm,sk,idle,red in(('kapcai',0,1450,9200),('skuter',1,1700,8600)):
    L=[(idle,0,satu(idle,0,sk,2.4),.085),(idle,1,satu(idle,1,sk,2.4),.07)]
    for r in(2200,3000,4000,5200,6600,8200):L.append((r,0,satu(r,0,sk),G(r,idle,red,0)))
    for r in(2600,4600,7600):L.append((r,1,satu(r,1,sk),G(r,idle,red,1)))
    bank(nm,L,dict(idle=idle,red=red))
