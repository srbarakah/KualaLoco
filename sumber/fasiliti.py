# kemudahan sebenar daripada OSM -> assets/fasiliti.json : [jenis,x,z,nama]
import json,math,collections
D=json.load(open('data2/tempat.json'))['elements'];kl=json.load(open('kl.json'));bb=kl['bb'];print(bb)
KX=math.cos(math.radians(3.1475))*111320;O=[]
R={'muslim':'Masjid','hindu':'Kuil Hindu','buddhist':'Tokong','taoist':'Tokong','chinese_folk':'Tokong','christian':'Gereja','sikh':'Gurdwara'}
def P(e):
    c=e.get('center',e);return ((c['lon']-101.705)*KX,-(c['lat']-3.1475)*110574) if 'lon' in c else None
def J(t):
    a=t.get('amenity')
    if a=='fuel':return'minyak','Stesen minyak'
    if a=='hospital':return'hospital','Hospital'
    if a in('clinic','doctors'):return'klinik','Klinik'
    if a=='police':return'polis','Balai polis'
    if a=='car_wash':return'bengkel','Bengkel'
    if a in('bank','atm'):return'bank','Bank dan ATM'
    if a=='place_of_worship':
        n=R.get(t.get('religion'));
        if n:return'ibadat','Surau' if 'surau' in (t.get('name') or '').lower() else n
    if a in('restaurant','fast_food','cafe','food_court','marketplace','ice_cream'):return'makan',{'restaurant':'Kedai makan','fast_food':'Makanan segera','cafe':'Kopitiam','food_court':'Medan selera','marketplace':'Pasar','ice_cream':'Kedai cendol dan ais krim'}[a]
    if t.get('tourism') in('hotel','hostel','guest_house'):return'hotel','Hotel' if t['tourism']=='hotel' else 'Rumah tumpangan'
    if t.get('shop')=='mall':return'mall','Pusat beli-belah'
    if t.get('railway')=='station' or t.get('station') in('light_rail','monorail','subway'):return'stesen',t.get('name:ms') or t.get('name') or ''
MN=dict(minyak=60,hospital=120,klinik=300,polis=120,bengkel=50,bank=260,ibadat=130,makan=150,hotel=330,stesen=110,mall=170)
UT={'food_court':0,'marketplace':0,'restaurant':1,'fast_food':2,'cafe':3,'ice_cream':1}
L=[]
for e in D:
    t=e.get('tags') or {};j=J(t);p=P(e)
    if not j or not p or not j[1] or not(bb[0]+25<p[0]<bb[2]-25 and bb[1]+25<p[1]<bb[3]-25):continue
    L.append((UT.get(t.get('amenity'),0),j[0],round(p[0],1),round(p[1],1),j[1].split(';')[0].strip()))
L.sort(key=lambda a:(a[0],a[1],a[2]))
for _,k,x,z,n in L:
    if any(o[0]==k and (math.hypot(o[1]-x,o[2]-z)<MN[k] or (k=='stesen' and o[3]==n and math.hypot(o[1]-x,o[2]-z)<400)) for o in O):continue
    O.append([k,x,z,n])
print(collections.Counter(o[0] for o in O),len(O));print([o for o in O if o[0] in('stesen','hospital')]);print(collections.Counter(o[3] for o in O if o[0] in('makan','ibadat')))
json.dump(O,open('assets/fasiliti.json','w'),ensure_ascii=False,separators=(',',':'))
# buang bumbung stesen minyak lama supaya kanopi baru boleh diletak di tapak sebenar
kl=json.load(open('kl_asal9.json'));fu=[]
for e in D:
    if (e.get('tags') or {}).get('amenity')=='fuel' and P(e):fu.append(P(e))
def dl(p,x,z):
    r=False
    for i in range(len(p)):
        (a,b),(c,d)=p[i-1],p[i]
        if (b>z)!=(d>z) and x<(c-a)*(z-b)/(d-b)+a:r=not r
    return r
n=0
for c in kl['ck']:
    B=[]
    for b in c['b']:
        q=b[3:] if b[0]>9 else b[2:10];p=list(zip(q[::2],q[1::2]));A=abs(sum(p[i-1][0]*p[i][1]-p[i][0]*p[i-1][1] for i in range(len(p))))/2
        if A<900 and b[1]<9 and any(dl(p,x,z) or min(math.hypot(x-a,z-w) for a,w in p)<13 for x,z in fu):n+=1;continue
        B.append(b)
    c['b']=B
print('dibuang',n);json.dump(kl,open('kl.json','w'),separators=(',',':'))
