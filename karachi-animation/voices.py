"""Make the emotional Urdu dub with edge-tts (free online voices). Usage: python voices.py
Every line is built from phrases that each have their own speed, pitch and feeling, plus breaths, gasps and sobs."""
import asyncio,os,ssl,json,subprocess,wave,tempfile
import numpy as np, edge_tts
from edge_tts import communicate as c
HERE=os.path.dirname(os.path.abspath(__file__)); V=os.path.join(HERE,'voices'); SR=24000; TMP=tempfile.mkdtemp(); rng=np.random.default_rng(5)
if os.environ.get('SSL_CERT_FILE'): c._SSL_CTX=ssl.create_default_context(cafile=os.environ['SSL_CERT_FILE'])
A,B='ur-PK-AsadNeural','ur-IN-SalmanNeural'
CRY='vibrato=f=6.5:d=0.32,tremolo=f=5.5:d=0.35'; SOFT='vibrato=f=5:d=0.14,lowpass=f=5200'; SHOUT='acompressor=threshold=0.08:ratio=6:makeup=3,treble=g=5:f=2600,volume=1.5,asoftclip=type=tanh'
WARM='bass=g=3:f=180'
# phrase = (text, rate, pitch, effect, loudness); number = pause; 'gasp' 'sniff' 'sob' 'sigh' = breath sounds
L={
'h1':(A,[('ہاں امی!',12,34,'',1),.12,('میں بالکل ٹھیک ہوں۔',4,16,WARM,.9),.15,('کراچی میں سب سیٹ ہے!',10,36,'',1.05)]),
'h2':(A,['gasp',('ابے یار!',-8,62,SHOUT,1.25),.1,('ابھی تو آئی تھی!',6,38,SHOUT,1.1),'sigh']),
'u1':(A,[('ہا ہا!',0,-18,WARM,.8),.1,('بیٹا...',-28,-34,WARM,.9),.12,('یہ کراچی ہے!',-16,-26,WARM,1.05)]),
't1':(B,[('اوئے!',0,8,SHOUT,1.25),.06,('فون نکال!',16,-6,SHOUT,1.2),.05,('جلدی!',26,26,SHOUT,1.3)]),
'h3':(A,['sniff',('اُس میں...',-30,-8,CRY,.75),'sob',('امی کی',-26,6,CRY,.85),.1,('تصویریں تھیں۔',-34,18,CRY,.9),'sob','sniff']),
't2':(B,[('بھائی!',4,34,SHOUT,1.2),.1,('صرف دو پرسنٹ بیٹری؟',12,50,SHOUT,1.15),.18,('چارجر بھی دو!',8,20,SHOUT,1.2)]),
'h4':(A,[('لائٹ ہی',2,56,SHOUT,1.2),.04,('نہیں ہے، بھائی!',-6,40,SHOUT,1.2)]),
't3':(B,[('یار...',-32,-14,SOFT,.8),'sigh',('امی کا فون',-20,-4,SOFT,.85),.08,('آ رہا ہے۔',-26,-14,SOFT,.8)]),
't4':(B,['sniff',('میری امی بھی...',-28,-6,CRY,.8),'sob',('روز ایسے ہی',-24,8,CRY,.9),.12,('کال کرتی تھیں۔',-34,20,CRY,.9),'sob','sniff']),
't5':(B,['sniff',('یہ لو بھائی۔',-22,-10,SOFT,.9),.2,('امی سے بات کرو۔',-24,2,CRY,.9)]),
'h5':(A,['sniff',('شکریہ... بھائی۔',-26,12,CRY,.95)]),
't6':(B,['gasp',('میری بائیک',10,62,SHOUT,1.25),.05,('کہاں گئی؟!',-12,85,SHOUT,1.3)]),
'h6':(A,[('ہا ہا!',4,20,'',.9),.08,('یہ کراچی ہے،',-6,22,WARM,1.05),.08,('بھائی!',-22,34,'',1.1)])}
def tt(d): return np.arange(int(d*SR))/SR
def band(d,lo,hi):
    n=int(d*SR); X=np.fft.rfft(rng.standard_normal(n)); f=np.fft.rfftfreq(n,1/SR); X*=np.exp(-((f-(lo+hi)/2)/((hi-lo)/2))**2); x=np.fft.irfft(X,n); return x/np.abs(x).max()
def breath(kind,f0):
    if kind=='gasp': d=.3;t=tt(d); return band(d,700,3000)*np.sin(np.pi*(t/d)**.6)**2*.16
    if kind=='sigh': d=.42;t=tt(d); return band(d,350,1700)*np.sin(np.pi*(t/d)**.5)**2*.09
    if kind=='sniff':
        out=[]
        for g in(.8,1): d=.13;t=tt(d); out+=[band(d,1500,4800)*np.sin(np.pi*t/d)**1.5*.13*g,np.zeros(int(.06*SR))]
        return np.concatenate(out)
    out=[]   # sob: short voiced, breathy hiccups
    for g in(1,.75):
        d=.13;t=tt(d); f=f0*(1.5-.5*t/d); p=2*np.pi*np.cumsum(f)/SR; e=np.sin(np.pi*(t/d)**.7)**2
        out+=[(sum(np.sin(k*p)*np.exp(-((k*f0-620)/420)**2) for k in range(1,14))*.05+band(d,500,2200)*.05)*e*g,np.zeros(int(.07*SR))]
    return np.concatenate(out)
async def tts():
    for k,(v,ph) in L.items():
        for i,s in enumerate(ph):
            if isinstance(s,tuple): await edge_tts.Communicate(s[0],v,rate=f'{s[1]:+d}%',pitch=f'{s[2]:+d}Hz',proxy=os.environ.get('HTTPS_PROXY')).save(f'{TMP}/{k}_{i}.mp3')
asyncio.run(tts()); dur={}
TRIM='silenceremove=start_periods=1:start_threshold=-42dB,areverse,silenceremove=start_periods=1:start_threshold=-42dB,areverse'
for k,(v,ph) in L.items():
    out=[]
    for i,s in enumerate(ph):
        if isinstance(s,float): out.append(np.zeros(int(s*SR)))
        elif isinstance(s,str): out+=[breath(s,150 if v==A else 120),np.zeros(int(.05*SR))]
        else:
            r=subprocess.run(['ffmpeg','-loglevel','error','-i',f'{TMP}/{k}_{i}.mp3','-af',','.join(x for x in(TRIM,s[3]) if x),'-ac','1','-ar',str(SR),'-f','s16le','-'],check=True,capture_output=True)
            x=np.frombuffer(r.stdout,'<i2')/32768; x=x/np.sqrt((x[np.abs(x)>.02]**2).mean())*.14*s[4]; n=min(120,len(x)//4); x[:n]*=np.linspace(0,1,n); x[-n:]*=np.linspace(1,0,n); out.append(x)
    x=np.concatenate(out); x=np.tanh(x*1.1)/1.1; dur[k]=round(len(x)/SR,3)
    with wave.open(f'{V}/{k}.wav','wb') as w: w.setnchannels(1);w.setsampwidth(2);w.setframerate(SR);w.writeframes((x*32767).astype('<i2').tobytes())
    e=np.array([np.sqrt((x[i:i+800]**2).mean()) for i in range(0,len(x),800)]); e=np.clip(e/np.percentile(e,93),0,1); open(f'{V}/{k}.env','w').write(' '.join(f'{q:.2f}' for q in e))
json.dump(dur,open(f'{V}/durations.json','w'),indent=1); print(dur)
