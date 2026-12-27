"""Stops the film if a number in it has no source. python facts.py <facts.json> <timing.json> <edit.json>"""
import json, re, sys
F, T, E = (json.load(open(f)) for f in sys.argv[1:4]); known = {n for f in F['facts'] for n in f['numbers']}
bad = [f['claim'] for f in F['facts'] if f['status'] not in ('confirmed', 'single source', 'estimate') or not f['sources']]
text = {l['id']: ' '.join(w['w'] for w in l['words']) for l in T['lines']}; text.update({f"title {t['name'] or t['note']}": t.get('note', '') for t in E['titles']}); text['summary'] = ' '.join([r['value'] for r in E['summary']['rows']] + [x['k'] + ' ' + x['v'] for x in E['summary']['entry']]); text['legs'] = ' '.join(f"{l['min']} {l['m']}" for l in E.get('legs', []))
miss = [(k, n) for k, v in text.items() for n in re.findall(r'\d+(?:\.\d+)?', v) if n not in known]
c = {}; [c.__setitem__(f['status'], c.get(f['status'], 0) + 1) for f in F['facts']]
print('facts', c); [print('NOT ALLOWED:', b) for b in bad]; [print('no source for', n, 'in', k) for k, n in miss]
sys.exit(bool(bad or miss))
