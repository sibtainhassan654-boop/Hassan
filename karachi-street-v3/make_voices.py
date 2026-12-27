"""Full-sentence Urdu takes. No vibrato, no word splicing: only gentle EQ, compression and level."""
import asyncio,os,ssl,json,subprocess,wave,numpy as np,edge_tts
from edge_tts import communicate as c
import script as X
H=os.path.dirname(os.path.abspath(__file__)); V=H+'/voices'; SR=48000
if os.environ.get('SSL_CERT_FILE'): c._SSL_CTX=ssl.create_default_context(cafile=os.environ['SSL_CERT_FILE'])
PX=os.environ.get('HTTPS_PROXY'); EQ={'bilal':'highpass=f=85,equalizer=f=3200:t=q:w=1:g=2','shani':'highpass=f=70,equalizer=f=160:t=q:w=1:g=2.5,equalizer=f=2600:t=q:w=1:g=1.5','chacha':'highpass=f=80,equalizer=f=1200:t=q:w=1:g=1.5','ammi':'highpass=f=100','gul':'highpass=f=120'}
async def say(t,sp,r,p,f): await edge_tts.Communicate(t,X.VOICES[sp],rate=f'{r:+d}%',pitch=f'{p:+d}Hz',proxy=PX).save(f)
async def main():
    J=[say(t,sp,X.BASE[sp][0]+r,X.BASE[sp][1]+p,f'{V}/{k}.mp3') for k,(sp,t,r,p,_,_) in X.L.items()]
    for g,l in X.CROWD.items(): J+=[say(t,sp,8 if g=='on' else -5,X.BASE[sp][1]+(35 if g=='on' else 5),f'{V}/crowd_{g}{i}.mp3') for i,(sp,t) in enumerate(l)]
    for i in range(0,len(J),4): await asyncio.gather(*J[i:i+4])
asyncio.run(main()); dur={}
T='silenceremove=start_periods=1:start_threshold=-48dB:start_silence=0.02,areverse,silenceremove=start_periods=1:start_threshold=-48dB:start_silence=0.05,areverse'
def conv(k,sp,db):
    r=subprocess.run(['ffmpeg','-loglevel','error','-i',f'{V}/{k}.mp3','-af',f'{T},{EQ[sp]},acompressor=threshold=0.12:ratio=2.5:attack=8:release=120','-ac','1','-ar',str(SR),'-f','f32le','-'],check=True,capture_output=True); os.remove(f'{V}/{k}.mp3')
    x=np.frombuffer(r.stdout,'<f4').astype(float); x=x/np.sqrt((x[np.abs(x)>.02]**2).mean())*.12*10**(db/20); n=240; x[:n]*=np.linspace(0,1,n); x[-n*4:]*=np.linspace(1,0,n*4); x=np.tanh(x)
    # shorten dead air inside a line, keep a natural breath
    cap=int(.24*SR); h=480; q=[np.abs(x[i:i+h]).max()<.012 for i in range(0,len(x),h)]; keep=np.ones(len(x),bool); i=0
    while i<len(q):
        j=i
        while j<len(q) and q[j]: j+=1
        if (j-i)*h>cap: m=(i*h+j*h)//2; keep[i*h+cap//2:j*h-cap//2]=False
        i=max(j,i+1)
    x=x[keep]
    with wave.open(f'{V}/{k}.wav','wb') as w: w.setnchannels(1);w.setsampwidth(2);w.setframerate(SR);w.writeframes((x*32767).astype('<i2').tobytes())
    return len(x)/SR
for k,v in X.L.items(): dur[k]=round(conv(k,v[0],v[4]),3)
for g,l in X.CROWD.items():
    for i,(sp,_) in enumerate(l): conv(f'crowd_{g}{i}',sp,0)
json.dump(dur,open(V+'/durations.json','w'),indent=1); print(dur,round(sum(dur.values()),1))
