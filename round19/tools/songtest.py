"""python tools/songtest.py <short>: song level each second without a render. Shot lengths are read from shorts/<short>.js"""
import sys,re,time; sys.path[:0]=['lib10','.']; import importlib.util as u, numpy as np
n=sys.argv[1]; t=0; c={}
for i,d in re.findall(r"\{ id: '(\w+)', d: ([\d.]+)",open(f'shorts/{n}.js').read()): c[i]=t; t+=float(d)
s=u.spec_from_file_location('song',f'music/{n}.py'); m=u.module_from_spec(s); s.loader.exec_module(m); a=np.asarray(m.song(t,c)); print(n,round(t,2),{k:round(v,1) for k,v in c.items()}); print([int(20*np.log10(np.sqrt((a[i:i+48000]**2).mean())+1e-6)) for i in range(0,len(a)-24000,48000)])
