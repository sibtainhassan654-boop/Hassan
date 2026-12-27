import json,os,lipsync; from script import L; H=os.path.dirname(os.path.abspath(__file__))
json.dump({k:lipsync.track(f'{H}/voices/ep/{k}.wav',r) for k,_,_,r,_ in L},open(H+'/voices/ep/lips.json','w')); print('lips ok')
