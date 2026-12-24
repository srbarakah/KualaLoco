import re,sys,wave,glob,subprocess,numpy as np
src=open('rakam.py').read();exec(src[src.index('T={'):src.index('with sync')])
for f in sorted(glob.glob('lagu/w/[1-5]?.wav')):
    s=int(f[-6]);w=wave.open(f);x=np.frombuffer(w.readframes(w.getnframes()),np.int16).reshape(-1,2)/32768
    y,bd,g=adun(x,s);y2,b2,_=adun(y,s);o='/tmp/m.wav';v=wave.open(o,'wb');v.setnchannels(2);v.setsampwidth(2);v.setframerate(44100);v.writeframes((np.clip(y2,-.99,.99)*32767).astype(np.int16).tobytes());v.close();L=len(y)/44100
    subprocess.run(['ffmpeg','-y','-loglevel','error','-i',o,'-af',f'afade=t=out:st={L-1.6:.2f}:d=1.5,loudnorm=I=-15:TP=-1.2:LRA=11','-ar','44100','-b:a','112k',f'lagu/m/r{f[-6:-4]}.mp3'],check=True);print(f,bd,b2,flush=True)
