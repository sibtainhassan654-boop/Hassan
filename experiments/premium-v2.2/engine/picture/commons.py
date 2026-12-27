"""Pictures from Wikimedia Commons, politely: one request for many files, and only the addresses the API itself gives.
python commons.py find "c:<category>" "k:<search categories>" "s:<search files>"
python commons.py get <raw dir> <list: name|file title>     up to 3840 px, stops for as long as the server asks"""
import os,sys,json,urllib.request,urllib.parse,urllib.error,time
def api(**k):
    k.update(format='json',formatversion=2,maxlag=5)
    for i in range(4):
        try:
            d=json.load(urllib.request.urlopen(urllib.request.Request('https://commons.wikimedia.org/w/api.php',data=urllib.parse.urlencode(k).encode(),headers={'User-Agent':'travel-video-tool/1.0 (offline research script)'}),timeout=30))
            if 'query' in d: return d['query']
        except urllib.error.HTTPError as e: time.sleep(min(20,int(e.headers.get('retry-after') or 5)))
    return {}
def look(a):
    k,q=a.split(':',1)
    r=api(action='query',list='categorymembers',cmtitle='Category:'+q,cmtype='file|subcat',cmlimit=80).get('categorymembers',[]) if k=='c' else api(action='query',list='search',srsearch=q,srnamespace=6 if k=='s' else 14,srlimit=30).get('search',[])
    print('==',a); [print('  ',x['title'][:115]) for x in r]; time.sleep(2)
def get():
    out,lst=sys.argv[2:4]; J=[l.strip().split('|') for l in open(lst) if '|' in l]; J=[j for j in J if not os.path.exists(f'{out}/{j[0]}.jpg')]
    u={}
    for i in range(0,len(J),40):
        for p in api(action='query',titles='|'.join('File:'+j[1] for j in J[i:i+40]),prop='imageinfo',iiprop='url|size',iiurlwidth=3840).get('pages',[]):
            if 'imageinfo' in p: x=p['imageinfo'][0]; u[p['title'][5:]]=(x['thumburl'].split('?')[0],x['width'])
    for n,ti in J:
        if ti not in u: print('no info',ti); continue
        a,w=u[ti]
        if 'upload.' in a:  # smaller than 3840: ask for the next preview size below the original
            for px in (1920,1280,960,500):
                if w>px: x=api(action='query',titles='File:'+ti,prop='imageinfo',iiprop='url',iiurlwidth=px)['pages'][0]['imageinfo'][0]; a=x['thumburl'].split('?')[0]; break
        if 'upload.' in a: print('too small',n,w); continue
        try: b=urllib.request.urlopen(urllib.request.Request(a,headers={'User-Agent':'travel-video-tool/1.0 (offline research script)'}),timeout=90).read(); open(f'{out}/{n}.jpg','wb').write(b); print(n,len(b)//1024,'kB',a.split('/')[-1][:12],flush=True)
        except urllib.error.HTTPError as e: print(n,e.code,e.headers.get('retry-after'),flush=True); time.sleep(min(60,int(e.headers.get('retry-after') or 5)))
        time.sleep(2)
if __name__ == '__main__': get() if sys.argv[1] == 'get' else [look(x) for x in sys.argv[2:]]
