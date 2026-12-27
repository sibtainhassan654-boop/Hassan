import asyncio,os,ssl,subprocess,sys,edge_tts
from edge_tts import communicate as c
if os.environ.get('SSL_CERT_FILE'): c._SSL_CTX=ssl.create_default_context(cafile=os.environ['SSL_CERT_FILE'])
O=sys.argv[1]; PX=os.environ.get('HTTPS_PROXY')
T='امی، کراچی میں لائٹ نہیں ہے۔ بھائی، موبائل کا چارجر کہاں ہے؟ شام ہو گئی ہے، چائے پی لو۔'
async def main():
    vs=[v['ShortName'] for v in await edge_tts.list_voices(proxy=PX)]
    pick=[v for v in vs if v.startswith('ur-') or 'Multilingual' in v]; print(len(pick),pick)
    async def one(v):
        try: await edge_tts.Communicate(T,v,proxy=PX).save(f'{O}/{v}.mp3')
        except Exception as e: print(v,type(e).__name__)
    for i in range(0,len(pick),5): await asyncio.gather(*map(one,pick[i:i+5]))
asyncio.run(main())
