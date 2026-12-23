import re,shutil,os,subprocess
# Jalankan dalam folder sumber: python3 build.py (menulis ../index.html)
O='lama/';L=open(O+'versi13.txt').read().split('\n');g=lambda a,b:'\n'.join(L[a-1:b])
def r(s,a,b,n=1):
    assert s.count(a)==n,(a[:70],s.count(a));return s.replace(a,b)
hp=g(115,229);assert hp.startswith('const $=')
KN='kompak coupe hatch mpv pikap sedan suv wagon ambulans bas bomba sampah polis servis sekolah teksi lori van'.split()
hp=re.sub(r"( v_[a-z]+\.jpg)+'"," "+' '.join(f'v_{k}.webp v_{k}p.webp' for k in KN)+" v_motor.jpg v_motorp.jpg v_motorn.jpg'",hp,1);hp=r(hp,'const present=()=>','let present=()=>');hp=r(hp,"const S=new T.Scene();","T.ShaderChunk.fog_fragment=T.ShaderChunk.fog_fragment.replace('float fogFactor = smoothstep( fogNear, fogFar, fogDepth );','float fg_=max(fogDepth-fogNear,0.)/fogFar;float fogFactor=1.-exp(-fg_*fg_*1.9-fg_*.75);');const S=new T.Scene();");hp=r(hp,"im.length+3","im.length+6");hp=r(hp,"...['people','cars','bikes'].map(k","...['people','bikes','kl','parkir2','kend2','kend3'].map(k");hp=r(hp,"fetch(`assets/${k}.json`)","fetch(`assets/${k=='kl'?'kl4':k}.json`)");hp=r(hp,"52,1,.15,1400","52,1,.3,3400")
hp=r(hp,'format:T.RGBAFormat,type:HF};','format:T.RGBAFormat,type:HF,stencilBuffer:true};')
bl=g(230,249);i=bl.index('const PAS=');bl=bl[i:] if i>=0 else bl
bl="const C=56,N=6,sign_L=v=>v<0?-1:1,BND=[],NEO=[];\n"+bl
lamp=next(l for l in L if l.startswith('const lamp='))
lm0=open(O+'LM0.js').read();lm=open(O+'LM.js').read()
for t in 'CN':lm=re.sub(r"\n if\(t=='%s'\)[^\n]*"%t,'',lm)
lm=re.sub(r"\n  sol\.geo\(cyl\(\.1,\.26,46,14\)[^\n]*",'}',lm);assert "gra.flat(x,.18,z+4.5" in lm
lm=r(lm,"gra.flat(x,.18,z+4.5,38,25,'#fff',5);for(const e of[-8.2,17])sol.box(x,.15,z+e,38.6,.16,.4,'#d8d2c4');",'')
lm=lm[:lm.index(' // pokok hujan')]
mk="const markah=(t,x,z)=>{const wall=()=>{};\n"+lm+"};\n"
sky=[l for l in L if l.startswith('const SKY=')][0]+'\n'+[l for l in L if l.startswith('{const pm=new T.PMREMGenerator')][0]
a=next(i for i,l in enumerate(L) if l.startswith('/* ---------- Model bergerak'));b=next(i for i,l in enumerate(L) if l.startswith('const shadow='))
m2='\n'.join(L[a:b])
au=next(i for i,l in enumerate(L) if l.startswith('let AC,eng'));aud='\n'.join(L[au:au+4])
hi=next(i for i,l in enumerate(L) if l.startswith('const hold='));ctl='\n'.join(L[hi:hi+8])
ctl=r(ctl,"hold('e',use)","hold('e',masuk)");assert 'contextmenu' in ctl
ctl="""addEventListener('keydown',e=>{if(!playing)return;const k=e.key.toLowerCase();if(k=='m')$('pt').hidden?ptOpen():ptClose();if(k=='p')$('hp').hidden?hpOpen():hpClose();if(k=='escape'){hpClose();ptClose()}if(paused)return;if(/^arrow| /.test(k))e.preventDefault();if(e.repeat)return;K[k]=1;if(k=='e')masuk();if(k=='h')horn()});addEventListener('keyup',e=>K[e.key.toLowerCase()]=0);addEventListener('blur',()=>{for(const k in K)K[k]=0;B.a=B.b=0});\n"""+ctl
d=open(O+'D.js').read()
d=r(d,"const n=round(v.h/(PI/2))*(PI/2),e=n-v.h;","const e=P.jh===undefined?9:wrap(P.jh+(abs(wrap(P.jh-v.h))>PI/2?PI:0)-v.h);")
d=r(d,"v.x+c*r-e*s,.035,","v.x+c*r-e*s,P.y+.05,")
k3=open('K3.js').read();k4=open('K4.js').read()
aud=r(aud,"hit:()=>beep(150,.22,'sawtooth',.14,0,40)",'hit:()=>hentam()');aud=r(aud,"door:()=>beep(210,.09,'square',.08)",'door:()=>pintuB()');aud=re.sub(r"horn:\(\)=>\{.*?\},door",'horn:()=>honBetul(),door',aud);k4=r(k4,'//@BUNYI',aud);k4=r(k4,'//@KAWAL','');k4=r(k4,'/* ---------- Langkah ---------- */\nconst masuk=','const masuk=');k4=r(k4,'const step=dt=>',ctl+'\nconst step=dt=>')
i=k4.index('let tod=0,envT=-1;');k4=k4[:i]+"""let tod=0,skT_=0;const skyU=SKY.material.uniforms,EMM=[shopFM,flatFM,...towM,kembM,pncM].map(m=>[m,m.emissiveIntensity]),ENV=new Map,skyStep=dt=>{tod=save.sky=='auto'?todOf(save.h):+save.sky;const i=floor(tod)%4,f=tod-floor(tod),a=KY[i],b=KY[(i+1)%4],m=(p,q)=>p.map((v,k)=>lerp(v,q[k],f)),s=m(a.s,b.s),u=m(a.u,b.u),g=m(a.f,b.f);skyU.k.value.set(...s);sun.color.setRGB(...u);sun.intensity=1;S.fog.color.setRGB(...g);S.fog.near=130;S.fog.far=2500;mF.uniforms.ex.value=lerp(a.x,b.x,f);const L=lerp(a.l,b.l,f);poolM.opacity=.13*L*L*.55+.03;beamM.opacity=min(.75,.06+.2*(L-1)*1.1);flaM.opacity=min(1,.35+L*.2);
 if((skT_-=dt)<0){skT_=.3;const e=lerp(a.e,b.e,f);S.traverse(o=>{const m=o.material;if(m&&m.isMeshStandardMaterial&&!ENV.has(m))ENV.set(m,m.envMapIntensity)});for(const[m,v]of ENV)m.envMapIntensity=v*e;for(const[m,v]of EMM)m.emissiveIntensity=v*L*(L>2?1.25:1);const q=.75+.22*L;signM.color.setScalar(min(1.6,q));shopM.color.setScalar(min(1.7,.85+.3*L));gloM.color.setScalar(1.2+.5*L)}};
"""
for n,e in zip(['l:1,f','l:1.9,f','l:3.2,f','l:1.6,f'],[1,.5,.13,.42]):k4=r(k4,n,f'e:{e},'+n)
m2=r(m2,"(o,k,q)=>{const id=o+k+q;if(vG[id])return vG[id];const d=AST[o][k][q],","(o,k,q,lv=0)=>{const id=o+k+q+lv;if(vG[id])return vG[id];let d=(k=='kupe'?AST.kend2.kupe:o=='bikes'&&k=='sport'?AST.kend2.motor:o=='cars'?AST.kend3[k]:AST[o][k])[q];if(Array.isArray(d))d=d[min(lv,d.length-1)];const ")
m2=r(m2,"dec(d.p,Int16Array),1/7000","dec(d.p,Int16Array),1/(d.s||7000)")
i=m2.index('const carT={}');j=m2.index('let mN=0;');m2=m2[:i]+'const carM=(col,cop,kind)=>{}\n'+m2[j:]
m2=r(m2,'const carM=(col,cop,kind)=>{}',open('KEND.js').read())
m2=r(m2,"const bikeM=(col,box,kind)=>{const k=kind||(box?'kapcai':['kapcai','skuter','kapcai'][mN++%3]),","const bikeM=(col,box,kind)=>{const k=kind||(box?'kapcai':['kapcai','skuter','kapcai'][mN++%3]);if(k=='sport')return motorM(col);const ")
k4=r(k4,"const mkV=(k,c)=>{","const mkV=(k,c)=>{if(k[0]=='_')return modM(k);")
k4=r(k4,"const store=()=>{try{","const store=()=>{try{localStorage.klMod=V.mk[0]=='_'?V.mk:'';")
k4=r(k4,"const sp_=V.mk=='sport'","const sp_=V.mk=='sport'||V.mk[0]=='_'")
i=k4.index("if(AC){const t=AC.currentTime,ge=v?gearOf(V)");j=k4.index('present()',i);k4=k4[:i]+'bunyiStep();'+k4[j:]
k5=open('K5.js').read()
k5=r(k5,"hpPage('Kenderaan',`","hpPage('Kenderaan',row('mod+','Tambah kereta sendiri','Pilih fail .glb. Disimpan dalam telefon ni sahaja')+(V.mk[0]=='_'?row('modu','Ubah '+VS[V.mk][0].replace(/</g,''),'Pusing, saiz, padam'):'')+`")
k5=r(k5,"k=>{if(k[0]=='c'&&+k[1]>=0","k=>{if(k=='mod+')return hpModIn();if(k=='modu')return hpMod(V.mk);if(k[0]=='c'&&+k[1]>=0")
k5=r(k5,"await say_('Hampir siap…')","await say_('Hampir siap…');await modMula()")
k5=r(k5,"window.kl={","window.kl={get AC(){return AC},get bMas(){return bMas},get bRpm(){return bRpm},bunyiStep,honBetul,modTambah,MODS,modPadam,")
k5=r(k5,"hpPage('Kenderaan',","hpPage('Kenderaan',row('enj','Bunyi enjin: '+ENJ[enjOf(V.mk)],'Sentuh untuk tukar bunyi '+VS[V.mk][0].replace(/</g,''))+")
k5=r(k5,"if(k[0]=='c'&&+k[1]>=0","if(k=='enj')return hpEnj();if(k[0]=='c'&&+k[1]>=0")
js='\n'.join([hp,bl,lamp,lm0,mk,sky,m2,d,k3,open('L6.js').read(),k4,open('K6.js').read(),open('V7.js').read(),open('MOD.js').read(),open('BUNYI.js').read(),k5])
open('../index.html','w').write(open('head.html').read()+js+'\n})();\n</script></body></html>\n')
open('/tmp/a.js','w').write('(async()=>{'+js+'})')
print(subprocess.run(['node','--check','/tmp/a.js'],capture_output=True,text=True).stderr[:900]);print(len(js))
