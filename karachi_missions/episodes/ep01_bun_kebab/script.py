"""Episode 1 - "Bun Kebab Heist"

Chacha Jani gets a mission from Begum: bring Burns Road bun kebab in 30
seconds. He spit-takes his chai, sprints through traffic, pulls off a
slow-mo pothole jump... straight into an open gutter, finally reaches the
last bun kebab - and a stray cat steals it. Mission fail.

This file is the single source of truth for timing (30 fps frames).
scene.py (Blender), audio mixing and the HUD/subtitle compositor all read it.
"""

TITLE = 'Bun Kebab Heist'
EPISODE = 1
FPS = 30
FRAMES = 810           # 27 s
SERIES = 'KARACHI MISSIONS'
TAGLINE = 'Desi Adventures'

# Dialogue: id, speaker, start frame, Urdu (fed to the TTS), Roman Urdu subtitle.
LINES = [
    ('l1', 'chacha', 16, 'ابے بھائی! بیگم کا آرڈر ہے۔ بھاگو!', 'Abay bhai! Begum ka order hai... BHAAGO!'),
    ('l2', 'chacha', 96, 'استاد، سائیڈ دو! مشن چل رہا ہے!', 'Ustaad, side do! Mission chal raha hai!'),
    ('l3', 'conductor', 160, 'صدر صدر صدر! آجاؤ جانی، جگہ ہے!', 'Saddar Saddar Saddar! Aa jao jani, jagah hai!'),
    ('l4', 'chacha', 298, 'ایک گٹر سے بچا، دوسرے میں گر گیا!', 'Aik gutter se bacha... doosre mein gir gaya!'),
    ('l5', 'vendor', 366, 'جانی، آخری بن کباب بچا ہے!', 'Jani, aakhri bun kebab bacha hai!'),
    ('l6', 'chacha', 438, 'لاؤ لاؤ! یہ لو سو روپے!', 'Lao lao! Yeh lo sau rupay!'),
    ('l7', 'chacha', 512, 'بلی بھائی، سین کیا ہے؟', 'Billi bhai... scene kya hai?!'),
    ('l8', 'chacha', 688, 'کراچی میں بلی بھی استاد ہے!', 'Karachi mein billi bhi USTAAD hai!'),
]

# Non-voice captions (sound captions / translations)
CAPTIONS = [
    (566, 640, 'billi', 'Meow.  (Tarjuma: "Pehle aao, pehle pao.")'),
]

SPEAKER_NAMES = {'chacha': 'Chacha Jani', 'vendor': 'Bun Kebab Wala', 'conductor': 'Conductor', 'billi': 'Billi'}

# Sound effects: (name, frame, gain, pan)
SFX = [
    ('mission_start', 4, 0.9, 0),
    ('scratch', 12, 0.5, 0),
    ('splash', 13, 0.35, 0),        # chai spit-take
    ('cup_crash', 34, 0.8, 0.2),
    ('whoosh', 60, 0.7, 0),
    ('bus_horn', 118, 0.9, -0.4),
    ('bike', 120, 0.6, 0.5),
    ('rickshaw', 170, 0.5, -0.6),
    ('whoosh', 204, 0.6, 0),
    ('whoosh', 216, 0.8, 0),
    ('bonus', 248, 0.8, 0),
    ('boing', 280, 0.7, 0),
    ('splash', 286, 1.0, 0),
    ('thud', 288, 0.7, 0),
    ('whoosh', 334, 0.8, 0),
    ('coin', 452, 0.6, 0),
    ('whoosh', 472, 0.5, 0.3),
    ('meow', 474, 0.6, 0.3),
    ('dun_dun_dun', 488, 1.0, 0),
    ('scratch', 506, 0.6, 0),
    ('meow', 566, 1.0, 0),
    ('whoosh', 600, 0.6, 0),
    ('thud', 642, 0.9, 0),
    ('boing', 644, 0.8, 0),
    ('mission_fail', 668, 1.0, 0),
    ('meow', 770, 0.7, 0.4),
]

# Music on/off ranges (frames) - silence for comedic beats
MUSIC = [(60, 214, 0.45), (290, 480, 0.35), (600, 664, 0.4)]

# HUD timeline -----------------------------------------------------------------
TIMER_START = 8        # 30-second mission clock starts
TIMER_SECONDS = 30
HEALTH = [(0, 100), (287, 100), (292, 40)]
MONEY = [(0, 100), (486, 0)]
BEGUM_STARS = [(0, 1), (288, 2), (488, 3), (668, 5)]

BANNERS = [
    # (start, end, kind, line1, line2)
    (4, 56, 'mission', 'NAYA MISSION', 'Begum ke liye Burns Road se BUN KEBAB lao!'),
    (62, 200, 'objective', '', 'Bun kebab tak pohncho  (30 sec)'),
    (222, 276, 'slowmo', 'SLOW-MO', ''),
    (248, 284, 'bonus', 'STUNT BONUS!', 'Pothole Jump  +100 Respect'),
    (290, 334, 'oops', 'OOPS!', 'Gutter khula tha  -60 Health'),
    (336, 380, 'location', 'BURNS ROAD', 'Saddar, Karachi'),
    (488, 530, 'alert', 'BUN KEBAB CHORI HO GAYA!', ''),
    (670, 762, 'fail', 'MISSION FAIL!', 'Bun kebab billi le gayi.'),
    (762, 810, 'endcard', '', ''),
]
SLOWMO = (216, 276)
FREEZE_DESAT = (668, 810)
FLASH = [(286, 6), (486, 4)]   # (frame, length) white flashes
