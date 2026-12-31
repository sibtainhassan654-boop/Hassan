"""Map moves of a town: both places of a leg in view from the first frame, slow drift; and the opening flight from one stop to the whole walk.
python engine/legs.py <episode.json> <out maps.json> <place> <stop where the opening lands> [bearing at the start]"""
import json, math, sys
E = json.load(open(sys.argv[1])); n = len(E['legs']); land = sys.argv[4]; b0 = float(sys.argv[5]) if len(sys.argv) > 5 else -42
M = [dict(id='m_open', dur=2.8, walk=[0, n], walkT=[.16, .84], pins=list(range(n + 1)), fit=dict(box=[110, 720, 970, 1420], pitch=42, bearings=[-20, 20]), cams=[dict(t=0, at='stop' + land, zoom=16.9, pitch=64, bearing=b0), dict(t=1, at='fit', zoom=0, pitch=0, bearing=0)])]
for i, l in enumerate(E['legs'], 1):
    C = l['coords'] + [E['stops'][i - 1]['coord'], E['stops'][i]['coord']]; k = 111320 * math.cos(math.radians(C[0][1])); best = None
    for br in range(-40, 41, 5):  # the direction in which the leg fills the free area best
        r = math.radians(br); P = [((x * k) * math.cos(r) - (y * 111320) * math.sin(r), (x * k) * math.sin(r) + (y * 111320) * math.cos(r)) for x, y in C]
        X, Y = [p[0] for p in P], [p[1] for p in P]; res = max((max(X) - min(X)) / 700, (max(Y) - min(Y)) * .76 / 470)
        if not best or res < best[0]: best = (res, br, (max(X) + min(X)) / 2, (max(Y) + min(Y)) / 2)
    res, br, px, py = best; z = min(16.9, math.log2(50190 / res)); r = math.radians(br); py -= 60 * (50190 / 2 ** z) / .76
    at = [round((px * math.cos(r) + py * math.sin(r)) / k, 6), round((-px * math.sin(r) + py * math.cos(r)) / 111320, 6)]
    M.append(dict(id=f'm_leg{i}', dur=4.3, walk=[i - 1, i], walkT=[.08, .78], pins=list(range(0, i + 1)), focus=i, cams=[dict(t=0, at=at, zoom=round(z - .12, 2), pitch=40, bearing=br - 5), dict(t=1, at=at, zoom=round(z + .02, 2), pitch=44, bearing=br + 5)])); print(i, round(z, 2), br)
json.dump(dict(place=sys.argv[3], shots=M), open(sys.argv[2], 'w'), indent=1)
