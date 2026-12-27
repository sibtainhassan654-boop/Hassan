"""Episode script: single source for dialogue, voices, captions. Whole sentences only, one fixed voice per character."""
VOICES={'bilal':'ur-PK-AsadNeural','shani':'ur-IN-SalmanNeural','chacha':'hi-IN-MadhurNeural','ammi':'ur-PK-UzmaNeural','gul':'ur-IN-GulNeural'}
BASE={'bilal':(4,6),'shani':(6,-10),'chacha':(-14,-16),'ammi':(-6,-4),'gul':(0,0)}   # steady rate %, pitch Hz per character
# key: speaker, spoken text, rate delta, pitch delta, volume dB, roman caption (max 2 lines, *word* = emphasis)
L={
'b1':('bilal','امی، ٹینشن کیوں لیتی ہیں؟ کراچی میں سب سیٹ ہے!',8,8,0,'Ammi, tension kyun leti hain?|Karachi mein *sab set* hai!'),
'c1':('chacha','लो भई, चली गई!',0,0,0,'Lo bhai... *chali gayi!*'),
'b2':('bilal','کچھ نہیں امی، بس تھوڑا سا سسٹم خراب ہے۔',4,2,0,'Kuch nahi Ammi, bas|thora sa *system* kharab hai.'),
's1':('shani','چل بھائی، موبائل نکال!',4,0,2,'Chal bhai, *mobile nikaal!*'),
'b3':('bilal','بھائی دے تو رہا ہوں، غصہ کیوں کر رہے ہو؟',10,16,0,'Bhai de toh raha hoon,|*ghussa* kyun kar rahe ho?'),
's2':('shani','ابے! دو پرسنٹ بیٹری؟ چارجر بھی نکال!',8,14,2,'Abey! *Do percent* battery?|Charger bhi nikaal!'),
'b4':('bilal','بھائی، لائٹ ہوتی تو چارج نہ کر لیتا؟',2,8,0,'Bhai, *light* hoti toh|charge na kar leta?'),
's3':('shani','ہاں، بات تو صحیح ہے۔',-10,-8,-1,'Haan... baat toh *sahi* hai.'),
's4':('shani','تیری امی کا فون ہے۔',-8,-8,-1,'Teri *Ammi* ka phone hai.'),
's5':('shani','میری امی بھی، روز اسی ٹائم فون کرتی تھیں۔',-16,-14,-2,'Meri Ammi bhi roz|isi time phone *karti thin.*'),
'a1':('ammi','بیٹا، کھانا کھا لیا؟',-2,0,0,'Beta, *khana* kha liya?'),
's6':('shani','جی امی۔',-22,-6,-3,'*Ji Ammi...*'),
's7':('shani','یہ لے بھائی، امی کو انتظار نہیں کرواتے۔',-10,-8,-1,'Yeh le bhai, Ammi ko|*intezaar* nahi karwate.'),
's8':('shani','ابے! میری بائیک کدھر گئی؟',12,26,2,'Abey! Meri *bike* kidhar gayi?!'),
'b5':('bilal','بھائی، پہلی بار کراچی آئے ہو؟',-8,-2,0,'Bhai... *pehli baar*|Karachi aaye ho?'),
'b6':('bilal','جی امی، سب سیٹ ہے!',2,8,0,'Ji Ammi... *sab set* hai!')}
# neighbourhood reactions, layered into one crowd
CROWD={'off':[('bilal','اوہو!'),('shani','ارے یار!'),('ammi','اف اللہ!'),('chacha','अरे यार!'),('gul','اوہ ہو!')],'on':[('bilal','آ گئی! آ گئی!'),('shani','آ گئی! آ گئی!'),('ammi','آ گئی!'),('gul','آ گئی! آ گئی!'),('chacha','आ गई! आ गई!')]}
