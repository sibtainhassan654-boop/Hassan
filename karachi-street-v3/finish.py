"""python finish.py FRAMES MIX.wav OUT.mp4 : upscale, Roman Urdu subtitles, 1080x1920 30fps H.264 + AAC 48k"""
import sys,os,re,subprocess
from PIL import Image,ImageDraw,ImageFont,ImageFilter
import timeline as Q,script as X; from timeline import AT,D,FPS,N,DUR
FR,WAV,OUT=sys.argv[1:4]; FT='/usr/share/fonts/opentype/inter/InterDisplay-ExtraBold.otf'; FT=FT if os.path.exists(FT) else '/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf'; F=ImageFont.truetype(FT,62); Y=1452
def card(txt):
    im=Image.new('RGBA',(1080,300)); sh=Image.new('RGBA',(1080,300)); d=ImageDraw.Draw(im); s=ImageDraw.Draw(sh); L=txt.split('|'); assert len(L)<=2
    for i,l in enumerate(L):
        parts=[(p.strip('*'),p.startswith('*')) for p in re.findall(r'\*[^*]+\*|[^*]+',l)]; w=sum(d.textlength(p,font=F) for p,_ in parts); assert w<940,(l,w); x=540-w/2; y=150+(i-(len(L)-1)/2)*78
        for p,e in parts: s.text((x,y+5),p,font=F,fill=(0,0,0,235),anchor='lm',stroke_width=9,stroke_fill=(0,0,0,235)); d.text((x,y),p,font=F,fill=(255,214,64) if e else (255,255,255),anchor='lm',stroke_width=4,stroke_fill=(18,16,22)); x+=d.textlength(p,font=F)
    o=sh.filter(ImageFilter.GaussianBlur(9)); o.alpha_composite(im); return o
C={k:card(v[5]) for k,v in X.L.items()}
ff=subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','rgb24','-s','1080x1920','-r',str(FPS),'-i','-','-i',WAV,'-c:v','libx264','-profile:v','high','-crf','17','-preset','medium','-pix_fmt','yuv420p','-color_primaries','bt709','-color_trc','bt709','-colorspace','bt709','-c:a','aac','-b:a','192k','-ar','48000','-movflags','+faststart','-t',f'{N/FPS:.4f}',OUT],stdin=subprocess.PIPE)
miss=0;last=Image.new('RGB',(1080,1920))
for f in range(N):
    try: last=Image.open(f'{FR}/f_{f:04d}.png').convert('RGB').resize((1080,1920),Image.LANCZOS).filter(ImageFilter.UnsharpMask(1.6,45,2))
    except OSError: miss+=1
    im=last.copy(); t=f/FPS
    for k in AT:
        a,b=AT[k]-.03,AT[k]+D[k]+.22; nx=min([AT[j]-.04 for j in AT if AT[j]>AT[k]]+[99]); b=min(b,nx)
        if a<=t<b:
            u=min(1,(t-a)/.10,(b-t)/.08+.001); c=C[k]
            if u<1: c=c.copy(); c.putalpha(c.getchannel('A').point(lambda v:int(v*u)))
            im.paste(c,(0,Y-150),c)
    ff.stdin.write(im.tobytes())
ff.stdin.close(); ff.wait(); print('missing',miss,'exit',ff.returncode)
