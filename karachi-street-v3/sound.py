"""Layered stereo mix, 48 kHz. All effects and music are synthesised here (original, no samples); voices come from voices/."""
import sys,os,wave,subprocess,json,numpy as np
import timeline as Q,script as X; from timeline import AT,D,CUT,OFF1,ON,OFF2,ARR,RING,PICK,GIVE,TAKE,DUR
H=os.path.dirname(os.path.abspath(__file__)); SR=48000; N=int(DUR*SR); T=np.arange(N)/SR; rng=np.random.default_rng(8); pi=np.pi
tt=lambda d:np.arange(int(d*SR))/SR
def filt(x,lo=0,hi=24000,s=1.):
    F=np.fft.rfft(x); f=np.fft.rfftfreq(len(x),1/SR); g=np.ones(len(f))
    if lo: g*=1/(1+(lo/np.maximum(f,1e-3))**(4*s))
    if hi<24000: g*=1/(1+(f/hi)**(4*s))
    return np.fft.irfft(F*g,len(x))
nse=lambda d:rng.standard_normal(int(d*SR))
norm=lambda x:x/max(1e-9,np.abs(x).max())
def conv(x,ir): n=len(x)+len(ir)-1; m=1<<int(np.ceil(np.log2(n))); return np.fft.irfft(np.fft.rfft(x,m)*np.fft.rfft(ir,m),m)[:n]
def ir(d,seed,hi=4500): r=np.random.default_rng(seed); t=tt(d); x=r.standard_normal(len(t))*np.exp(-t*5.5/d); x[:int(.012*SR)]=0; return filt(x,200,hi)/np.sqrt((x**2).sum())
IRL,IRR=ir(.9,1),ir(.9,2)
class Bus:
    def __init__(s): s.L=np.zeros(N+SR*2); s.R=np.zeros(N+SR*2)
    def add(s,t,x,g=1.,pan=0.,rev=0.):
        i=int(t*SR); 
        if i<0: x=x[-i:]; i=0
        a=(pan+1)*pi/4
        for B,k,I in((s.L,np.cos(a),IRL),(s.R,np.sin(a),IRR)):
            y=x*g*k*1.2; 
            if rev: w=conv(x*g*rev,I); y=np.concatenate([y,np.zeros(len(w)-len(y))])+w
            e=min(len(B),i+len(y)); B[i:e]+=y[:e-i] if e>i else 0
def load(p):
    with wave.open(p) as w: return np.frombuffer(w.readframes(w.getnframes()),'<i2')/32768
def seg(a,b,f=.15): return np.clip((T-a)/f,0,1)*np.clip((b-T)/f,0,1)
amb,sfx,mus,dia=Bus(),Bus(),Bus(),Bus()
lit=np.clip(seg(-1,OFF1,.05)+seg(ON,OFF2,.05),0,1)
# ---- ambience: traffic bed, distant horns, neighbourhood murmur made from our own cast, kids, vendor, crickets, mains hum
for sd,B in((1,amb.L),(2,amb.R)):
    r=np.random.default_rng(sd); w=r.standard_normal(N); B[:N]+=filt(w,45,260)*.030*(1+.35*np.sin(T*.43+sd))+filt(w,300,1500)*.0045*(1+.4*np.sin(T*.71+sd*2))
def horn(f,d,two=1.26): t=tt(d); x=sum(np.sin(2*pi*f*k*t)/k**.8+.8*np.sin(2*pi*f*two*k*t)/k**.8 for k in range(1,9)); return norm(x)*np.minimum(1,t*60)*np.minimum(1,(d-t)*40)
for t,f,d,p in((.9,410,.13,.7),(1.1,410,.2,.7),(6.6,350,.25,-.6),(9.4,466,.12,.5),(9.58,466,.12,.5),(20.0,370,.3,-.8),(30.6,392,.2,.8),(43.3,440,.1,.6),(43.45,440,.1,.6),(43.6,440,.35,.6),(50.7,410,.2,.7)): amb.add(t,filt(horn(f,d),200,1700),.020,p,1.6)
mur=np.zeros(N)
for i,k in enumerate(list(X.L)*3):
    x=load(f'{H}/voices/{k}.wav')[::-1]; j=int(rng.uniform(0,DUR-3)*SR); mur[j:j+len(x)]+=x[:max(0,N-j)]*rng.uniform(.5,1)
mur=filt(mur,250,1300); amb.L[:N]+=mur*.10*(.35+.65*lit); amb.R[:N]+=np.roll(mur,SR//3)*.10*(.35+.65*lit)
for k,t,p,g in(('bg_kid2',.05,.25,.13),('bg_kid1',2.55,.15,.12),('bg_vendor',8.0,.7,.05),('bg_vendor',29.0,.6,.03),('bg_kid1',44.0,-.2,.10)): amb.add(t,filt(load(f'{H}/voices/{k}.wav'),300,3400),g,p,1.3)
hum=(np.sin(2*pi*100*T)+.6*np.sin(2*pi*200*T)+.3*np.sin(2*pi*300*T)); amb.L[:N]+=hum*lit*.0035; amb.R[:N]+=hum*lit*.0035
cr=np.sin(2*pi*4300*T)*np.clip(np.sin(2*pi*21*T),0,1)*(np.sin(2*pi*.9*T+1)>.1); amb.R[:N]+=cr*(seg(OFF1+2.5,ON,1.2)+seg(OFF2+1.2,DUR,.8))*.0035
# ---- foley
def step(hard=.5): d=.13; t=tt(d); return filt(nse(d),90,900+900*hard)*np.exp(-t*42)+.5*np.sin(2*pi*(85-60*t)*t)*np.exp(-t*45)
k=0
while True:
    t=(k*.585+.30)/1.02; k+=1
    if t>CUT['A2']: break
    sfx.add(t,step(),.10,-.05,.25)
for k in range(1,5): sfx.add(CUT['A19']+k*.62,step(),.07,-.05,.25)
for k in range(9): sfx.add(CUT['A19']+.08+k*.30,step(1),.07*np.exp(-k*.16),.35,.7)
sfx.add(1.38,filt(nse(.09),500,3800)*np.exp(-tt(.09)*70)+np.sin(2*pi*620*tt(.09))*np.exp(-tt(.09)*60),.34,.1,.7)
t=tt(.42); sfx.add(1.60,filt(nse(.42),400,2600)*np.exp(-((t-.27)/.07)**2),.22,-.1)
gl=sum(np.sin(2*pi*f*tt(.7)+p)*np.exp(-tt(.7)*q) for f,p,q in zip(rng.uniform(2200,7200,22),rng.uniform(0,6,22),rng.uniform(7,28,22))); sfx.add(2.18,norm(gl)*.8+filt(nse(.7),2500,9000)*np.exp(-tt(.7)*22)*.25,.085,-.6,1.0); sfx.add(2.42,norm(gl[::1])*.5,.03,-.5,1.0)
def spark(d=.28): t=tt(d); x=nse(d)*(rng.random(len(t))>.82)*np.exp(-t*9); return filt(x,1400,9500)+.35*np.sign(np.sin(2*pi*100*t))*np.exp(-t*16)*filt(nse(d),200,3000)
for a in(.55,1.05,2.2,OFF1-.35): sfx.add(a,spark(),.085,-.7,.5)
def bang(): t=tt(.9); return np.sin(2*pi*(62*t+22*(1-np.exp(-t*18))/18*3))*np.exp(-t*7)+filt(nse(.9),80,2600)*np.exp(-t*17)*.8
def droop(): t=tt(1.15); f=100*np.exp(-t*1.6)+18; p=2*pi*np.cumsum(f)/SR; return (np.sin(p)+.6*np.sin(2*p)+.35*np.sin(3*p)+.2*np.sin(5*p))*np.exp(-t*2.1)
for a in(OFF1,OFF2): sfx.add(a,bang(),.40,-.35,.7); sfx.add(a+.03,spark(.4),.13,-.7,.6); sfx.add(a+.02,droop(),.17,0,.3)
for q in range(6): sfx.add(ON+.02+q*.075,filt(nse(.03),900,5000)*np.exp(-tt(.03)*160),.13,-.6+.24*q,.6)
sfx.add(ON,bang()*.6,.20,-.3,.6); t=tt(.5); sfx.add(ON,np.sin(2*pi*(60*t+80*t*t))*np.minimum(1,t*8)*np.exp(-t*3),.09)
for g,a,G in(('off',OFF1+.16,.30),('off',OFF2+.18,.30),('on',ON+.12,.42)):
    for i,(sp,_) in enumerate(X.CROWD[g]):
        x=load(f'{H}/voices/crowd_{g}{i}.wav')
        for r,dl,p in((1.0,0,0),(1.13,.11,.4),(.90,.17,-.4)): y=np.interp(np.arange(0,len(x)-1,r),np.arange(len(x)),x); sfx.add(a+rng.uniform(0,.22)+dl,filt(y,180,4200),G*.42,np.clip(rng.uniform(-.8,.8)+p,-1,1),1.0)
t=tt(2.0); 
for i in range(26): sfx.add(ON+.35+rng.uniform(0,1.7),filt(nse(.05),700,4500)*np.exp(-tt(.05)*90),.055,rng.uniform(-.9,.9),.5)
# generator: two failed pulls then a distant chug that stays under everything
G0=OFF1+6.4
for a in(0,.55): t=tt(.4); sfx.add(G0+a,filt(nse(.4),150,1500)*np.sin(pi*t/.4)*(1+np.sin(2*pi*(18+30*t)*t)),.05,.75,.7)
m=(T>G0+1.05)&(T<ON+.6); f=17+1.5*np.clip(1-(T-G0-1.05)*1.5,-1,1)+.25*np.sin(T*3); ph=np.cumsum(f)/SR; chug=filt((np.exp(-(ph%1)*9)*np.sin(2*pi*ph*4)+.25*rng.standard_normal(N)*np.exp(-(ph%1)*7))*m,60,650); amb.R[:N]+=chug*.036; amb.L[:N]+=chug*.013
# 70cc motorcycle
def engine(pts,amps,hi=2400):
    f=np.interp(T,*zip(*pts)); a=np.interp(T,*zip(*amps)); ph=np.cumsum(f)/SR; u=ph%1; x=np.exp(-u*8)*np.sin(2*pi*u*3.2)+.5*np.exp(-u*14)*rng.standard_normal(N)+.3*np.sin(2*pi*ph); return filt(x,70,hi)*a
a5=CUT['A5']; eng=engine([(a5-1.3,92),(ARR-.35,74),(ARR,30),(ARR+.35,25),(CUT['A10'],25),(CUT['A11']-.1,25),(CUT['A11']+.15,6)],[(a5-1.4,0),(a5-.4,.10),(ARR-.3,.34),(ARR+.1,.17),(ARR+.6,.075),(CUT['A7'],.045),(CUT['A10'],.03),(CUT['A11']-.1,.028),(CUT['A11']+.12,0)])
sfx.L[:N]+=eng*.62; sfx.R[:N]+=eng*.85
t=tt(.32); sfx.add(ARR-.28,filt(np.sin(2*pi*(2100-500*t)*t)+.6*nse(.32),900,5000)*np.sin(pi*t/.32),.035,.3,.5)
s0=OFF2+.36; e2=engine([(s0,30),(s0+.4,48),(s0+1.2,72),(s0+1.35,50),(s0+2.6,88),(s0+2.75,66),(s0+6,112)],[(s0-.02,0),(s0+.12,.15),(s0+1.0,.12),(s0+3,.05),(s0+7,.014)],2000); sfx.L[:N]+=e2*.7; sfx.R[:N]+=e2*.7
# phone
def bell(f,d=.5): t=tt(d); return (np.sin(2*pi*f*t)+.45*np.sin(2*pi*f*2.76*t)*np.exp(-t*14)+.2*np.sin(2*pi*f*5.4*t)*np.exp(-t*24))*np.exp(-t*8)
for i,f in enumerate((880,659)): sfx.add(AT['s2']-.45+i*.13,bell(f,.25),.075,.15)
RT=[(0,784),(.14,988),(.28,1175),(.42,988),(.63,1319),(.84,1175)]; q=RING
while q<PICK-.05:
    for a,f in RT:
        if q+a<PICK-.03: 
            loud=not any(AT[k]-.05<q+a<AT[k]+D[k] for k in('s4','s5')); emo_=q+a>AT['s5']-.3; sfx.add(q+a,bell(f,.45),(.085 if loud else .028)*(.45 if emo_ else 1),.1,.2)
    t=tt(.9); sfx.add(q,np.sin(2*pi*165*t)*(np.sin(2*pi*28*t)>0)*np.minimum(1,(.9-t)*20),.010 if q<AT['s5'] else .004,.1); q+=1.55
sfx.add(PICK,bell(1047,.12),.05,.05)
# cloth / hand foley on hand-overs, shoulder pat, teacup
for a,g in((TAKE,.06),(GIVE,.05),(GIVE+.42,.05),(CUT['A17']+.62,.05),(AT['s8']+.2,.05)): t=tt(.16); sfx.add(a,filt(nse(.16),300,2600)*np.sin(pi*t/.16)**2,g)
t=tt(.35); sfx.add(AT['c1']+1.62,filt(nse(.35),900,4200)*np.sin(pi*t/.35)*(1+.8*np.sin(2*pi*34*t)),.05,-.2)
# ---- music (original): pizzicato+dholak opener, low tension, rubab-like theme, dhol celebration
def dhol(f=82,d=.42): t=tt(d); return np.sin(2*pi*(f*t+f*.55*(1-np.exp(-t*26))/26))*np.exp(-t*9)+.22*filt(nse(d),200,1800)*np.exp(-t*60)
def tak(): t=tt(.12); return (np.sin(2*pi*395*t)+.7*np.sin(2*pi*628*t)+.4*np.sin(2*pi*910*t))*np.exp(-t*48)+.25*filt(nse(.12),1500,7000)*np.exp(-t*90)
def ks(f,d,br=.5):
    n=int(SR/f); b=filt(np.random.default_rng(int(f*10)).standard_normal(max(n,64)),60,1500+6500*br)[:n]; out=np.zeros(int(d*SR)); y=b.copy(); i=0
    while i<len(out): m=min(n,len(out)-i); out[i:i+m]=y[:m]; y=.996*(.5*y+.5*np.roll(y,1)); i+=n
    t=tt(d); return norm(out[:len(t)])*np.minimum(1,(d-t)*20)
Sc={'S':220,'r':233.1,'R':246.9,'g':261.6,'G':277.2,'m':293.7,'P':329.6,'d':349.2,'D':370,'n':392,'N':415.3,"S'":440,"R'":493.9,"g'":523.3}
def groove(a,b,st,g,mel):
    i=0;t=a
    while t<b-.04:
        k=i%8
        if k in(0,3,6): mus.add(t,dhol(82 if k!=3 else 98),.20*g,-.1)
        if k in(2,4,5,7): mus.add(t,tak(),.045*g,.2)
        n=mel[i%len(mel)]
        if n!='-': mus.add(t,ks(Sc[n],.45,.7),.085*g,.25,.15)
        t+=st;i+=1
groove(0,OFF1-.02,.172,.62,['S','-','G','P','-','G','m','P','D','-','P','G','R','G','S','-'])
t=tt(ARR-a5+1.3); mus.add(a5-.9,sum(np.sin(2*pi*f*t+.4*np.sin(2*pi*4.6*t)) for f in(110,116.5,164.8))*np.minimum(1,t/1.2)*np.minimum(1,(t[-1]-t)*3+.01),.018,0,.3)
for q in np.arange(ARR+.1,CUT['A7']+.4,.62): mus.add(q,ks(110,.3,.25),.045,-.15)
def pad(a,b,ch,g):
    L=(b-a)/len(ch)
    for i,c in enumerate(ch):
        t=tt(L+1.0); e=np.minimum(1,t*1.1)*np.minimum(1,(L+1.0-t)*1.1)
        for j,f in enumerate(c):
            x=sum(np.sin(2*pi*f*k*t*(1+d_)+k*.5*np.sin(2*pi*4.9*t+j))/k**1.9 for k in(1,2,3,4) for d_ in(-.0009,.0011)); mus.add(a+i*L,x*e,g,(-.4,0,.4)[j%3],.4)
e0=AT['s4']+D['s4']+.1; pad(e0,ON-.3,[(110,164.8,261.6),(87.3,174.6,220),(130.8,196,261.6),(98,196,246.9),(110,164.8,261.6),(87.3,174.6,261.6),(98,196,293.7)],.0135)
th_=[(0,"g",1),(.9,"P",.8),(1.5,"m",.6),(2.1,"g",1.2),(3.3,"R",.6),(3.8,"g",1.4),(5.4,"P",.8),(6.1,"d",.6),(6.7,"P",1.2),(8.0,"g",.6),(8.5,"R",.6),(9.0,"S",1.6),(10.8,"g",.8),(11.5,"P",.8),(12.2,"S'",1.6)]
for a,n,d in th_:
    if e0+.4+a<ON-.5: mus.add(e0+.4+a,ks(Sc[n],d+.9,.45),.085,.15,.6); mus.add(e0+.43+a,ks(Sc[n]*2,.5,.3),.016,.3,.6)
groove(ON+.14,OFF2-.01,.128,1.15,["S'",'-',"S'","R'","g'","-","R'","S'",'P','-','P','D',"S'",'-',"S'",'-'])
for a,n in((AT['b5']+D['b5']+.10,'S'),(AT['b5']+D['b5']+.24,'G'),(AT['b5']+D['b5']+.38,'P')): mus.add(a,ks(Sc[n],.5,.7),.10,.1,.3)
i=0
for q in np.arange(CUT['A19']+.12,DUR,.172): mus.add(q,ks(Sc[['S','-','G','P','-','G','m','P'][i%8]] if ['S','-','G','P','-','G','m','P'][i%8]!='-' else 110,.4,.7),.05 if ['S','-','G','P','-','G','m','P'][i%8]!='-' else 0,.25,.15); i+=1
# ---- dialogue
duck=np.ones(N+2*SR); TT=np.arange(N+2*SR)/SR; PAN={'bilal':-.10,'shani':.12,'chacha':-.05,'ammi':.05}
for k,v in X.L.items():
    x=load(f'{H}/voices/{k}.wav'); 
    if v[0]=='ammi': x=norm(filt(x,380,3000,1.6)); x=np.tanh(x*2.2)*.20
    if k in('b1','b6','b2'): rv=.12
    else: rv=.16
    dia.add(AT[k],x,1.0,PAN[v[0]],rv); duck=np.minimum(duck,1-.62*np.clip((TT-AT[k]+.12)/.12,0,1)*np.clip((AT[k]+D[k]+.18-TT)/.18,0,1))
dia.add(CUT['A19']+.35,filt(load(f'{H}/voices/bg_oye.wav'),350,3000),.10,.45,1.8)
# deliberate near-silence before the two driest punchlines
hush=1-.82*np.clip((TT-(AT['b4']-.62))/.12,0,1)*np.clip((AT['b4']+.05-TT)/.15,0,1)-.80*np.clip((TT-(AT['b5']-.60))/.12,0,1)*np.clip((AT['b5']+.05-TT)/.15,0,1)
out=[]
for ch in('L','R'): out.append((getattr(dia,ch)*1.15+getattr(mus,ch)*duck*hush*.95+getattr(sfx,ch)*(1-(1-duck)*.45)*(1-(1-hush)*.6)+getattr(amb,ch)*(1-(1-duck)*.35)*hush)[:N])
x=np.stack(out,1); x=np.tanh(x*1.05); x[:240]*=np.linspace(0,1,240)[:,None]; x[-960:]*=np.linspace(1,0,960)[:,None]
def save(p,x):
    with wave.open(p,'wb') as w: w.setnchannels(2);w.setsampwidth(2);w.setframerate(SR);w.writeframes((np.clip(x,-1,1)*32767).astype('<i2').tobytes())
raw=sys.argv[1]+'.raw.wav'; save(raw,x/max(1,np.abs(x).max()))
r=subprocess.run(['ffmpeg','-hide_banner','-i',raw,'-af','loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json','-f','null','-'],capture_output=True,text=True).stderr; j=json.loads(r[r.rindex('{'):])
subprocess.run(['ffmpeg','-y','-loglevel','error','-i',raw,'-af',f"loudnorm=I=-14:TP=-1.5:LRA=11:measured_I={j['input_i']}:measured_TP={j['input_tp']}:measured_LRA={j['input_lra']}:measured_thresh={j['input_thresh']}:offset={j['target_offset']}:linear=false,alimiter=limit=0.82:level=false",'-ar','48000',sys.argv[1]],check=True); os.remove(raw)
s=lambda b,a,c: 20*np.log10(np.sqrt(((b.L[int(a*SR):int(c*SR)]**2+b.R[int(a*SR):int(c*SR)]**2)/2).mean())+1e-9)
for k in X.L: a,b=AT[k],AT[k]+D[k]; print(k,'voice',round(s(dia,a,b),1),'mus',round(s(mus,a,b)-6,1),'sfx',round(s(sfx,a,b),1),'amb',round(s(amb,a,b),1))
