"""Single source of timing for scene.py (animation) and finish.py (sound, captions)."""
import json,os
HERE=os.path.dirname(os.path.abspath(__file__))
# key: (speaker, caption, estimated seconds used until voices/durations.json exists)
LINES={
'h1':('hero','Haan ammi! Main bilkul\ntheek hoon. Karachi mein\nsab set hai!',3.6),
'h2':('hero','Abey yaar! Abhi toh aayi thi!',2.0),
'u1':('uncle','Beta, yeh Karachi hai!',1.7),
't1':('thief','Oye! Phone nikaal! Jaldi!',1.5),
'h3':('hero','Us mein ammi ki\ntasveerein thin...',2.6),
't2':('thief','Bhai! Sirf 2% battery?!\nCharger bhi do!',3.2),
'h4':('hero','Light hi nahi hai, bhai!',1.8),
't3':('thief','Yaar... ammi ka phone\naa raha hai.',2.4),
't4':('thief','Meri ammi bhi roz aise hi\ncall karti thin...',3.0),
't5':('thief','Yeh lo bhai.\nAmmi se baat karo.',2.2),
'h5':('hero','Shukriya, bhai.',1.3),
't6':('thief','Meri bike kahan gayi?!',1.6),
'h6':('hero','Yeh Karachi hai, bhai!',1.8)}
D={k:v[2] for k,v in LINES.items()}
p=os.path.join(HERE,'voices','durations.json')
if os.path.exists(p): D.update(json.load(open(p)))
AT={}
def say(k,t): AT[k]=t; return t+D[k]
e=say('h1',.9); STOP=e+.2; B=STOP+.25; OFF1=B+.9; e=say('h2',OFF1+.7); e=say('u1',e+.25)
CC=e+.2; e=say('t1',CC+1.6); SN=e+.1; DD=SN+1.7; e=say('h3',DD+.7); RV=e+.35; EE=RV+1.6; e=say('t2',EE+.1)
FF=e+.1; e=say('h4',FF+.15); GG=e+.25; e=say('t3',GG+.9); e=say('t4',e+.45); HH=e+.35; e=say('t5',HH+.3); e=say('h5',e+.35)
HUG=e+.15; ON=HUG+1.5; OFF2=ON+2.6; e=say('t6',OFF2+1.5); e=say('h6',e+.3); DUR=round(e+1.3,2); FPS=15
if __name__=='__main__': print({k:round(v,1) for k,v in AT.items()},'DUR',DUR,'frames',int(DUR*FPS))
