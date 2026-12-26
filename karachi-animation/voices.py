"""Make the Urdu dub with edge-tts (free online voices). Usage: python voices.py"""
import asyncio,os,ssl,json,subprocess,wave
import numpy as np, edge_tts
from edge_tts import communicate as c
HERE=os.path.dirname(os.path.abspath(__file__)); V=os.path.join(HERE,'voices')
if os.environ.get('SSL_CERT_FILE'): c._SSL_CTX=ssl.create_default_context(cafile=os.environ['SSL_CERT_FILE'])
ASAD,SALMAN='ur-PK-AsadNeural','ur-IN-SalmanNeural'
L={ # voice, rate, pitch, text
'h1':(ASAD,'+8%','+18Hz','ہاں امی! میں ٹھیک ہوں۔ کراچی میں سب سیٹ ہے!'),
'h2':(ASAD,'+12%','+28Hz','ابے یار! ابھی تو آئی تھی!'),
'u1':(ASAD,'-12%','-28Hz','بیٹا، یہ کراچی ہے!'),
't1':(SALMAN,'+18%','-12Hz','فون نکال! جلدی!'),
'h3':(ASAD,'-20%','-4Hz','اُس میں... امی کی تصویریں تھیں۔'),
't2':(SALMAN,'+14%','+12Hz','بھائی! صرف دو پرسنٹ بیٹری؟ چارجر بھی دو!'),
'h4':(ASAD,'+10%','+26Hz','لائٹ ہی نہیں ہے، بھائی!'),
't3':(SALMAN,'-14%','-12Hz','یار... امی کا فون آ رہا ہے۔'),
't4':(SALMAN,'-20%','-16Hz','میری امی بھی، روز ایسے ہی کال کرتی تھیں۔'),
't5':(SALMAN,'-10%','-12Hz','یہ لو بھائی۔ امی سے بات کرو۔'),
'h5':(ASAD,'-14%','+4Hz','شکریہ، بھائی۔'),
't6':(SALMAN,'+16%','+30Hz','میری بائیک کہاں گئی؟!'),
'h6':(ASAD,'+0%','+14Hz','یہ کراچی ہے، بھائی!')}
async def one(k):
    v,r,p,t=L[k]; await edge_tts.Communicate(t,v,rate=r,pitch=p,proxy=os.environ.get('HTTPS_PROXY')).save(f'{V}/{k}.mp3')
async def main():
    for k in L: await one(k)
asyncio.run(main()); dur={}
for k in L:
    f=f'{V}/{k}'
    subprocess.run(['ffmpeg','-y','-loglevel','error','-i',f+'.mp3','-af','silenceremove=start_periods=1:start_threshold=-45dB,areverse,silenceremove=start_periods=1:start_threshold=-45dB,areverse','-ac','1','-ar','24000','-c:a','pcm_s16le',f+'.wav'],check=True); os.remove(f+'.mp3')
    with wave.open(f+'.wav') as w: x=np.frombuffer(w.readframes(w.getnframes()),'<i2')/32768
    dur[k]=round(len(x)/24000,3); e=np.array([np.sqrt((x[i:i+800]**2).mean()) for i in range(0,len(x),800)]); e=np.clip(e/np.percentile(e,95),0,1)
    open(f+'.env','w').write(' '.join(f'{q:.2f}' for q in e))
json.dump(dur,open(f'{V}/durations.json','w'),indent=1); print(dur)
