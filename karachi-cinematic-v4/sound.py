"""V4 mix, 48 kHz: street, foley, silence, almost no music. All effects and music are synthesised here (original, no samples); voices come from voices/."""
import sys,os,wave,subprocess,json,numpy as np
import timeline as Q; from script import L as LN; from timeline import AT,D,CUT,OFF1,ON,OFF2,ARR,RING,PICK,GIVE,TAKE,STEAL,HANG,DUR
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
amb,sfx,mus,dia=Bus(),Bus(),Bus(),Bus(); E=lambda k:AT[k]+D[k]
# the two power cuts reach our corner a little after the event time (see power() in episode.py)
O1,O2,N1=OFF1+.38,OFF2+.23,ON+.11; lit=np.clip(seg(-1,O1,.04)+seg(N1,O2,.04),0,1)
def horn(f,d,two=1.26): t=tt(d); x=sum(np.sin(2*pi*f*k*t)/k**.8+.8*np.sin(2*pi*f*two*k*t)/k**.8 for k in range(1,9)); return norm(x)*np.minimum(1,t*60)*np.minimum(1,(d-t)*40)
def step(hard=.5): d=.13; t=tt(d); return filt(nse(d),90,900+900*hard)*np.exp(-t*42)+.5*np.sin(2*pi*(85-60*t)*t)*np.exp(-t*45)
def spark(d=.28): t=tt(d); x=nse(d)*(rng.random(len(t))>.82)*np.exp(-t*9); return filt(x,1400,9500)+.35*np.sign(np.sin(2*pi*100*t))*np.exp(-t*16)*filt(nse(d),200,3000)
def bang(): t=tt(.9); return np.sin(2*pi*(62*t+22*(1-np.exp(-t*18))/18*3))*np.exp(-t*7)+filt(nse(.9),80,2600)*np.exp(-t*17)*.8
def droop(): t=tt(1.15); f=100*np.exp(-t*1.6)+18; p=2*pi*np.cumsum(f)/SR; return (np.sin(p)+.6*np.sin(2*p)+.35*np.sin(3*p)+.2*np.sin(5*p))*np.exp(-t*2.1)
def bell(f,d=.5): t=tt(d); return (np.sin(2*pi*f*t)+.45*np.sin(2*pi*f*2.76*t)*np.exp(-t*14)+.2*np.sin(2*pi*f*5.4*t)*np.exp(-t*24))*np.exp(-t*8)
def engine(pts,amps,hi=2400):
    f=np.interp(T,*zip(*pts)); a=np.interp(T,*zip(*amps)); ph=np.cumsum(f)/SR; u=ph%1; x=np.exp(-u*8)*np.sin(2*pi*u*3.2)+.5*np.exp(-u*14)*rng.standard_normal(N)+.3*np.sin(2*pi*ph); return filt(x,70,hi)*a
def ks(f,d,br=.5):
    n=int(SR/f); b=filt(np.random.default_rng(int(f*10)).standard_normal(max(n,64)),60,1500+6500*br)[:n]; out=np.zeros(int(d*SR)); y=b.copy(); i=0
    while i<len(out): m=min(n,len(out)-i); out[i:i+m]=y[:m]; y=.996*(.5*y+.5*np.roll(y,1)); i+=n
    t=tt(d); return norm(out[:len(t)])*np.minimum(1,(d-t)*20)
def click(d=.02,lo=1200,hi=7000,k=200): return filt(nse(d),lo,hi)*np.exp(-tt(d)*k)
def clink(f=3100): t=tt(.35); return norm(sum(np.sin(2*pi*f*r*t)*np.exp(-t*q) for r,q in((1,16),(1.52,22),(2.31,30))))
def cloth(d=.18): t=tt(d); return filt(nse(d),300,2400)*np.sin(pi*t/d)**2
# ---- ambience, quieter and closer after the lights go
for sd,B in((1,amb.L),(2,amb.R)):
    r=np.random.default_rng(sd); w=r.standard_normal(N); B[:N]+=filt(w,45,260)*.026*(1+.35*np.sin(T*.43+sd))+filt(w,300,1500)*.0040*(1+.4*np.sin(T*.71+sd*2))
for t,f,d,p in((2.6,410,.13,.7),(2.8,410,.2,.7),(9.6,350,.25,-.6),(18.6,466,.12,.5),(41.0,370,.3,-.8),(56.2,392,.2,.8),(60.8,440,.1,.6),(89.7,440,.1,.6),(89.9,440,.3,.6),(108.9,410,.2,.7)): amb.add(t,filt(horn(f,d),200,1700),.016,p,1.6)
for k,t,p,g in(('bg_vendor',3.2,.7,.05),('bg_kid1',10.4,.3,.07),('bg_vendor',46.5,.6,.022),('bg_kid2',62.6,.3,.05)): amb.add(t,filt(load(f'{H}/voices/{k}.wav'),300,3400),g,p,1.3)
hum=(np.sin(2*pi*100*T)+.6*np.sin(2*pi*200*T)+.3*np.sin(2*pi*300*T)); fan=filt(rng.standard_normal(N),120,700)*(1+.55*np.sin(2*pi*5.2*T)); amb.L[:N]+=(hum*.0045+fan*.010)*lit; amb.R[:N]+=(hum*.0040+fan*.006)*lit
cr=np.sin(2*pi*4300*T)*np.clip(np.sin(2*pi*21*T),0,1)*(np.sin(2*pi*.9*T+1)>.1); amb.R[:N]+=cr*(seg(O1+2.2,N1,1.2)+seg(O2+1.0,DUR,.8))*.0035
for t in np.arange(1.0,O1,1.9): amb.add(t+.3*np.sin(t*3),clink(2600+400*np.sin(t*5)),.007,-.7,.9)      # tea stall
# rickshaw passing in the opening
t=tt(4.6); ph=np.cumsum(30+3*np.sin(t))/SR; x=filt(np.exp(-(ph%1)*7)*np.sin(2*pi*(ph%1)*3)+.3*nse(4.6)*np.exp(-(ph%1)*9),70,1500)*np.sin(pi*t/4.6)**2; amb.add(0,x,.05,.5,.4)
# ---- power
for a in(O1-.30,): sfx.add(a,spark(),.06,-.6,.5)
for a in(O1,O2): sfx.add(a,bang(),.34,-.35,.7); sfx.add(a+.02,droop(),.15,0,.3)
for i in range(5): sfx.add(N1+.02+i*.07,filt(nse(.03),900,5000)*np.exp(-tt(.03)*160),.10,-.6+.24*i,.6)
sfx.add(N1,bang()*.6,.13,-.3,.6)
for g,a,G in(('off',O1+.35,.26),('on',N1+.05,.12),('off',O2+.10,.11)):
    for i in range(5):
        x=load(f'{H}/voices/crowd_{g}{i}.wav')
        for r,dl,p in((1.0,0,0),(1.13,.11,.4),(.90,.17,-.4)): y=np.interp(np.arange(0,len(x)-1,r),np.arange(len(x)),x); sfx.add(a+rng.uniform(0,.22)+dl,filt(y,180,3200),G*.42,np.clip(rng.uniform(-.8,.8)+p,-1,1),1.4)
# ---- foley tied to visible action
def sip(a,g=.05,p=-.3): t=tt(.32); sfx.add(a,filt(nse(.32),900,4200)*np.sin(pi*t/.32)*(1+.8*np.sin(2*pi*34*t)),g,p)
sip(CUT['W0']+.62,.045); sip(CUT['WD']+.40,.05); sip(CUT['T3']+.70,.03); sip(CUT['GV']+.75,.02)
sfx.add(Q.CUP+.42,clink(2700),.05,-.35,.3); sfx.add(CUT['Cd']+.05,clink(3000),.02,-.2,.3)
for a,g in((HANG+.05,.05),(TAKE-.45,.05),(TAKE,.07),(CUT['Sl']+.05,.03),(GIVE-.35,.04),(GIVE,.06),(AT['s13']-.05,.07),(Q.TURN+.1,.06),(CUT['Cc']+.05,.02),(AT['s9']+.3,.04),(CUT['Sn']+.05,.03)): sfx.add(a,cloth(),g,.1)
sfx.add(HANG,bell(620,.12),.03,-.05); sfx.add(TAKE+.02,click(.03,300,3000,120),.10,.05)
for a in(Q.TURN+.05,Q.TURN+.32,AT['s13']+1.95,AT['s13']+2.2): sfx.add(a,step(.8),.10,.25,.35)
i=0
for a in np.arange(CUT['KH']+.05,DUR-.25,.105): sfx.add(a,filt(nse(.07),1800,7500)*np.sin(pi*tt(.07)/.07),.030*(.6+.4*np.sin(i*2.1)),-.05); i+=1
for a in np.arange(AT['c10']+.2,CUT['KH'],.16): sfx.add(a,filt(nse(.06),1800,6500)*np.sin(pi*tt(.06)/.06),.012,-.1)
# ---- motorcycle: arrives, idles while he sits on it, is stolen behind his back
b=Q.BIKE; LT=CUT['P2']; e1=engine([(b-.1,92),(ARR-.35,74),(ARR,30),(ARR+.35,25),(LT,25)],[(b-.3,0),(b+.5,.14),(ARR-.3,.32),(ARR+.1,.15),(ARR+.6,.05),(CUT['Bc2'],.030),(CUT['Bf'],.022),(CUT['Bf']+.05,.012),(LT-.15,.020),(LT-.05,0)]); sfx.L[:N]+=e1*.60; sfx.R[:N]+=e1*.85
t=tt(.32); sfx.add(ARR-.28,filt(np.sin(2*pi*(2100-500*t)*t)+.6*nse(.32),900,5000)*np.sin(pi*t/.32),.035,.3,.5)
s0=STEAL+.30; e2=engine([(s0,30),(s0+.4,46),(s0+1.6,66),(s0+1.75,50),(s0+3.4,84),(s0+6,104)],[(s0-.02,0),(s0+.12,.085),(s0+1.2,.07),(s0+3,.042),(s0+5.2,.022),(s0+8,.004),(s0+9,0)],1700); sfx.L[:N]+=e2*.62; sfx.R[:N]+=e2*.62
# ---- phone
for i,f in enumerate((880,659)): sfx.add(CUT['PH']+.12+i*.13,bell(f,.25),.075,.1)
RT=[(0,784),(.14,988),(.28,1175),(.42,988),(.63,1319),(.84,1175)]; q=RING
while q<PICK-.05:
    for a,f in RT:
        if q+a<PICK-.03: sfx.add(q+a,bell(f,.45),.085,.1,.2)
    t=tt(.9); sfx.add(q,np.sin(2*pi*165*t)*(np.sin(2*pi*28*t)>0)*np.minimum(1,(.9-t)*20),.010,.1); q+=1.55
sfx.add(PICK,bell(1047,.12),.05,.05); sfx.add(E('s9')+.12,bell(523,.10),.035,.1); sfx.add(E('s9')+.24,bell(392,.16),.035,.1)
# ---- music: only under the mother's memory, and three plucked notes at the very end
Sc={'S':220,'R':246.9,'g':261.6,'G':277.2,'m':293.7,'P':329.6,'d':349.2}
def pad(a,b,ch,g):
    L=(b-a)/len(ch)
    for i,c in enumerate(ch):
        t=tt(L+1.0); e=np.minimum(1,t*1.1)*np.minimum(1,(L+1.0-t)*1.1)
        for j,f in enumerate(c): mus.add(a+i*L,sum(np.sin(2*pi*f*k*t*(1+d_)+k*.5*np.sin(2*pi*4.9*t+j))/k**1.9 for k in(1,2,3,4) for d_ in(-.0009,.0011))*e,g,(-.4,0,.4)[j%3],.4)
m0=E('s9')+.30; pad(m0,CUT['W3']-.6,[(110,164.8,261.6),(87.3,174.6,220),(98,196,246.9)],.011)
for a,n,dd in((.5,'g',1),(1.5,'P',.8),(2.2,'m',.7),(2.9,'g',1.3),(4.4,'R',.7),(5.0,'g',.9),(6.0,'S',1.8)):
    if m0+a<CUT['W3']-.7: mus.add(m0+a,ks(Sc[n],dd+.9,.4),.070,.15,.6)
for i,n in enumerate('SGP'): mus.add(DUR-.62+i*.14,ks(Sc[n],.5,.7),.09,.1,.3)
# ---- dialogue
TT=np.arange(N+2*SR)/SR; duck=np.ones(N+2*SR); PAN=dict(bilal=-.08,shani=.14,chacha=-.18,ammi=.06)
for k,sp,*_ in LN:
    x=load(f'{H}/voices/ep/{k}.wav'); v=np.abs(x)>.02; x=x/np.sqrt((x[v]**2).mean())*.12; x=np.tanh(x)
    if sp=='ammi': x=norm(filt(x,380,3000,1.6)); x=np.tanh(x*2.2)*(.17 if k=='a1' else .20)
    dia.add(AT[k],x,1.,PAN[sp],.13); duck=np.minimum(duck,1-.60*np.clip((TT-AT[k]+.12)/.12,0,1)*np.clip((E(k)+.18-TT)/.18,0,1))
hush=np.ones(N+2*SR)      # the street almost stops before the driest lines
for a,b_,g in((E('s2')+.1,AT['s3'],.6),(E('b7')+.1,AT['s5'],.5),(E('s5')+.05,AT['b8'],.8),(E('b8')+.15,CUT['T3']+.3,.7),(E('s12')+.1,AT['c7'],.75),(E('c7')+.1,CUT['W4']+.5,.7),(CUT['Bh'],AT['b9'],.75),(E('s14')+.05,AT['c10'],.5)): hush=np.minimum(hush,1-g*np.clip((TT-a)/.15,0,1)*np.clip((b_-TT)/.15,0,1))
out=[]
for ch in('L','R'): out.append((getattr(dia,ch)*1.15+getattr(mus,ch)*duck+getattr(sfx,ch)*(1-(1-duck)*.55)*(1-(1-hush)*.5)+2.3*getattr(amb,ch)*(1-(1-duck)*.35)*hush)[:N])
x=np.stack(out,1); x=np.tanh(x*1.05); x[:240]*=np.linspace(0,1,240)[:,None]; x[-960:]*=np.linspace(1,0,960)[:,None]
def save(p,x):
    with wave.open(p,'wb') as w: w.setnchannels(2);w.setsampwidth(2);w.setframerate(SR);w.writeframes((np.clip(x,-1,1)*32767).astype('<i2').tobytes())
raw=sys.argv[1]+'.raw.wav'; save(raw,x/max(1,np.abs(x).max()))
r=subprocess.run(['ffmpeg','-hide_banner','-i',raw,'-af','loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json','-f','null','-'],capture_output=True,text=True).stderr; j=json.loads(r[r.rindex('{'):])
subprocess.run(['ffmpeg','-y','-loglevel','error','-i',raw,'-af',f"loudnorm=I=-14:TP=-1.5:LRA=11:measured_I={j['input_i']}:measured_TP={j['input_tp']}:measured_LRA={j['input_lra']}:measured_thresh={j['input_thresh']}:offset={j['target_offset']}:linear=false,alimiter=limit=0.82:level=false",'-ar','48000',sys.argv[1]],check=True); os.remove(raw)
s=lambda b,a,c: 20*np.log10(np.sqrt(((b.L[int(a*SR):int(c*SR)]**2+b.R[int(a*SR):int(c*SR)]**2)/2).mean())+1e-9)
for k,*_ in LN: a,b=AT[k],E(k); q=[round(s(z,a,b),1) for z in(dia,mus,sfx,amb)]; print(k,q,'LOW' if q[0]-max(q[1]-6,q[2],q[3])<10 else '')
