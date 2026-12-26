"""Synthesise sound, burn captions, encode. Usage: python finish.py FRAMES_DIR OUT.mp4"""
import sys,os,subprocess,wave,tempfile
import numpy as np
from PIL import Image,ImageDraw,ImageFont
FR,OUT=sys.argv[1:3]; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import timeline as Q
from timeline import FPS,DUR,AT,D,LINES
SR=44100; N=int(SR*DUR); rng=np.random.default_rng(3); T=np.arange(N)/SR
mix=np.zeros(N)
def add(t,x,g=1.):
    i=int(t*SR); x=x[:max(0,N-i)]; mix[i:i+len(x)]+=x*g
def tt(d): return np.arange(int(d*SR))/SR
def lp(x,k): return np.convolve(x,np.ones(k)/k,'same')
def env(t,a,b,f=.1): return np.clip((t-a)/f,0,1)*np.clip((b-t)/f,0,1)
# street bed and electric hum (hum exists only while there is power)
noise=rng.standard_normal(N); add(0,lp(noise,90)*(.75+.25*np.sin(T*.8)),.35)
on=env(T,-1,Q.OFF1,.03)+env(T,Q.ON,Q.OFF2,.03); add(0,(np.sin(2*np.pi*100*T)+.5*np.sin(2*np.pi*200*T))*on,.012)
# tabla-like groove + plucked melody, only while there is power
def dha(f=95): t=tt(.35); return np.sin(2*np.pi*(f*t+18*(1-np.exp(-t*30))/30*3))*np.exp(-t*11)
def na(): t=tt(.14); return (np.sin(2*np.pi*420*t)+.6*np.sin(2*np.pi*640*t))*np.exp(-t*38)
def pluck(f,d=.5): t=tt(d); return sum(np.sin(2*np.pi*f*k*t)*np.exp(-t*(5+3*k))/k for k in range(1,6))
sc=[293.7,311.1,370,392,440,466.2,523.3,587.3]
def groove(a,b,st,g):
    n=0;t=a;mel=[0,2,3,4,3,2,1,0,2,4,5,4,3,2,1,2]
    while t<b:
        k=n%8
        if k in(0,3,6): add(t,dha(95 if k!=3 else 120),.3*g)
        if k in(1,2,4,5,7): add(t,na(),.09*g)
        if k%2==0 or k==7: add(t,pluck(sc[mel[n%16]]),.085*g)
        t+=st;n+=1
groove(.3,Q.OFF1-.1,.21,.6); groove(Q.ON+.15,Q.OFF2-.05,.16,1.35)
# gutter bubbling: loud in the opening shot, faint afterwards
q=0
while q<DUR-.3:
    d=rng.uniform(.05,.13); t=tt(d); f=rng.uniform(130,330); add(q,np.sin(2*np.pi*(f*t+f*2.2*t*t/d/2))*np.sin(np.pi*t/d),.2 if q<2 else .035); q+=rng.uniform(.03,.16) if q<2 else rng.uniform(.1,.5)
# soft sad strings under the emotional scenes
def pad(a,b,notes,g):
    n=len(notes); L=(b-a)/n
    for i,ch in enumerate(notes):
        t=tt(L+.5); e=np.minimum(1,t*2.2)*np.minimum(1,(L+.5-t)*2.2)
        for f in ch: add(a+i*L,sum(np.sin(2*np.pi*f*k*t*(1+.0008*c)+.9*np.sin(2*np.pi*5*t)*.3)/k**1.6 for k in(1,2,3,4) for c in(-1,1))*e,g)
Am,Fm,Cm,Gm=(220,261.6,329.6),(174.6,220,261.6),(196,261.6,329.6),(196,246.9,293.7)
pad(Q.DD+.1,Q.RV+.1,[Am,Fm],.02); pad(AT['t3']+.4,Q.ON,[Am,Fm,Cm,Gm,Am,Fm,Cm,Gm],.022)
for i,f in enumerate((440,523.3,493.9,440,392,440,523.3,659.3,587.3,523.3,493.9,523.3)): add(AT['t4']-.2+i*(Q.ON-AT['t4'])/12,pluck(f,.9),.05)
# ringtone
for q0 in np.arange(Q.GG+.1,AT['t5'],1.9):
    if any(AT[k]-.1<q0<AT[k]+D[k] for k in('t3','t4')): g=.02
    else: g=.06
    for i,f in enumerate((1319,1175,740,831,1109,988,587,659)): t=tt(.11); add(q0+i*.12,np.sin(2*np.pi*f*t)*np.exp(-t*12),g)
# power down / up
def slide(f0,f1,d):
    t=tt(d); f=f0*(f1/f0)**(t/d); return np.sign(np.sin(2*np.pi*np.cumsum(f)/SR))*.4+np.sin(2*np.pi*np.cumsum(f)/SR)
def thunk(): t=tt(.3); return np.sin(2*np.pi*60*t)*np.exp(-t*14)+rng.standard_normal(len(t))*np.exp(-t*70)*.7
for t in(Q.OFF1,Q.OFF2): add(t,thunk(),.6); add(t,lp(slide(420,45,.95)*np.linspace(1,0,int(.95*SR)),8),.22)
add(Q.ON,thunk(),.4); add(Q.ON,lp(slide(120,700,.3)*np.linspace(1,.2,int(.3*SR)),8),.14)
# crickets in the dark
cr=np.sin(2*np.pi*4100*T)*(np.sin(2*np.pi*24*T)>0)*(np.sin(2*np.pi*1.3*T)>.3)
add(0,cr*(env(T,Q.OFF1+.8,Q.ON,.5)+env(T,Q.OFF2+.8,DUR+1,.3)),.011)
# motorbike: rpm and loudness follow the animation
C,G,RV,E,GG,OF=Q.CC,Q.SN+.4,Q.RV,Q.EE,Q.GG,Q.OFF2
rpm=np.interp(T,[C,C+1,C+1.5,G,G+.3,G+1.5,RV-.3,RV+.1,RV+1.4,E,GG-.1,OF+.4,OF+.8,OF+2.2,OF+5],[95,80,33,33,75,130,120,70,45,33,30,30,70,105,130])
amp=np.interp(T,[C-.1,C+1.1,C+1.6,G,G+.3,G+1,G+2,RV-.3,RV+.3,RV+1.4,E+.1,GG-.1,GG+.1,OF+.4,OF+.7,OF+2,OF+5],[0,1,.35,.35,1.1,1,0,0,.8,.7,.2,.15,0,0,.8,.45,.08])
ph=np.cumsum(rpm)/SR; pulse=np.exp(-(ph%1)*7)*np.sin(2*np.pi*ph*3)+.35*np.sin(2*np.pi*ph)
add(0,lp(pulse+noise*.12*np.exp(-(ph%1)*5),14)*amp,.3)
t=tt(.45); add(Q.CC+1.15,lp(rng.standard_normal(len(t)),3)*np.sin(2*np.pi*900*t)*np.exp(-t*6),.1)
# reverse beeps
for q in np.arange(Q.RV-.2,Q.EE-.1,.36): add(q,np.sin(2*np.pi*1150*tt(.17)),.07)
# rickshaw/bus horn
for q in(2.6,2.9): t=tt(.2); add(q,(np.sign(np.sin(2*np.pi*392*t))+np.sign(np.sin(2*np.pi*494*t)))*np.minimum(1,(.2-t)*30),.03)
# cartoon mumble voices synced to dialogue
def mumble(a,b,f0,g=.13):
    q=a
    while q<b:
        d=rng.uniform(.09,.17); t=tt(d); f=f0*rng.uniform(.85,1.25)*(1-.25*t/d); p=np.cumsum(f)/SR; F=rng.choice([500,650,800,950])
        x=sum(np.sin(2*np.pi*p*k)*np.exp(-((k*f0-F)/260)**2) for k in range(1,14))+.4*np.sin(2*np.pi*p)
        add(q,x*np.sin(np.pi*t/d)**.6,g); q+=d+rng.choice([.01,.02,.09])
# real voices when voices/KEY.wav exists, cartoon mumble as a stand-in otherwise
bed=mix.copy(); mix[:]=0; duck=np.ones(N)
for k in LINES:
    p=os.path.join(Q.HERE,'voices',k+'.wav')
    if os.path.exists(p):
        with wave.open(p) as w: x=np.frombuffer(w.readframes(w.getnframes()),'<i2')/32768; sr=w.getframerate()
        x=np.interp(np.arange(int(len(x)*SR/sr))/SR,np.arange(len(x))/sr,x); add(AT[k],x/max(1e-6,np.sqrt((x[np.abs(x)>.02]**2).mean())),.17)
    else: mumble(AT[k],AT[k]+D[k],{'hero':170,'thief':110,'uncle':130}[LINES[k][0]])
    duck=np.minimum(duck,1-.62*env(T,AT[k]-.12,AT[k]+D[k]+.15,.12))
mix+=bed*duck
# snatch, sad trombone, sparkle, cheer
t=tt(.22); add(Q.SN-.05,lp(rng.standard_normal(len(t)),5)*np.sin(np.pi*t/.22)**2,.5)
def brass(f,d,v=0): t=tt(d); p=np.cumsum(f*(1+v*np.sin(2*np.pi*5.5*t)))/SR; return sum(np.sin(2*np.pi*p*k)/k for k in range(1,7))*np.minimum(1,t*25)*np.minimum(1,(d-t)*8)
for q,f,d in((Q.SN+.75,233,.25),(Q.SN+1.02,220,.25),(Q.SN+1.29,208,.6)): add(q,brass(f,d,.02),.075)
for q,f,d in((Q.OFF2+.55,233,.27),(Q.OFF2+.83,220,.27),(DUR-1.0,196,.8)): add(q,brass(f,d,.02),.085)
def crowd(d):
    t=tt(d); x=np.zeros(len(t))
    for _ in range(16):
        f0=rng.uniform(170,420); p=np.cumsum(f0*(1+.12*np.sin(np.pi*t/d)+.02*np.sin(2*np.pi*rng.uniform(4,7)*t+rng.uniform(0,6))))/SR
        x+=sum(np.sin(2*np.pi*p*k)*np.exp(-((k*f0-900)/500)**2) for k in range(1,8))
    return (x/9+lp(rng.standard_normal(len(t)),4)*.6)*np.minimum(1,t*9)*np.minimum(1,(d-t)*5)
add(Q.ON+.1,crowd(2.5),.16)
mix=np.tanh(mix*1.5); mix*=.89/np.abs(mix).max(); mix[-int(.15*SR):]*=np.linspace(1,0,int(.15*SR))
tmp=tempfile.mkdtemp(); wav=tmp+'/a.wav'
with wave.open(wav,'wb') as w: w.setnchannels(1);w.setsampwidth(2);w.setframerate(SR);w.writeframes((mix*32767).astype('<i2').tobytes())
# ---- captions ----
W_,Y_,B_,R_,G_=(255,255,255),(255,221,64),(130,215,255),(255,120,105),(130,255,150)
TITLE=[(0,Q.STOP,'Karachi ka ek\naam din',W_),(Q.OFF1+.05,AT['u1']-.1,'LIGHT GAYI!',R_),(Q.SN+.5,Q.DD,'PHONE GAYA!',R_),(Q.RV,Q.EE,'Yeh wapas kyun\naa raha hai?!',W_),(Q.GG+.1,AT['t4']-.2,'AMMI CALLING...',G_),(Q.ON+.05,Q.OFF2,'LIGHT AA GAYI!!!',G_),(Q.OFF2+.3,AT['t6']-.1,'...phir gayi.',R_)]
SUB=[(AT[k],AT[k]+D[k]+.12,LINES[k][1],{'hero':B_,'thief':R_,'uncle':Y_}[LINES[k][0]]) for k in LINES]
F='/usr/share/fonts/opentype/inter/InterDisplay-ExtraBold.otf'
if not os.path.exists(F): F='/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf'
def cap(im,s,y,size,col,age):
    k=1+.18*max(0,1-age/.16)  # small pop-in
    d=ImageDraw.Draw(im); f=ImageFont.truetype(F,int(size*k))
    d.multiline_text((540,y),s,font=f,fill=col,anchor='mm',align='center',stroke_width=9,stroke_fill=(10,10,14),spacing=14)
n=int(DUR*FPS)
ff=subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','rgb24','-s','1080x1920','-r',str(FPS),'-i','-','-i',wav,'-r','30','-c:v','libx264','-crf','18','-preset','medium','-pix_fmt','yuv420p','-c:a','aac','-b:a','192k','-movflags','+faststart','-t',str(DUR),OUT],stdin=subprocess.PIPE)
last=None; miss=0
for i in range(n):
    p=f'{FR}/f_{i:04d}.png'
    try: last=Image.open(p).convert('RGB').resize((1080,1920),Image.LANCZOS)
    except (FileNotFoundError,OSError): miss+=1
    im=last.copy(); t=i/FPS
    for a,b,s,c in TITLE:
        if a<=t<b: cap(im,s,330,96,c,t-a)
    for a,b,s,c in SUB:
        if a<=t<b: cap(im,s,1440,68,c,t-a)
    ff.stdin.write(im.tobytes())
ff.stdin.close(); ff.wait(); print('missing frames',miss,'exit',ff.returncode)
