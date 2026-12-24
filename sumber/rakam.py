# Cipta lagu radio: python3 rakam.py BAHAGIAN JUMLAH
import sys,base64,numpy as np,wave,subprocess,json
from playwright.sync_api import sync_playwright
pt,n=int(sys.argv[1]),int(sys.argv[2]);J=[(int(a[0]),int(a[1])) for a in sys.argv[3:]] or [(s,k) for k in range(4) for s in range(1,6)][pt::n]
T={1:(34,34,22,7.5,2.5),2:(28,30,28,11,3),3:(34,31,25,8,2),4:(40,28,20,8.5,3.5),5:(32,33,24,8,3)}
E=[20,120,500,2000,6000,16000]
def adun(x,s):
    N=len(x);F=np.fft.rfft(x,axis=0);fq=np.fft.rfftfreq(N,1/44100);P=(np.abs(F)**2).sum(1);b=np.array([P[(fq>=E[i])&(fq<E[i+1])].sum() for i in range(5)]);b/=b.sum();t=np.array(T[s])/sum(T[s]);g=np.clip(8.5*np.log10(t/b),-7,12)
    c=[np.sqrt(E[i]*E[i+1]) for i in range(5)];H=10**(np.interp(np.log(np.maximum(fq,1)),np.log(c),g)/20)*np.clip(fq/32,0,1)**2
    y=np.fft.irfft(F*H[:,None],N,axis=0);y*=.17/np.sqrt((y**2).mean());y=np.tanh(y*1.15)/1.05;return y,np.round(b*100,1),np.round(g,1)
with sync_playwright() as p:
    b=p.chromium.launch();pg=b.new_page();pg.on('pageerror',lambda e:print('ERR',e));pg.goto('about:blank');pg.add_script_tag(content='(()=>{'+open('MUZIK.js').read()+'})()')
    for s,k in J:
        r=pg.evaluate("""async([s,sd])=>{const q=await rdCipta(s,sd);const n=Math.floor(q.l*44100);const f=c=>{const u=new Uint8Array(q.b.getChannelData(c).slice(0,n).buffer);let b='';for(let i=0;i<u.length;i+=32768)b+=String.fromCharCode.apply(null,u.subarray(i,i+32768));return btoa(b)};return [q.nm,q.bp,q.l,f(0),f(1)]}""",[s,1000*s+k*7919+13])
        x=np.stack([np.frombuffer(base64.b64decode(r[i]),np.float32) for i in(3,4)],1).astype(float);y,bd,g=adun(x,s);f=f'lagu/w/{s}{k}.wav';w=wave.open(f,'wb');w.setnchannels(2);w.setsampwidth(2);w.setframerate(44100);w.writeframes((np.clip(y,-.99,.99)*32767).astype(np.int16).tobytes());w.close()
        subprocess.run(['ffmpeg','-y','-loglevel','error','-i',f,'-af',f'afade=t=out:st={r[2]-1.6:.2f}:d=1.5,loudnorm=I=-15:TP=-1.2:LRA=11','-ar','44100','-b:a','112k',f'lagu/m/r{s}{k}.mp3'],check=True)
        print(json.dumps([s,k,r[0],round(r[1]),round(r[2],1)],ensure_ascii=False),bd,g,flush=True)
    b.close()
