"""Episode lines in the owner's chosen voices -> voices/ep/<id>.wav (48 kHz mono) + durations.json. Existing files are kept."""
import asyncio,os,ssl,subprocess,json,wave,sys,edge_tts
from edge_tts import communicate as c
H=os.path.dirname(os.path.abspath(__file__)); sys.path[:0]=[H,H+'/../karachi-voice-lab']
import library as B
from script import L; from spoken import SAY
if os.environ.get('SSL_CERT_FILE'): c._SSL_CTX=ssl.create_default_context(cafile=os.environ['SSL_CERT_FILE'])
O=H+'/voices/ep/'; os.makedirs(O,exist_ok=True); PX=os.environ.get('HTTPS_PROXY')
MOOD=dict(cheer=(6,8),dead=(-6,-6),nervous=(8,10),tough=(0,-6),worry=(2,8),shock=(10,16),tired=(-8,-6),annoyed=(6,4),warm=(-4,2),soft=(-12,-4),calm=(-2,0))
async def one(k,sp,t,mood,sem):
    if os.path.exists(O+k+'.wav'): return
    b,r,p,z=B.CAST[sp][4][B.DEFAULT[sp]]; dr,dp=MOOD[mood]; raw=O+k+'.mp3'
    async with sem:
        for n in range(7):
            try: await edge_tts.Communicate(t,b,rate=f'{r+dr:+d}%',pitch=f'{p+dp:+d}Hz',proxy=PX).save(raw); break
            except Exception as e:
                if n==6: raise
                await asyncio.sleep(2+3*n)
    f=f'aresample=48000,asetrate={int(48000*z)},aresample=48000,atempo={1/z:.4f},silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.02,areverse,silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.05,areverse,highpass=f=75,acompressor=threshold=0.12:ratio=2.2:attack=8:release=140'
    subprocess.run(['ffmpeg','-v','error','-y','-i',raw,'-af',f,'-ar','48000','-ac','1','-c:a','pcm_s16le',O+k+'.wav'],check=True); os.remove(raw)
async def main():
    s=asyncio.Semaphore(4); await asyncio.gather(*[one(k,sp,SAY.get(k,t),m,s) for k,sp,t,_,m in L])
asyncio.run(main()); D={}
for k,*_ in L:
    with wave.open(O+k+'.wav') as w: D[k]=round(w.getnframes()/w.getframerate(),3)
json.dump(D,open(O+'durations.json','w'),indent=1); print(len(D),'lines',round(sum(D.values()),1),'s'); print(D)
