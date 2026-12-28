"""Writes ASSETS.md and CREDITS.txt from the plan and the notes about each source.
python assets.py <plan.json> <sources.json> <timing.json> <out dir>"""
import json, sys
P, S, T, out = json.load(open(sys.argv[1])), json.load(open(sys.argv[2])), json.load(open(sys.argv[3])), sys.argv[4]
used = {}; sec = {s['id']: s['frames'] / 30 for s in T['shots']}
for s in P['shots']:
    if s['kind'] == 'map': continue
    if s['kind'] == 'clip': used.setdefault('clip:' + s['clip'] if 'clip' in s else 'walk', []).append(s); continue
    for x in [s] + ([dict(s, src=s['board'])] if 'board' in s else []): used.setdefault(x['src'].rsplit('.', 1)[0], []).append(s)
rows, cred, sa = [], [], []
for k, shots in used.items():
    m = S['walk'] if k == 'walk' else S['clips'][k[5:]] if k.startswith('clip:') else S['photos'][k]
    for s in shots:
        at = f"{s['sec']:.0f} s" if k == 'walk' or k.startswith('clip:') else ''
        rows.append(f"| `{s['id']}` | [{m['title']}]({m['page']}) | {m['by']} | [{m['lic']}]({m.get('lurl') or m['page']}) | {m['w']}x{m['h']} | {at} | {m.get('place', S['place'])} |")
    line = f"\"{m['title']}\", {m['by']}, {m['lic']}"; cred.append(line); 'SA' in m['lic'] and sa.append(line)
open(out + '/ASSETS.md', 'w').write(f"""# Media used in this film

Checked on {S['date']}. Every picture shows the named place. Changes to all of them: cropped to 9:16, moved, stabilised and without its sound (video), graded, combined with text and sound.

| Shot | Source | Creator | Licence | Original size | From second | How the place was checked |
|---|---|---|---|---|---|---|
""" + '\n'.join(rows) + '\n\n' + S['other'] + ("\n## Pictures with share-alike licences\n\nThese ask that a work adapted from them is shared under the same licence. Decide before posting whether that is fine for you, or swap them.\n\n" + '\n'.join('- ' + x for x in sa) + '\n' if sa else ''))
open(out + '/CREDITS.txt', 'w').write(S['credits_head'] + '\n' + '\n'.join('- ' + c for c in cred) + '\n' + S['credits_tail'] + '\n')
print(len(rows), 'shots', len(cred), 'sources', len(sa), 'share-alike')
