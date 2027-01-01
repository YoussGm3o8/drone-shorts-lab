"""flies many flights at once: sweep.run([(n,seed,tsw,tball,bv,dir,tend),...]) -> list of dicts"""
import subprocess,json,os,sys
from concurrent.futures import ThreadPoolExecutor
from queue import Queue
H=os.path.expanduser('~/fps'); q=Queue()
for i in range(1,6): q.put(i+int(os.environ.get('IB','0')))
def one(a,trk='-',env=None):
    i=q.get()
    try:
        for _ in range(3):
            r=subprocess.run([H+'/fps',str(i),f'{H}/r{i}',*map(str,a),trk],capture_output=True,text=True,env={**os.environ,**(env or {})}).stdout
            try: d=json.loads(r)
            except Exception: d={'why':'sim stopped'}
            if d['why'] not in('sim stopped','did not arm'): break
        return d
    finally: q.put(i)
def run(L,env=None):
    with ThreadPoolExecutor(5) as ex: return list(ex.map(lambda a: one(a,env=env),L))
