#!/usr/bin/env python3
"""Record a real bash session (as user pilot) into asciicast v2, typing commands like a person.
Usage: castrec.py script.json out.cast
script: {"cols":96,"rows":26,"cwd":"/home/pilot","steps":[["type","cmd"],["sleep",1.0],["key","\u0003"],["wait",600]]}
'type' types the command, presses Enter and waits for the prompt (unless "nowait").
"""
import os, pty, sys, json, time, select, random, fcntl, termios, struct, re
MARK = b"\x1b]777;P\x07"
spec = json.load(open(sys.argv[1])); out = open(sys.argv[2], "w")
cols, rows = spec.get("cols", 96), spec.get("rows", 26)
rc = "/tmp/rec_bashrc"
open(rc, "w").write(r'''
export PS1='\[\e[1;32m\]pilot@ubuntu\[\e[0m\]:\[\e[1;34m\]\w\[\e[0m\]$ '
PROMPT_COMMAND='printf "\033]777;P\007"'
[ -f ~/.bashrc_tut ] && source ~/.bashrc_tut
cd %s
''' % spec.get("cwd", "/home/pilot"))
os.chmod(rc, 0o644)
env = dict(os.environ, HOME="/home/pilot", USER="pilot", LOGNAME="pilot", TERM="xterm-256color", COLUMNS=str(cols), LINES=str(rows))
for k in list(env):
    if k.startswith(("GH_", "GITHUB_", "AWS_", "CLOUDSDK_AUTH")): env.pop(k)
pid, fd = pty.fork()
if pid == 0:
    os.execvpe("runuser", ["runuser", "-u", "pilot", "--", "bash", "--noprofile", "--rcfile", rc, "-i"], env)
fcntl.ioctl(fd, termios.TIOCSWINSZ, struct.pack("HHHH", rows, cols, 0, 0))
t0 = time.time()
out.write(json.dumps({"version": 2, "width": cols, "height": rows, "timestamp": int(t0)}) + "\n")
buf = b""; events = []
def pump(timeout):
    global buf
    r, _, _ = select.select([fd], [], [], timeout)
    if not r: return b""
    try: d = os.read(fd, 65536)
    except OSError: return None
    t = time.time() - t0
    clean = d.replace(MARK, b"")
    if clean: out.write(json.dumps([round(t, 4), "o", clean.decode("utf-8", "replace")]) + "\n"); out.flush()
    return d
def wait_prompt(limit=36000):
    seen = b""; end = time.time() + limit
    while time.time() < end:
        d = pump(0.5)
        if d is None: return
        seen = seen + d
        if MARK in seen: return
        seen = seen[-16:]
    print("timeout waiting for prompt", file=sys.stderr)
def mark(label):
    out.write(json.dumps([round(time.time() - t0, 4), "m", label]) + "\n")
wait_prompt(30)
def idle(s):
    end = time.time() + s
    while time.time() < end: pump(min(0.1, max(0, end - time.time())))
idle(0.8)
for st in spec["steps"]:
    kind = st[0]
    if kind == "type":
        cmd = st[1]; mark("cmd:" + cmd)
        for ch in cmd:
            os.write(fd, ch.encode()); idle(random.uniform(0.035, 0.075) if ch != " " else 0.09)
        idle(0.35); os.write(fd, b"\r"); mark("enter")
        if "nowait" not in st: wait_prompt(); mark("done"); idle(0.9)
    elif kind == "sleep": idle(st[1])
    elif kind == "key": os.write(fd, st[1].encode()); idle(0.2)
    elif kind == "wait": wait_prompt(st[1]); mark("done")
    elif kind == "mark": mark(st[1])
os.write(fd, b"exit\r"); idle(0.5)
print("recorded", round(time.time() - t0, 1), "s")
