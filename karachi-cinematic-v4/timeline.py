"""Cut list built from the real voice lengths. CUT: (time, shot). AT: line starts. Events are module names."""
import json,os; H=os.path.dirname(os.path.abspath(__file__)); FPS=30; D=json.load(open(H+'/voices/ep/durations.json')); AT={}; CUTS=[]; t=0.
def cut(n,hold=0):
    global t; CUTS.append((round(t,3),n)); t+=hold
def say(k,gap=.25):
    global t; t+=gap; AT[k]=round(t,3); t+=D[k]
def wait(d): 
    global t; t+=d
cut('W0',1.0); say('b1',0); CUTS.append((round(AT['b1']+.75,3),'Bm')); wait(.3)
cut('Cc'); say('c1',.35); wait(.2); cut('Bs'); say('b2',.15); wait(.15); cut('Cc2'); say('c2',.5); wait(.55)
cut('BD',1.15); OFF1=t-.30; wait(.75); cut('WD',1.25); cut('Cc3'); say('c3',.35); wait(.3); cut('Bc'); say('b3',.2); wait(.15)
cut('WA'); BIKE=t; ARR=t+1.45; t=ARR; say('s1',.3); wait(.15)
cut('Bc2'); say('b4',.2); wait(.1); cut('Sm'); say('a1',.2); wait(.35); cut('Bc3'); say('b5',.15); HANG=t+.12; wait(.35)
cut('TK'); TAKE=t+.55; wait(1.15); cut('Sl',.65); cut('PH',1.15); cut('Ss'); say('s2',.2); wait(.85); say('s3',0); wait(.2)
cut('Bd'); say('b6',.3); wait(.2); cut('Sq'); say('s4',.1); wait(.05); cut('Be'); say('b7',.25); wait(.1); cut('Sr'); say('s5',.2); wait(.1); cut('Bf'); say('b8',.55); wait(.75)
cut('T3'); say('s6',.9); wait(.5); cut('Cd'); say('c4',.25); wait(.3); cut('St'); say('s7',.2); wait(.2); cut('M3'); CUP=t+.15; say('c5',.7); wait(.75)
cut('P2'); RING=t; wait(1.45); cut('Su'); PICK=t+.45; say('a2',.85); wait(.1); say('s8',.45); wait(.1); cut('Bg'); say('a3',.05); CUTS.append((round(AT['a3']+1.35,3),'Sv')); say('s9',.35); wait(.6)
say('s10',.3); wait(.35); cut('Ce',1.25); cut('GV'); say('s11',.35); GIVE=AT['s11']+D['s11']*.42; wait(.35)
cut('W3'); STEAL=t; say('c6',.35); say('s12',.25); wait(.55); cut('Cx'); say('c7',.35); wait(.7)
cut('W4'); TURN=t+.15; say('s13',.85); wait(.2); cut('Bh'); say('b9',.4); wait(.55)
cut('Cl'); ON=t+.35; say('c8',.95); OFF2=t+.65; wait(.65); say('c9',.65); wait(.6)
cut('Sn'); say('s14',.4); wait(.2); cut('Cw'); say('c10',.25); CUTS.append((round(AT['c10']+D['c10']*.60,3),'KH')); wait(1.0)
DUR=round(t,3); N=int(DUR*FPS); CUTS.sort(); CUT={n:x for x,n in CUTS}
def shot(x): return [n for c,n in CUTS if c<=x+1e-6][-1]
def end(n): return min([c for c,_ in CUTS if c>CUT[n]]+[DUR])
if __name__=='__main__': print('DUR',DUR,'frames',N,'shots',len(CUTS)); print({n:c for c,n in CUTS})
