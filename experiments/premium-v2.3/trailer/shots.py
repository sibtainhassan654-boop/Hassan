"""The shot tool of V2.2 for a wide picture (1920x1080). Nothing in V2.2 is changed: its text is read and run with another size.
python trailer/shots.py <shots.json> <raw dir> <out dir> [--only id,id]"""
import os, sys
E = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../premium-v2.2/engine/picture'); sys.path.insert(0, E)
s = open(E + '/shots.py').read(); assert s.count('W, H, FPS = 1080, 1920, 30') == 1 and s.count("s.get('size', [1080, 1920])") == 1
s = s.replace('W, H, FPS = 1080, 1920, 30', 'W, H, FPS = 1920, 1080, 30').replace("s.get('size', [1080, 1920])", "s.get('size', [1920, 1080])")
exec(compile(s, 'wide shots.py', 'exec'), {'__name__': '__main__', '__file__': E + '/shots.py'})
