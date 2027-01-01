"""python when.py shot:t,shot:t  -> the film's seconds"""
import sys,re; exec(open('/dev/null').read()); BT=.5
L=re.findall(r"@F\.shot\((\d+)\*BT,'field'[^)]*\)\s*\ndef (\w+)",open('restart.py').read()); a={}; t=0
for n,k in L: a[k]=t; t+=int(n)*BT
print(','.join(f'{a[x.split(":")[0]]+float(x.split(":")[1]):.2f}' for x in sys.argv[1].split(',')))
