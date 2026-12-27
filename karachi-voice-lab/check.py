"""QC: python check.py PART PARTS -> what Whisper hears vs the script, median pitch, speech rate. Needs faster-whisper."""
import sys,os,subprocess,difflib,json,numpy as np,library as B
from faster_whisper import WhisperModel
p,n=int(sys.argv[1]),int(sys.argv[2]); H=os.path.dirname(os.path.abspath(__file__))+'/samples/'
T={f'{k}-v{i+1}':C[2] for k,C in B.CAST.items() for i in range(3)}; T.update({f'{k}-emo-{e}':t for k,d in B.EMOTIONS.items() for e,(t,_) in d.items()})
cl=lambda s:''.join(ch for ch in s.replace('ي','ی').replace('ك','ک').replace('ۓ','ے') if ch.isalpha())
def pitch(a,sr=16000):
    r=[]
    for i in range(0,len(a)-800,400):
        x=a[i:i+800]
        if np.sqrt((x**2).mean())<.03: continue
        x=x-x.mean(); f=np.fft.rfft(x,2048); c=np.fft.irfft(abs(f)**2)[:400]; lo,hi=sr//400,sr//65; j=lo+int(np.argmax(c[lo:hi]))
        if c[j]>.45*c[0]: r.append(sr/j)
    return round(float(np.median(r))) if r else 0
m=WhisperModel('small',compute_type='int8',cpu_threads=4); Q=f'{H}/../qc{p}.json'; R=json.load(open(Q)) if os.path.exists(Q) else {}   # resumes
for k in sorted(T)[p::n]:
    if k in R: continue
    f=H+k+'.m4a'
    if not os.path.exists(f): R[k]=dict(missing=1); continue
    a=np.frombuffer(subprocess.run(['ffmpeg','-v','error','-i',f,'-ac','1','-ar','16000','-f','f32le','-'],capture_output=True).stdout,'<f4')
    h=''.join(s.text for s in m.transcribe(a,language='ur',beam_size=1)[0]); R[k]=dict(match=round(difflib.SequenceMatcher(None,cl(T[k]),cl(h)).ratio(),2),sec=round(len(a)/16000,1),hz=pitch(a),rate=round(len(cl(T[k]))/(len(a)/16000),1),heard=h.strip())
    json.dump(R,open(Q,'w'),ensure_ascii=False,indent=1)
