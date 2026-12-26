"""Synthesise sound, burn captions, encode. Usage: python finish.py FRAMES_DIR OUT.mp4"""
import sys,os,subprocess,wave,tempfile
import numpy as np
from PIL import Image,ImageDraw,ImageFont
FR,OUT=sys.argv[1:3]; FPS=15; DUR=30.0; SR=44100; N=int(SR*DUR); rng=np.random.default_rng(3); T=np.arange(N)/SR
mix=np.zeros(N)
def add(t,x,g=1.):
    i=int(t*SR); x=x[:max(0,N-i)]; mix[i:i+len(x)]+=x*g
def tt(d): return np.arange(int(d*SR))/SR
def lp(x,k): return np.convolve(x,np.ones(k)/k,'same')
def env(t,a,b,f=.1): return np.clip((t-a)/f,0,1)*np.clip((b-t)/f,0,1)
# street bed and electric hum (hum exists only while there is power)
noise=rng.standard_normal(N); add(0,lp(noise,90)*(.75+.25*np.sin(T*.8)),.35)
on=env(T,-1,6.6,.03)+env(T,25,28.2,.03); add(0,(np.sin(2*np.pi*100*T)+.5*np.sin(2*np.pi*200*T))*on,.012)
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
groove(.3,6.5,.21,1); groove(25.15,28.15,.16,1.35)
# power down / up
def slide(f0,f1,d):
    t=tt(d); f=f0*(f1/f0)**(t/d); return np.sign(np.sin(2*np.pi*np.cumsum(f)/SR))*.4+np.sin(2*np.pi*np.cumsum(f)/SR)
def thunk(): t=tt(.3); return np.sin(2*np.pi*60*t)*np.exp(-t*14)+rng.standard_normal(len(t))*np.exp(-t*70)*.7
for t in(6.6,28.2): add(t,thunk(),.6); add(t,lp(slide(420,45,.95)*np.linspace(1,0,int(.95*SR)),8),.22)
add(25,thunk(),.4); add(25,lp(slide(120,700,.3)*np.linspace(1,.2,int(.3*SR)),8),.14)
# crickets in the dark
cr=np.sin(2*np.pi*4100*T)*(np.sin(2*np.pi*24*T)>0)*(np.sin(2*np.pi*1.3*T)>.3)
add(0,cr*(env(T,7.4,24.9,.5)+env(T,29,31,.3)),.011)
# motorbike: rpm and loudness follow the animation
rpm=np.interp(T,[9.4,10.6,11.1,13.0,13.3,14.6,16.8,17.1,18.4,18.6,30],[95,80,33,33,75,130,120,70,45,33,31])
amp=np.interp(T,[9.3,10.8,11.2,13,13.3,14.0,15.2,16.7,17.3,18.4,18.7,25,30],[0,1,.45,.45,1.1,1,0,0,.8,.8,.3,.22,.2])
ph=np.cumsum(rpm)/SR; pulse=np.exp(-(ph%1)*7)*np.sin(2*np.pi*ph*3)+.35*np.sin(2*np.pi*ph)
add(0,lp(pulse+noise*.12*np.exp(-(ph%1)*5),14)*amp,.3)
t=tt(.45); add(10.75,lp(rng.standard_normal(len(t)),3)*np.sin(2*np.pi*900*t)*np.exp(-t*6),.1)
# reverse beeps
for q in np.arange(16.6,18.4,.36): add(q,np.sin(2*np.pi*1150*tt(.17)),.07)
# rickshaw/bus horn
for q in(1.1,1.4): t=tt(.2); add(q,(np.sign(np.sin(2*np.pi*392*t))+np.sign(np.sin(2*np.pi*494*t)))*np.minimum(1,(.2-t)*30),.03)
# cartoon mumble voices synced to dialogue
def mumble(a,b,f0,g=.13):
    q=a
    while q<b:
        d=rng.uniform(.09,.17); t=tt(d); f=f0*rng.uniform(.85,1.25)*(1-.25*t/d); p=np.cumsum(f)/SR; F=rng.choice([500,650,800,950])
        x=sum(np.sin(2*np.pi*p*k)*np.exp(-((k*f0-F)/260)**2) for k in range(1,14))+.4*np.sin(2*np.pi*p)
        add(q,x*np.sin(np.pi*t/d)**.6,g); q+=d+rng.choice([.01,.02,.09])
mumble(1.6,4.4,165); mumble(7.4,9.2,185); mumble(11.3,12.5,105); mumble(15.6,17.2,150); mumble(18.7,21.3,110); mumble(21.6,23.8,190)
# snatch, sad trombone, sparkle, cheer
t=tt(.22); add(12.68,lp(rng.standard_normal(len(t)),5)*np.sin(np.pi*t/.22)**2,.5)
def brass(f,d,v=0): t=tt(d); p=np.cumsum(f*(1+v*np.sin(2*np.pi*5.5*t)))/SR; return sum(np.sin(2*np.pi*p*k)/k for k in range(1,7))*np.minimum(1,t*25)*np.minimum(1,(d-t)*8)
for q,f,d in((14.05,233,.3),(14.38,220,.3),(14.71,208,.75)): add(q,brass(f,d,.02),.075)
for q,f,d in((28.7,233,.27),(28.98,220,.27),(29.26,196,.7)): add(q,brass(f,d,.02),.085)
def crowd(d):
    t=tt(d); x=np.zeros(len(t))
    for _ in range(16):
        f0=rng.uniform(170,420); p=np.cumsum(f0*(1+.12*np.sin(np.pi*t/d)+.02*np.sin(2*np.pi*rng.uniform(4,7)*t+rng.uniform(0,6))))/SR
        x+=sum(np.sin(2*np.pi*p*k)*np.exp(-((k*f0-900)/500)**2) for k in range(1,8))
    return (x/9+lp(rng.standard_normal(len(t)),4)*.6)*np.minimum(1,t*9)*np.minimum(1,(d-t)*5)
add(25.1,crowd(3.05),.16)
mix=np.tanh(mix*1.5); mix*=.89/np.abs(mix).max(); mix[-int(.15*SR):]*=np.linspace(1,0,int(.15*SR))
tmp=tempfile.mkdtemp(); wav=tmp+'/a.wav'
with wave.open(wav,'wb') as w: w.setnchannels(1);w.setsampwidth(2);w.setframerate(SR);w.writeframes((mix*32767).astype('<i2').tobytes())
# ---- captions ----
W_,Y_,B_,R_,G_=(255,255,255),(255,221,64),(130,215,255),(255,120,105),(130,255,150)
TITLE=[(0,5.3,'Karachi ka ek\naam din',W_),(5.4,6.55,'Sab kuch theek\nchal raha tha...',W_),(6.65,9.6,'LIGHT GAYI!',R_),(13.3,15.4,'PHONE GAYA!',R_),(16.0,18.4,'Yeh wapas kyun\naa raha hai?!',W_),(25.05,28.2,'LIGHT AA GAYI!!!',G_),(28.6,30,'...phir gayi.',R_)]
SUB=[(1.6,4.9,'Haan yaar, aaj sab set hai!',B_),(7.4,9.5,'Abhi toh aayi thi yaar!',B_),(11.2,12.8,'Phone nikaal, jaldi!',R_),(15.6,17.4,'Chalo... roz ka kaam hai.',B_),(18.6,20.1,'Bhai! Sirf 2% battery?!',R_),(20.1,21.6,'Charger bhi do!',R_),(21.7,24.5,'Light hi nahi hai bhai!',B_)]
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
