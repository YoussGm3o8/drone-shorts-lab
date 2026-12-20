"""Listen on the SITL SwarmMesh multicast group and record every packet header (+ decoded MAVLink payload type)."""
import socket, struct, sys, time, json
from pymavlink.dialects.v20 import ardupilotmega as mav
out = open(sys.argv[1], 'w'); dur = float(sys.argv[2]) if len(sys.argv) > 2 else 400
s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM, socket.IPPROTO_UDP)
s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
try: s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEPORT, 1)
except Exception: pass
s.bind(('', 57733))
s.setsockopt(socket.IPPROTO_IP, socket.IP_ADD_MEMBERSHIP, struct.pack('4s4s', socket.inet_aton('239.65.83.0'), socket.inet_aton('0.0.0.0')))
s.settimeout(1); m = mav.MAVLink(None); m.robust_parsing = True; t0 = time.time()
while time.time() - t0 < dur:
    try: b, a = s.recvfrom(2048)
    except socket.timeout: continue
    if len(b) < 23 or b[0] != 0xAD: continue
    ver, typ, fl, org, dst, prev, ttl, seq, ot, dl, pl, crc = struct.unpack('<BBBBBBBHQHBB', b[2:23])
    rec = dict(hex=b[:23 + pl].hex() if org == 1 else None, w=time.time(), org=org, prev=prev, ttl=ttl, seq=seq, len=pl, src=a[1])
    try:
        msgs = m.parse_buffer(b[23:23 + pl]) or []
        if msgs:
            x = msgs[0]; rec['msg'] = x.get_type()
            if rec['msg'] == 'GLOBAL_POSITION_INT': rec['lat'] = x.lat; rec['lon'] = x.lon; rec['vx'] = x.vx
    except Exception as e: rec['err'] = str(e)[:40]
    out.write(json.dumps(rec) + '\n')
