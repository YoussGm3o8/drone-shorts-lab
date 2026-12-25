"""python tools/reaud.py <short>: put new sound on an existing out/<short>.mp4, picture copied as is (seconds, not an hour)"""
import os; K=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))+'/'
import sys,re,os
n=sys.argv[1]; src=open(K+'tools/finish.py').read().replace('__file__',repr(K+'tools/finish.py'))
o=K+f'out/{n}.mp4'; os.rename(o,f'/tmp/{n}_old.mp4')
src=re.sub(r"'-framerate', str\(m\['fps'\]\), '-i', str\(frames / '%05d.jpg'\)",f"'-i', '/tmp/{n}_old.mp4'",src)
src=re.sub(r"'-c:v', 'libx264'.*?('-c:a')",r"'-map','0:v','-map','1:a','-c:v','copy', \1",src)
sys.argv=['x',n,'/tmp',K+f'out/{n}.json',o]; exec(src)
