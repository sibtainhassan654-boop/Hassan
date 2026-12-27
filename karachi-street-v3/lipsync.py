"""Mouth shapes from the known text + the real audio energy. (Rhubarb was evaluated: its npm build only ships the English recogniser, so Urdu text timing is more accurate here.)"""
import re,wave,json,os,numpy as np,script as X
H=os.path.dirname(os.path.abspath(__file__)); FPS=60
SH={'a':'A','aa':'A','i':'E','ee':'E','e':'E','ai':'E','y':'E','o':'O','u':'U','oo':'U','au':'O','w':'U','m':'M','b':'M','p':'M','f':'F','v':'F','l':'L','n':'L','t':'S','d':'S','s':'S','z':'S','j':'S','c':'S','k':'K','g':'K','h':'K','r':'L','x':'K','q':'K'}
W={'A':1.5,'E':1.25,'O':1.4,'U':1.25,'M':.8,'F':.8,'L':.6,'S':.7,'K':.45}
def shapes(t):
    t=re.sub(r'2%','do',re.sub(r'[*|]',' ',t.lower())); out=[]
    for w in re.findall(r"[a-z]+",t):
        w=w.replace('ph','f').replace('gh','g').replace('kh','k').replace('ch','c').replace('sh','s').replace('th','t').replace('bh','b').replace('dh','d')
        for g in re.findall(r'aa|ee|oo|ai|au|[a-z]',w):
            s=SH.get(g); 
            if s and (not out or out[-1]!=s): out.append(s)
    return out
def track(k):
    with wave.open(f'{H}/voices/{k}.wav') as w: x=np.frombuffer(w.readframes(w.getnframes()),'<i2')/32768; sr=w.getframerate()
    n=int(len(x)/sr*FPS)+1; e=np.array([np.sqrt((x[int(i*sr/FPS):int((i+1.5)*sr/FPS)]**2).mean()) if int(i*sr/FPS)<len(x)-9 else 0 for i in range(n)]); e=np.convolve(np.clip(e/np.percentile(e,90),0,1.15),[.25,.5,.25],'same')
    voiced=e>.12; cum=np.cumsum(voiced); tot=max(1,cum[-1]); sh=shapes(X.L[k][5]); w=np.array([W[s] for s in sh]); edge=np.concatenate([[0],np.cumsum(w)/w.sum()]); keys='AEOUMFLSK'; M=np.zeros((n,len(keys)))
    for i in range(n):
        if voiced[i]: M[i,keys.index(sh[min(len(sh)-1,int(np.searchsorted(edge,cum[i]/tot,'right')-1))])]=1
    ker=np.array([.1,.2,.4,.2,.1]); M=np.stack([np.convolve(M[:,j],ker,'same') for j in range(len(keys))],1); jaw=e*(M[:,0]*1+M[:,1]*.5+M[:,2]*.75+M[:,3]*.38+M[:,6]*.45+M[:,7]*.25+M[:,8]*.45)*.95
    return dict(fps=FPS,jaw=jaw.round(3).tolist(),**{c:M[:,j].round(3).tolist() for j,c in enumerate(keys)})
if __name__=='__main__': json.dump({k:track(k) for k in X.L},open(H+'/voices/lips.json','w')); print('lips ok')
