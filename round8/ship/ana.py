import json, math, sys, bisect
R=sys.argv[1]
L=[json.loads(l) for l in open(f'runs/{R}/log.jsonl')]
v=[d for d in L if d['mavpackettype']=='GLOBAL_POSITION_INT' and d['_src']==1 and d['lat']!=0]
s=[d for d in L if d['mavpackettype']=='GLOBAL_POSITION_INT' and d['_src']==17]
o=(37.625620,-122.332354)
def ne(d): return ((d['lat']*1e-7-o[0])*111320, (d['lon']*1e-7-o[1])*111320*math.cos(math.radians(o[0])))
st=[d['_bt'] for d in s]; vt=[d['_bt'] for d in v]
for t in range(110,260,4):
    i=bisect.bisect(vt,t)-1; j=bisect.bisect(st,t)-1
    a=ne(v[i]); b=ne(s[j]); h=math.radians(s[j]['hdg']/100)
    # ship frame: x fwd, y right
    dx,dy=a[0]-b[0],a[1]-b[1]; fx=dx*math.cos(h)+dy*math.sin(h); fy=-dx*math.sin(h)+dy*math.cos(h)
    print(t,'veh N%.0f E%.0f alt %.1f'%(a[0],a[1],v[i]['relative_alt']/1000),'ship N%.0f E%.0f'%b,'rel fwd %.0f right %.0f dist %.0f'%(fx,fy,math.hypot(dx,dy)))
