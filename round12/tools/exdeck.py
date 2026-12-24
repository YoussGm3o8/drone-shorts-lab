import sys; from pathlib import Path; sys.path.insert(0, str(Path(__file__).parent)); import export as X, json, shutil
for k, ch in (('plane', ['ARSP.Airspeed=as', 'RCOU.C1=ail', 'RCOU.C2=ele', 'RCOU.C3=thr', 'RCOU.C4=rud']), ('quad', ['RCOU.C1=m1', 'RCOU.C2=m2', 'RCOU.C3=m3', 'RCOU.C4=m4'])):
    X.export(f'deck_{k}', 60, 200, ch, src=f'deck_{k}_old'); shutil.copy(X.R / f'data/deck_{k}.json', X.R / 'data')
