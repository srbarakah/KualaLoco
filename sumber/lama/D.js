/* ================= PEMANDUAN ================= */
// [jarak roda, sudut stereng maks, laju stereng, inersia badan, cengkaman, brek, bilangan gear]
const DV={bike:[1.28,.6,4.2,6,14,17,4],skuter:[1.22,.62,4.6,6.5,13,15,1],sport:[1.36,.52,4,5.5,17,20,6],car:[2.6,.6,3.6,5,13,19,5],hatch:[2.4,.62,3.9,5.4,13,18,4],sedan:[2.7,.58,3.6,5,14,20,5],suv:[2.75,.56,3.1,4.2,11.5,18,5],pikap:[3.1,.56,2.9,3.9,10.5,17,5],mpv:[2.8,.57,3.1,4.2,11.5,18,5],van:[2.8,.57,2.8,3.7,10,16,5],sekolah:[2.8,.57,2.8,3.7,10,16,5],lori:[3.4,.6,2.3,2.9,8.5,13,5],bas:[5,.72,1.9,2.4,7.5,12,5],polis:[2.7,.6,4,5.6,16,22,5],bomba:[3.4,.6,2.7,3.3,10,15,5],ambulans:[2.8,.57,3.1,4,12,18,5]};
const DM=[['Ringan',1.35,1.5],['Realistik',1,1],['Berat',.85,.72]],dvOf=v=>DV[v.mk]||DV[VS[v.mk]?VS[v.mk][1]:v.kind];
let slip=0,sqG=null,skT=0;
const drive=(v,f,l,jx,g,br,top,dt)=>{const q=dvOf(v),bk=v.kind=='bike',md=DM[save.ster===undefined?1:save.ster],wet=1-rain*.3,af=abs(f);
 // sterengan: sentuhan kecil beri belokan kecil, roda ambil masa untuk pusing dan makin berat bila laju
 const inp=Math.sign(jx)*Math.pow(abs(jx),1.55),lim=q[1]*(1-.62*clamp(af/26,0,1)),tgt=inp*lim;v.s=v.s||0;const rate=q[2]*md[2]*(abs(tgt)<abs(v.s)||tgt*v.s<0?1.5:1)*(1-.35*clamp(af/26,0,1));v.s+=clamp(tgt-v.s,-rate*lim*dt,rate*lim*dt);
 // model basikal: pusingan ikut jarak roda, dihadkan oleh cengkaman tayar
 let w=f/q[0]*Math.tan(v.s)*md[1];const mo=mdOf(v),grip=q[4]*(1+(mo.tyr||0)*.09+(mo.spo||0)*.03)*wet*(br?.8:1)*md[1],mx=grip/max(af,2.2),ask=abs(w);w=clamp(w,-mx,mx);const over=clamp((ask-mx)/max(mx,.01),0,1.5)*(af>7?1:0);v.w=lerp(v.w||0,w,min(1,dt*q[3]*md[2]));if(af<.15)v.w=0;v.h-=v.w*dt;
 // tayar tergelincir bila masuk selekoh terlalu laju, atau brek sambil belok
 const hb=br&&abs(jx)>.35&&af>8;l*=Math.exp(-dt*(hb?(bk?4:2.1):bk?9:7)*wet);f-=Math.sign(f)*min(af,(over*3.6+abs(v.w)*af*.05)*dt);if(hb)v.h-=v.w*dt*(bk?.12:.35);
 slip=lerp(slip,clamp(over*.75+(abs(l)>1.6?(abs(l)-1.6)*.3:0)+(br&&af>9?.55:0),0,1),min(1,dt*9));
 const lat=v.w*f;v.lean=lerp(v.lean,bk?clamp(-atan2(lat,10.5),-.68,.68):clamp(-lat*.045,-.5,.5),min(1,dt*(bk?5.5:4)));
 const acc=(f-(v.f0===undefined?f:v.f0))/max(dt,.001);v.f0=f;v.pt=lerp(v.pt||0,clamp(-acc*(bk?.0022:.0026),-.035,.05),min(1,dt*5));
 // bantuan lembut: luruskan ikut jalan bila stereng dilepaskan
 if(abs(jx)<.06&&af>5){const n=round(v.h/(PI/2))*(PI/2),e=n-v.h;if(abs(e)<.16)v.h+=e*min(1,dt*1.1)}
 v.m.stF=-v.s*.9;return[f,l]};
const gearOf=v=>{const q=dvOf(v),n=q[6],r=clamp(spd()/(VS[v.mk][2]+1),0,1.25);if(n==1)return[0,.35+r*.6];const b=[];for(let i=1;i<=n;i++)b.push(Math.pow(i/n,1.25));let i=0;while(i<n-1&&r>b[i])i++;v.gr=i;const lo=i?b[i-1]*.62:0;return[i,clamp(.22+.78*(r-lo)/(b[i]-lo),.2,1.15)]};
const SKN=220,skM=new T.InstancedMesh(new T.PlaneGeometry(1,1).applyMatrix4(new T.Matrix4().makeRotationX(-PI/2)),new T.MeshBasicMaterial({color:0x0c0c0e,transparent:true,opacity:.42,depthWrite:false,polygonOffset:true,polygonOffsetFactor:-3}),SKN);skM.frustumCulled=false;skM.layers.set(1);{const z=new T.Matrix4().makeScale(0,0,0);for(let i=0;i<SKN;i++)skM.setMatrixAt(i,z)}S.add(skM);
let skI=0;const skO=new T.Object3D,skid=()=>{const v=P.v;if(v&&slip>.34&&spd()>5){const d=hypot(v.x-(v.kx||0),v.z-(v.kz||0));if(d>.55){const a=atan2(v.x-(v.kx||v.x),v.z-(v.kz||v.z)),[c,e]=fwd(v.h);if(d<4)for(const s of v.kind=='bike'?[0]:[-.72,.72]){const r=-dvOf(v)[0]/2;skO.position.set(v.x+c*r-e*s,.035,v.z+e*r+c*s);skO.rotation.y=a;skO.scale.set(v.kind=='bike'?.1:.19,1,d+.12);skO.updateMatrix();skM.setMatrixAt(skI=(skI+1)%SKN,skO.matrix)}skM.instanceMatrix.needsUpdate=true;v.kx=v.x;v.kz=v.z}}else if(v){v.kx=v.x;v.kz=v.z}};
const squeal=()=>{if(!AC||!nb)return;if(!sqG){const s=AC.createBufferSource(),f=AC.createBiquadFilter();s.buffer=nb;s.loop=true;f.type='bandpass';f.frequency.value=1150;f.Q.value=7;sqG=AC.createGain();sqG.gain.value=0;s.connect(f).connect(sqG).connect(AC.destination);s.start()}sqG.gain.setTargetAtTime(P.v&&!mute&&!paused&&slip>.3&&spd()>5?(slip-.25)*.32:0,AC.currentTime,.05)};
