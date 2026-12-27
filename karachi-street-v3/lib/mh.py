"""MakeHuman (MPFB2) data reader. Only CC0 *data* files are read; no GPL add-on code is imported.
Set MPFB_DATA to <mpfb2 clone>/src/mpfb/data ."""
import os,gzip,json,glob
import numpy as np
DATA=os.environ.get('MPFB_DATA','/home/user/makehumancommunity/mpfb2/src/mpfb/data')
def _conv(a): a=np.asarray(a,float).reshape(-1,3); return np.stack([a[:,0],-a[:,2],a[:,1]],1)*.1   # MH decimetre Y-up -> metre Z-up, facing -Y
_base=None
def base():
    global _base
    if _base is None:
        V=[];F=[];G=[];UV=[];FT=[];g=''
        for l in open(DATA+'/3dobjs/base.obj'):
            p=l.split()
            if not p: continue
            if p[0]=='v': V.append([float(x) for x in p[1:4]])
            elif p[0]=='vt': UV.append([float(x) for x in p[1:3]])
            elif p[0]=='g': g=p[1]
            elif p[0]=='f': F.append([int(q.split('/')[0])-1 for q in p[1:]]); FT.append([int(q.split('/')[1])-1 for q in p[1:]]); G.append(g)
        W=json.load(open(DATA+'/rigs/standard/weights.default.json'))['weights']; R=json.load(open(DATA+'/rigs/standard/rig.default.json')); R=R.get('bones',R)
        _base=dict(V=_conv(V),F=F,FT=FT,UV=np.array(UV),G=np.array(G),W=W,R=R)
    return _base
_t={}
def target(path):
    """path relative to targets/, without extension -> dense (N,3) delta array"""
    if path not in _t:
        d=np.zeros((len(base()['V']),3)); 
        for l in gzip.open(f'{DATA}/targets/{path}.target.gz','rt'):
            p=l.split()
            if len(p)==4 and p[0][0]!='#': d[int(p[0])]=[float(x) for x in p[1:]]
        _t[path]=_conv(d)
    return _t[path]
UNITS=[os.path.basename(p)[:-10] for p in sorted(glob.glob(DATA+'/targets/expression/units/caucasian/*.target.gz'))]
def macro(gender='male',age={'young':1},race={'caucasian':.6,'african':.2,'asian':.2},muscle={'averagemuscle':1},weight={'averageweight':1}):
    d=np.zeros_like(base()['V'])
    for a,wa in age.items():
        for r,wr in race.items(): d+=wa*wr*target(f'macrodetails/{r}-{gender}-{a}')
        for m,wm in muscle.items():
            for w,ww in weight.items(): d+=wa*wm*ww*target(f'macrodetails/universal-{gender}-{a}-{m}-{w}')
    return d
def joint(V,spec):
    if spec['strategy']=='CUBE':
        n=spec['cube_name']; B=base(); idx=B.setdefault('_c',{})
        if n not in idx: idx[n]=sorted({i for f,g in zip(B['F'],B['G']) if g==n for i in f})
        return V[idx[n]].mean(0)
    vi=spec.get('vertex_indices') or [spec['vertex_index']]
    return V[vi].mean(0)
