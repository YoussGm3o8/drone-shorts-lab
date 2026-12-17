#!/usr/bin/env python3
"""Record a real desktop (Xvfb + openbox) while terminals type commands like a person.
Usage: screenrec.py scene.json out.mp4
scene: {"display":":9", "size":"1920x1080", "fps":30, "steps":[
  ["term", "t1", "100x30+0+0"],            open an xterm called t1 (cols x rows + x + y), runs as user pilot
  ["type", "t1", "gz sim -r shapes.sdf"],  type a command and press Enter, wait for the prompt to come back
  ["type", "t1", "cmd", "nowait"],         type and press Enter, don't wait (for things that keep running)
  ["key", "t1", "ctrl+c"],                 press keys in that terminal
  ["wait", "t1", 600],                     wait for the prompt in t1 (seconds max)
  ["waitfile", "/path/log", "regex", 120], wait until a log file matches
  ["sleep", 3.0],
  ["move", "Gazebo Sim", "1150x1080+0+0"], move/resize a window found by name
  ["mark", "label"]                        write a timestamp to out.mp4.json for the edit
]}
The prompt shows pilot@ubuntu like the terminal recordings. Logs: out.mp4.json has each step's time.
"""
import json, os, re, subprocess, sys, time

spec = json.load(open(sys.argv[1])); out = sys.argv[2]
D = spec.get("display", ":9"); W, H = spec.get("size", "1920x1080").split("x"); FPS = spec.get("fps", 30)
env = dict(os.environ, DISPLAY=D)
for k in list(env):
    if k.startswith(("GH_", "GITHUB_", "AWS_", "CLOUDSDK_AUTH")): env.pop(k)

def sh(cmd, **kw): return subprocess.run(cmd, shell=True, env=env, **kw)
def bg(cmd, log): return subprocess.Popen(cmd, shell=True, env=env, stdout=open(log, "w"), stderr=subprocess.STDOUT)

if sh(f"xdpyinfo -display {D} >/dev/null 2>&1").returncode != 0:
    bg(f"Xvfb {D} -ac -screen 0 {W}x{H}x24 +extension GLX", "/tmp/screenrec_xvfb.log"); time.sleep(2)
    bg("openbox", "/tmp/screenrec_openbox.log"); time.sleep(1)
bg(f"display -window root -size {W}x{H} gradient:'#2b313a'-'#15181c'", "/tmp/screenrec_bgimg.log")

rc = "/tmp/screenrec_bashrc"
open(rc, "w").write(r'''
[ -f ~/.profile ] && source ~/.profile
export PS1='\[\e[1;32m\]pilot@ubuntu\[\e[0m\]:\[\e[1;34m\]\w\[\e[0m\]$ '
PROMPT_COMMAND='date +%s.%N > /tmp/screenrec_prompt_$TERMNAME'
cd ~
clear
''')
os.chmod(rc, 0o644)

rec = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "x11grab", "-video_size", f"{W}x{H}", "-framerate", str(FPS),
                        "-draw_mouse", str(spec.get("mouse", 1)), "-i", D, "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", out],
                       env=env, stdin=subprocess.PIPE)
t0 = time.time(); marks = []
def mark(label): marks.append([round(time.time() - t0, 2), label]); print(f"{marks[-1][0]:8.1f}s {label}", flush=True)

def glide(x, y, steps=18, dur=0.45):
    """move the pointer smoothly so viewers can follow it"""
    try:
        o = subprocess.run(["xdotool", "getmouselocation", "--shell"], env=env, capture_output=True, text=True).stdout
        cx = int(re.search(r"X=(\d+)", o).group(1)); cy = int(re.search(r"Y=(\d+)", o).group(1))
    except Exception: cx, cy = x, y
    for i in range(1, steps + 1):
        f = i / steps; f = f * f * (3 - 2 * f)
        subprocess.run(["xdotool", "mousemove", str(round(cx + (x - cx) * f)), str(round(cy + (y - cy) * f))], env=env)
        time.sleep(dur / steps)
terms = {}
def prompt_time(name):
    try: return float(open(f"/tmp/screenrec_prompt_{name}").read())
    except Exception: return 0.0
def wait_prompt(name, after, limit):
    end = time.time() + limit
    while time.time() < end:
        if prompt_time(name) > after: return True
        time.sleep(0.3)
    print("timeout waiting for prompt in", name, file=sys.stderr); return False
def win_id(pattern, limit=60):
    end = time.time() + limit
    while time.time() < end:
        r = sh(f"xdotool search --onlyvisible --name '{pattern}'", capture_output=True, text=True).stdout.split()
        if r: return r[-1]
        time.sleep(0.5)
    return None

try:
    time.sleep(1.0)
    for st in spec["steps"]:
        k = st[0]
        if k == "term":
            name, geo = st[1], st[2]
            for f in (f"/tmp/screenrec_prompt_{name}", f"/tmp/screenrec_{name}.out"):
                try: os.remove(f)
                except FileNotFoundError: pass
            fs = st[3] if len(st) > 3 else 12
            p = bg(f"runuser -u pilot -- env HOME=/home/pilot USER=pilot TERMNAME={name} DISPLAY={D} "
                   f"xterm -T 'Terminal' -name {name} -geometry {geo} -fa 'DejaVu Sans Mono' -fs {fs} -bg '#300a24' -fg '#eeeeec' "
                   f"-cr '#eeeeec' -bc +sb -l -lf /tmp/screenrec_{name}.out -e bash --rcfile {rc} -i", f"/tmp/screenrec_{name}.log")
            terms[name] = p
            wait_prompt(name, 0, 30)
            terms[name] = None
            for _ in range(40):
                r = sh(f"xdotool search --onlyvisible --classname '{name}' 2>/dev/null", capture_output=True, text=True).stdout.split()
                if r: terms[name] = r[-1]; break
                time.sleep(0.25)
            mark(f"term:{name}")
        elif k == "type":
            name, cmd = st[1], st[2]; wid = terms[name]
            sh(f"xdotool windowactivate --sync {wid}"); time.sleep(0.3)
            before = time.time(); mark(f"cmd:{name}:{cmd}")
            subprocess.run(["xdotool", "type", "--delay", "55", cmd], env=env)
            time.sleep(0.4); sh("xdotool key Return")
            if len(st) < 4 or st[3] != "nowait":
                wait_prompt(name, before, st[3] if len(st) > 3 and isinstance(st[3], (int, float)) else 36000); mark(f"done:{name}")
        elif k == "key":
            sh(f"xdotool windowactivate --sync {terms[st[1]]}"); sh(f"xdotool key {st[2]}"); mark(f"key:{st[1]}:{st[2]}")
        elif k == "wait":
            wait_prompt(st[1], time.time() - 0.5, st[2]); mark(f"done:{st[1]}")
        elif k == "waitfile":
            end = time.time() + st[3]
            while time.time() < end:
                try:
                    if re.search(st[2], open(st[1], errors="replace").read()): break
                except FileNotFoundError: pass
                time.sleep(0.5)
            mark(f"seen:{st[2]}")
        elif k == "sleep": time.sleep(st[1])
        elif k == "move":
            wid = win_id(st[1])
            if wid:
                g = re.match(r"(\d+)x(\d+)\+(\d+)\+(\d+)", st[2]).groups()
                sh(f"xdotool windowsize {wid} {g[0]} {g[1]} windowmove {wid} {g[2]} {g[3]}")
            mark(f"move:{st[1]}")
        elif k == "shell":            # run a helper as root, off screen (never something the viewer should see typed)
            sh(st[1]); mark(f"shell:{st[1][:40]}")
        elif k == "mark": mark(st[1])
        elif k == "shot": sh(f"import -window root {st[1]}"); mark(f"shot:{st[1]}")
        elif k == "click":            # ["click", x, y, button(1/3)] real pointer move + click, visible in the recording
            glide(st[1], st[2]); time.sleep(0.35); (sh(f"xdotool click {st[3]}") if (len(st) < 4 or st[3]) else None) if len(st) < 4 else (sh(f"xdotool click {st[3]}") if st[3] else None); mark(f"click:{st[1]},{st[2]}")
        elif k == "keys":             # ["keys", "text"] type into whatever has focus (a GUI dialog)
            subprocess.run(["xdotool", "type", "--delay", "70", st[1]], env=env); mark(f"keys:{st[1]}")
        elif k == "rawkey": sh(f"xdotool key {st[1]}" if not st[1].startswith("--repeat") else f"xdotool click {st[1]}"); mark(f"rawkey:{st[1]}")
finally:
    time.sleep(1.0)
    rec.stdin.write(b"q"); rec.stdin.flush(); rec.wait(30)
    json.dump({"marks": marks, "duration": round(time.time() - t0, 2)}, open(out + ".json", "w"), indent=1)
