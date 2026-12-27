"""Whisper check of the episode lines"""
import wave,difflib,os,sys,numpy as np; from script import L; from faster_whisper import WhisperModel
H=os.path.dirname(os.path.abspath(__file__))+'/voices/ep/'; m=WhisperModel('small',compute_type='int8',cpu_threads=4)
cl=lambda s:''.join(c for c in s if c.isalpha())
for k,sp,t,r,_ in L:
    if len(sys.argv)>1 and k not in sys.argv[1:]: continue
    with wave.open(H+k+'.wav') as w: a=np.frombuffer(w.readframes(w.getnframes()),'<i2')/32768
    a=np.convolve(a,np.ones(3)/3,'same')[::3].astype('float32'); h=''.join(s.text for s in m.transcribe(a,language='ur',beam_size=2)[0]); print(k,round(difflib.SequenceMatcher(None,cl(t),cl(h)).ratio(),2),r,'=>',h,flush=True)
