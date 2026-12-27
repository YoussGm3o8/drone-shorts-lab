"""python tools/comp.py <short>: music, hum, effects and mix level every 2 s, in dB, without encoding (needs out/<short>.json)"""
import os; K=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))+'/'
import re,sys
sys.path.insert(0,K+'tools'); name=sys.argv[1]
src=open(K+'tools/finish.py').read().split('an = subprocess')[0].replace('__file__',repr(K+'tools/finish.py')).replace("sf.write(w, mix * .9, SR)","")
src=src.replace("fx = np.zeros((n, 2)); duck","fx = np.zeros((n, 2)); MU=mus.copy(); duck").replace("if m.get('hum'):","FX=fx.copy()\nif m.get('hum'):")
sys.argv=['finish.py',name,K+f'out/{name}',K+f'out/{name}.json','/tmp/x.mp4']
exec(src)
HU=fx-FX; db=lambda a:[int(round(20*np.log10(np.sqrt((a[i:i+2*SR]**2).mean())+1e-6))) for i in range(0,n-SR,2*SR)]
print(name,'music',db(MU));print(' hum ',db(HU));print(' fx  ',db(FX));print(' mix ',db(mix))
