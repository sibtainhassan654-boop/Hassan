"""Self-contained listening page: awaaz-chunein.html"""
import base64,os,html,library as B
H=os.path.dirname(os.path.abspath(__file__)); e=html.escape
def au(n):
    f=f'{H}/samples/{n}.m4a'
    return f'<audio controls preload="none" src="data:audio/mp4;base64,{base64.b64encode(open(f,"rb").read()).decode()}"></audio>' if os.path.exists(f) else '<em>sample nahi bana</em>'
EN={'normal':'Normal','ghussa':'Ghussa','taana':'Taana','confusion':'Confusion','dar':'Dar','mayoosi':'Mayoosi','josh':'Josh','deadpan':'Deadpan'}
b=''
for k,(n,per,_,ro,vs) in B.CAST.items():
    b+=f'<section><h2>{e(n)}</h2><p class="per">{e(per)}</p><p class="line">{e(ro)}</p>'
    for i in range(3): b+=f'<div class="v"><label><input type="radio" name="{k}" value="{i+1}" data-n="{e(n)}"> Awaaz {i+1}</label>{au(f"{k}-v{i+1}")}</div>'
    if k in B.EMOTIONS:
        b+='<details><summary>8 jazbaat sunein (Awaaz 1 mein)</summary>'+''.join(f'<div class="em"><p><b>{EN[m]}</b> {e(r)}</p>{au(f"{k}-emo-{m}")}</div>' for m,(_,r) in B.EMOTIONS[k].items())+'</details>'
    b+='</section>'
page='''<!DOCTYPE html><html lang="ur-Latn"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Awaaz chunein</title><style>
:root{--bg:#f6f4ee;--fg:#1d2524;--mut:#5b6663;--card:#fff;--line:#d9d6cc;--ac:#0b6e63;color-scheme:light dark}@media(prefers-color-scheme:dark){:root{--bg:#141a19;--fg:#ecefec;--mut:#a3afab;--card:#1d2524;--line:#33403d;--ac:#5cc9ba}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--fg);font:16px/1.5 system-ui,sans-serif;padding:20px 16px 150px}main{max-width:680px;margin:auto}h1{font-size:1.6rem;margin:0 0 6px}h2{font-size:1.2rem;margin:0}section{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:16px;margin:14px 0}.per{color:var(--mut);margin:2px 0 8px}.line{margin:0 0 12px}.v,.em{border-top:1px solid var(--line);padding:10px 0}.v label{display:flex;gap:8px;align-items:center;min-height:44px;font-weight:600}input{width:20px;height:20px;accent-color:var(--ac)}audio{width:100%;display:block}summary{cursor:pointer;padding:12px 0;color:var(--ac);font-weight:600}.em p{margin:0 0 6px}
footer{position:fixed;inset:auto 0 0 0;background:var(--card);border-top:1px solid var(--line);padding:10px 16px calc(10px + env(safe-area-inset-bottom))}footer div{max-width:680px;margin:auto}textarea{width:100%;height:46px;font:14px/1.4 system-ui;background:var(--bg);color:var(--fg);border:1px solid var(--line);border-radius:6px;padding:6px;resize:none}</style></head><body><main><h1>Har kirdaar ki awaaz chunein</h1><p>Teeno awaazein sunein, pasand wali par nishan lagayein. Neeche likha hua jawab copy kar ke chat mein bhej dein.</p>'''+b+'''</main><footer><div><label for="o">Aap ka jawab</label><textarea id="o" readonly>Abhi kuch nahi chuna</textarea></div></footer><script>
const A=[...document.querySelectorAll('audio')];A.forEach(a=>a.addEventListener('play',()=>A.forEach(x=>x!==a&&x.pause())));document.addEventListener('change',()=>{o.value=[...document.querySelectorAll('input:checked')].map(i=>i.dataset.n+' '+i.value).join(', ')});o.addEventListener('focus',()=>o.select());</script></body></html>'''
open(H+'/awaaz-chunein.html','w').write(page); print(round(len(page)/1e6,1),'MB')
