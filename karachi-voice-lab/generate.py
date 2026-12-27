"""python generate.py  -> samples/<char>-v1..3.m4a and samples/<char>-emo-<emotion>.m4a (existing files are kept; delete one to redo it)"""
import asyncio,os,ssl,subprocess,edge_tts,sys
from edge_tts import communicate as c
import library as B
if os.environ.get('SSL_CERT_FILE'): c._SSL_CTX=ssl.create_default_context(cafile=os.environ['SSL_CERT_FILE'])
H=os.path.dirname(os.path.abspath(__file__))+'/samples/'; PX=os.environ.get('HTTPS_PROXY')
async def make(name,text,v,e=(0,0,0)):
    out=H+name+'.m4a'
    if os.path.exists(out): return
    b,r,p,z=v; raw=out+'.mp3'
    for n in range(6):
        try: await edge_tts.Communicate(text,b,rate=f'{r+e[0]:+d}%',pitch=f'{p+e[1]:+d}Hz',volume=f'{e[2]:+d}%',proxy=PX).save(raw); break
        except Exception as x:
            if n==5: print('FAILED',name,type(x).__name__); return
            await asyncio.sleep(2+3*n)
    # size changes pitch and vocal-tract colour together, then tempo is restored
    f=f'aresample=48000,asetrate={int(48000*z)},aresample=48000,atempo={1/z:.4f},silenceremove=start_periods=1:start_threshold=-45dB,areverse,silenceremove=start_periods=1:start_threshold=-45dB,areverse,highpass=f=75,acompressor=threshold=0.12:ratio=2.2:attack=8:release=140,loudnorm=I=-16:TP=-1.5:LRA=11'
    q=await asyncio.create_subprocess_exec('ffmpeg','-v','error','-y','-i',raw,'-af',f,'-ar','48000','-ac','1','-c:a','aac','-b:a','96k',out); await q.wait(); os.remove(raw)
async def main():
    J=[(f'{k}-v{i+1}',C[2],v) for k,C in B.CAST.items() for i,v in enumerate(C[4])]
    J+=[(f'{k}-emo-{e}',t,B.CAST[k][4][B.DEFAULT[k]],B.EMO[e]) for k,d in B.EMOTIONS.items() for e,(t,_) in d.items()]
    s=asyncio.Semaphore(4)
    async def w(j):
        async with s: await make(*j)
    await asyncio.gather(*map(w,J)); print(len(J),'wanted',len([x for x in os.listdir(H) if x.endswith('.m4a')]),'present')
asyncio.run(main())
