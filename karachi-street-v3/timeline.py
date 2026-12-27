import json,os
FPS=30; D=json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'voices','durations.json'))); AT={}; CUT={}
def say(k,t): AT[k]=t; return t+D[k]
CUT['A1']=0; e=say('b1',.30); OFF1=e+.12
CUT['A2']=OFF1-.02; CUT['A3']=OFF1+1.75; e=say('c1',CUT['A3']+.35)
CUT['A4']=e+.45; e=say('b2',CUT['A4']+.25)
CUT['A5']=e+.35; ARR=CUT['A5']+1.45; e=say('s1',ARR+.2)
CUT['A6']=e+.12; e=say('b3',CUT['A6']+.18); TAKE=e-.35
CUT['A7']=e+.3; e=say('s2',CUT['A7']+.65)
CUT['A8']=e+.10; e=say('b4',CUT['A8']+.35)
CUT['A9']=e+.35; e=say('s3',CUT['A9']+1.25)
RING=e+.25; CUT['A10']=RING; CUT['A11']=RING+1.35; e=say('s4',CUT['A11']+.35); e=say('s5',e+.65); CUT['A12']=AT['s5']+D['s5']*.62
CUT['A13']=e+.55; PICK=CUT['A13']+.35; e=say('a1',PICK+.35); e=say('s6',e+.30)
CUT['A14']=e+.85; e=say('s7',CUT['A14']+.25); GIVE=AT['s7']+D['s7']*.55
ON=e+.75; CUT['A15']=ON-.02; OFF2=ON+2.35; CUT['A17']=OFF2+1.15; e=say('s8',CUT['A17']+.75)
CUT['A18']=e+.22; e=say('b5',CUT['A18']+.55)
CUT['A19']=e+.45; e=say('b6',CUT['A19']+1.0); DUR=round(e+.30,3); N=int(DUR*FPS)
def shot(t): return [k for k,v in CUT.items() if v<=t+1e-6][-1]
if __name__=='__main__': print({k:round(v,2) for k,v in CUT.items()}); print({k:round(v,2) for k,v in AT.items()}); print('DUR',DUR,'frames',N)
