"""background voices only (kids, vendor); kept far and low in the mix"""
import asyncio,os,ssl,subprocess,edge_tts; from edge_tts import communicate as c
V=os.path.dirname(os.path.abspath(__file__))+'/voices/'; c._SSL_CTX=ssl.create_default_context(cafile=os.environ['SSL_CERT_FILE']) if os.environ.get('SSL_CERT_FILE') else c._SSL_CTX
J={'bg_kid1':('ur-IN-GulNeural','آؤٹ ہے! آؤٹ ہے!',18,45),'bg_kid2':('ur-PK-UzmaNeural','نہیں یار، نو بال تھی!',20,50),'bg_vendor':('hi-IN-MadhurNeural','ताज़ा फ्रूट ले लो! आम ले लो!',-12,20),'bg_kid3':('ur-IN-GulNeural','بھاگو! شیشہ ٹوٹ گیا!',22,45),'bg_oye':('ur-IN-SalmanNeural','اوئے! رک! میری بائیک!',20,40)}
async def m():
    for k,(v,t,r,p) in J.items(): await edge_tts.Communicate(t,v,rate=f'{r:+d}%',pitch=f'{p:+d}Hz',proxy=os.environ.get('HTTPS_PROXY')).save(V+k+'.mp3')
asyncio.run(m())
for k in J: subprocess.run(['ffmpeg','-y','-loglevel','error','-i',V+k+'.mp3','-af','silenceremove=start_periods=1:start_threshold=-45dB','-ac','1','-ar','48000',V+k+'.wav'],check=True); os.remove(V+k+'.mp3')
