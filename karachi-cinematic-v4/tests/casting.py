"""Casting reel: each role's key lines by several voices. Labels are in docs/CASTING.md."""
import asyncio,os,ssl,subprocess,sys,edge_tts
sys.path.insert(0,os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from script import L
from edge_tts import communicate as c
if os.environ.get('SSL_CERT_FILE'): c._SSL_CTX=ssl.create_default_context(cafile=os.environ['SSL_CERT_FILE'])
O=sys.argv[1]; OUT=sys.argv[2]; PX=os.environ.get('HTTPS_PROXY'); D={k:t for k,_,t,_,_ in L}
B='en-US-BrianMultilingualNeural'; A='en-US-AndrewMultilingualNeural'; W='en-AU-WilliamMultilingualNeural'; AS='ur-PK-AsadNeural'; SA='ur-IN-SalmanNeural'; E='en-US-EmmaMultilingualNeural'; U='ur-PK-UzmaNeural'
R={'bilal':(['b1','b6','b9'],[(B,4,4),(AS,4,6),(W,2,4)]),'shani':(['s1','s2','s10'],[(A,2,-14),(W,2,-16),(SA,4,-10)]),'chacha':(['c1','c4','c9'],[(AS,-16,-22),(B,-14,-24),(A,-14,-26)]),'ammi':(['a2','a3'],[(U,-4,-4),(E,-4,-6)])}
async def main():
    J=[]
    for r,(ks,vs) in R.items():
        for i,(v,rt,p) in enumerate(vs):
            for k in ks: J.append((f'{O}/{r}{i+1}_{k}.mp3',((D[k],v),dict(rate=f'{rt:+d}%',pitch=f'{p:+d}Hz',proxy=PX))))
    async def one(f,a):
        for n in range(5):
            try: return await edge_tts.Communicate(*a[0],**a[1]).save(f)
            except Exception as e:
                if n==4: print('FAILED',f,type(e).__name__); raise
                await asyncio.sleep(2+3*n)
    for i in range(0,len(J),3): await asyncio.gather(*[one(f,a) for f,a in J[i:i+3]])
if '--mix' not in sys.argv: asyncio.run(main())
for r,(ks,vs) in R.items():
    for i in range(len(vs)):
        fs=[f'{O}/{r}{i+1}_{k}.mp3' for k in ks]; a=[]
        for f in fs: a+=['-i',f]
        fl=''.join(f'[{j}:a]aresample=48000,silenceremove=start_periods=1:start_threshold=-45dB,apad=pad_dur=0.35[x{j}];' for j in range(len(fs)))+''.join(f'[x{j}]' for j in range(len(fs)))+f'concat=n={len(fs)}:v=0:a=1,loudnorm=I=-16:TP=-1.5[o]'
        subprocess.run(['ffmpeg','-v','error','-y',*a,'-filter_complex',fl,'-map','[o]','-ar','48000','-ac','1','-c:a','aac','-b:a','160k',f'{OUT}/{r}-{i+1}.m4a'],check=True)
