"""Build each character's skin from CC0 MakeHuman community photo skins. usage: make_skins.py <folder with unzipped packs 'sys' and '2'>
No real person's photograph is used; every face is a blend of CC0 textures, retinted, on its own head shape."""
import sys,glob,os,numpy as np
from PIL import Image,ImageFilter
S=sys.argv[1]+'/'; D=os.path.dirname(os.path.abspath(__file__))+'/skins/'
SRC=dict(old_euras='2/skins/onlytheghosts_old_eurasian_male/*diffuse.png',old_cauc='sys/skins/old_caucasian_male/*.png',old_asian='sys/skins/old_asian_male/*.png',mid_cauc='sys/skins/middleage_caucasian_male/*.png',mid_asian='sys/skins/middleage_asian_male/*.png',y_asian='sys/skins/young_asian_male/*.png',y_cauc2='sys/skins/young_caucasian_male2/*.png',jart_mid='2/skins/jartur69_middleage*/*.png',jart_old='2/skins/jartur69_old*/*.png')
def ld(k): return np.asarray(Image.open(glob.glob(S+SRC[k])[0]).convert('RGB').resize((2048,2048)),float)/255
bl=lambda a,r: np.asarray(Image.fromarray((np.clip(a,0,1)*255).astype('uint8')).filter(ImageFilter.GaussianBlur(r)),float)/255
def beardmask(a,b,r=10):
    m=bl(np.clip((b.mean(2)-a.mean(2)-.06)/.18,0,1),r); y=np.arange(2048)/2048; x=np.arange(2048)/2048; m*=(x>.80)[None,:]; return np.clip(m*1.5,0,1)[:,:,None]
def tone(a,rgb,g=1.12,sat=1.0):
    l=a.mean(2,keepdims=True); a=l+(a-l)*sat; a=a+1.1*(a-bl(a,6))+.5*(a-bl(a,1.5)); return np.clip(a,0,1)**g*np.array(rgb)
def save(n,a): Image.fromarray((np.clip(a,0,1)*255).astype('uint8')).save(D+n+'.jpg',quality=93); print(n)
os.makedirs(D,exist_ok=True)
oc,oe,jo=ld('old_cauc'),ld('old_euras'),ld('jart_old')
m=beardmask(jo,oc); base=.6*oc+.4*oe; hair=bl(np.random.default_rng(3).random((2048,2048)),1.2); hair=(.62+.75*(hair-.5))[:,:,None]*np.array([1,.98,.94]); a=tone(base,(.80,.70,.62),1.12,.72); save('chacha',a*(1-m*.72)+hair*m*.72)
save('bilal',tone(.7*ld('y_asian')+.3*ld('y_cauc2'),(.80,.68,.59),1.2,.75))
save('shani',tone(ld('jart_mid'),(.72,.60,.52),1.3,.85))
save('chotu',tone(ld('y_cauc2'),(.72,.58,.49),1.25,.8))
