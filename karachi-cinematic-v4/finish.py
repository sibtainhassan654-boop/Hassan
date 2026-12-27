"""python finish.py FRAMES MIX.wav OUT.mp4 : upscale, light grain, Roman Urdu subtitles (max 2 lines, soft colour per character), 1080x1920 30 fps H.264 + AAC"""
import sys,os,subprocess,numpy as np
from PIL import Image,ImageDraw,ImageFont,ImageFilter
from script import L; from timeline import AT,D,CUT,FPS,N,end
FR,WAV,OUT=sys.argv[1:4]; FT='/usr/share/fonts/opentype/inter/InterDisplay-SemiBold.otf'; FT=FT if os.path.exists(FT) else '/usr/share/fonts/opentype/inter/Inter-SemiBold.otf'; F=ImageFont.truetype(FT,58); Y=1470
COL=dict(bilal=(188,238,232),shani=(255,206,196),chacha=(255,240,196),ammi=(236,214,255),note=(255,255,255))
def wrap(t):
    d=ImageDraw.Draw(Image.new('RGB',(8,8))); w=t.split()
    if d.textlength(t,font=F)<=860: return [t]
    c=[(max(d.textlength(' '.join(w[:i]),font=F),d.textlength(' '.join(w[i:]),font=F)),i) for i in range(1,len(w))]; m,i=min(c); assert m<=940,(t,m); return [' '.join(w[:i]),' '.join(w[i:])]
def card(t,c):
    im=Image.new('RGBA',(1080,260)); sh=Image.new('RGBA',(1080,260)); d=ImageDraw.Draw(im); s=ImageDraw.Draw(sh); W=wrap(t)
    for i,l in enumerate(W): y=130+(i-(len(W)-1)/2)*74; s.text((540,y+3),l,font=F,fill=(0,0,0,225),anchor='mm',stroke_width=7,stroke_fill=(0,0,0,225)); d.text((540,y),l,font=F,fill=c,anchor='mm',stroke_width=3,stroke_fill=(16,14,20))
    o=sh.filter(ImageFilter.GaussianBlur(7)); o.alpha_composite(im); return o
C=[(AT[k]-.03,AT[k]+D[k]+.25,card(r,COL[sp])) for k,sp,_,r,_ in L]+[(CUT['BD']+.08,end('BD')-.04,card('"Aaj light nahi jayegi"',COL['note']))]
C.sort(key=lambda x:x[0]); C=[(a,min(b,C[i+1][0]-.01) if i+1<len(C) else b,c) for i,(a,b,c) in enumerate(C)]
ff=subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','rgb24','-s','1080x1920','-r',str(FPS),'-i','-','-i',WAV,'-c:v','libx264','-profile:v','high','-crf','20','-preset','fast','-pix_fmt','yuv420p','-color_primaries','bt709','-color_trc','bt709','-colorspace','bt709','-c:a','aac','-b:a','192k','-ar','48000','-movflags','+faststart','-t',f'{N/FPS:.4f}',OUT],stdin=subprocess.PIPE)
miss=0; last=Image.new('RGB',(1080,1920))
for f in range(N):
    try: last=Image.open(f'{FR}/f_{f:04d}.png').convert('RGB').resize((1080,1920),Image.LANCZOS).filter(ImageFilter.UnsharpMask(1.6,55,2))
    except OSError: miss+=1
    im=last.copy(); t=f/FPS
    for a,b,c in C:
        if a<=t<b:
            u=min(1,(t-a)/.08,(b-t)/.08+.001)
            if u<1: c=c.copy(); c.putalpha(c.getchannel('A').point(lambda v:int(v*u)))
            im.paste(c,(0,Y-130 if t<CUT['KH'] else 1560),c)
    ff.stdin.write(im.tobytes())
ff.stdin.close(); ff.wait(); print('missing',miss,'exit',ff.returncode)
