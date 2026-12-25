"""Find local songs in the app and look at each screen."""
import subprocess, time, glob, re, wave, struct, math, os
OUT = "out"; P = "echo.music.iad1tya"; N = [0]; TAG = ["x"]; LOG = open("out/result.txt", "w")
def say(*a): print(*a); print(*a, file=LOG, flush=True)
def adb(*a, t=60):
    try: return subprocess.run(["adb", *a], capture_output=True, timeout=t)
    except subprocess.TimeoutExpired: return None
def sh(c, t=60):
    r = adb("shell", c, t=t); return r.stdout.decode(errors="ignore") + r.stderr.decode(errors="ignore") if r else "timeout"
def look(name):
    N[0] += 1; n = f"{TAG[0]}-{N[0]:02d}-{name}"
    r = adb("exec-out", "screencap", "-p")
    if r: open(f"{OUT}/{n}.png", "wb").write(r.stdout)
    sh("rm -f /sdcard/u.xml"); sh("uiautomator dump /sdcard/u.xml", 40)
    x = sh("cat /sdcard/u.xml"); open(f"{OUT}/{n}.xml", "w").write(x)
    return [dict(re.findall(r'([\w-]+)="([^"]*)"', m)) for m in re.findall(r"<node [^>]*>", x)]
def tap(nodes, *want, long=False, nth=0):
    for w in want:
        hits = [n for n in nodes if w.lower() in (n.get("text", "").lower(), n.get("content-desc", "").lower())]
        if len(hits) > nth:
            a, b, c, d = map(int, re.findall(r"\d+", hits[nth]["bounds"])); x, y = (a + c) // 2, (b + d) // 2
            sh(f"input swipe {x} {y} {x} {y} 900" if long else f"input tap {x} {y}"); say("tap", w, x, y); time.sleep(3); return True
    raise RuntimeError(f"not found: {want}")
def songs():
    for k, name in enumerate(("Alpha", "Bravo", "Charlie")):
        with wave.open(f"{name}.wav", "wb") as w:
            w.setnchannels(1); w.setsampwidth(2); w.setframerate(8000)
            w.writeframes(b"".join(struct.pack("<h", int(3000 * math.sin(i * (330 + 110 * k) * 6.28318 / 8000))) for i in range(8000 * 240)))
        adb("push", f"{name}.wav", f"/sdcard/Music/{name}.wav", t=120)

def texts(nodes): return [n.get("text") for n in nodes if n.get("text")]
def wait_tap(*want):
    for _ in range(10):
        n = look(want[0].replace(" ", "-").lower())
        try: return tap(n, *want)
        except RuntimeError: time.sleep(4)
    raise RuntimeError(f"never appeared: {want}")
def crashes():
    return [l for l in sh("logcat -d").splitlines() if "was already used" in l or "FATAL EXCEPTION" in l]
def hold_swipe(x1, x2, y, name):
    """Drag, stop half way for a picture, then finish."""
    sh(f"input motionevent DOWN {x1} {y}"); mid = (x1 + x2) // 2
    for k in range(1, 9): sh(f"input motionevent MOVE {x1 + (mid - x1) * k // 8} {y}")
    r = adb("exec-out", "screencap", "-p"); open(f"{OUT}/{TAG[0]}-half-{name}.png", "wb").write(r.stdout)
    for k in range(1, 7): sh(f"input motionevent MOVE {mid + (x2 - mid) * k // 6} {y}")
    sh(f"input motionevent UP {x2} {y}"); time.sleep(3)
def state(what):
    pid = sh(f"pidof {PKG[0]}").strip(); c = crashes()
    say(TAG[0], what, "| running:", bool(pid), "| same process:", pid == PID[0], "| crash lines:", c[:2])
PKG = [""]; PID = [""]
def run(tag, apk, pkg):
    TAG[0] = tag; N[0] = 0; PKG[0] = pkg
    r = adb("install", "-g", apk, t=300); say(tag, "install", r.stdout[-60:], r.stderr[-200:]); adb("logcat", "-c")
    sh(f"monkey -p {pkg} -c android.intent.category.LAUNCHER 1"); time.sleep(40)
    for _ in range(12):
        n = look("start"); t = " ".join(texts(n))
        if "responding" in t: tap(n, "Wait"); continue
        if "Continue" in texts(n): tap(n, "Continue"); break
        if n: sh("input swipe 540 1900 540 600 300")
        time.sleep(5)
    wait_tap("Library"); wait_tap("Local"); wait_tap("Scan device"); time.sleep(6)
    wait_tap("Alpha"); time.sleep(4)
    n = look("playing"); row = [m for m in n if m.get("text") == "Alpha"][0]; ry = int(re.findall(r"\d+", row["bounds"])[1]) + 45
    sh(f"input tap 932 {ry}"); time.sleep(3); wait_tap("Play next"); time.sleep(2)
    n = look("queued")
    if "Local" not in texts(n): say("screen texts", texts(n))
    PID[0] = sh(f"pidof {pkg}").strip()
    rec = subprocess.Popen(["adb", "shell", "screenrecord --bit-rate 3000000 --size 540x1200 --time-limit 100 /sdcard/v.mp4"]); time.sleep(2)
    h = [m for m in n if m.get("text") == "Alpha"]
    b = list(map(int, re.findall(r"\d+", h[-1]["bounds"]))) if h else [0, 2200, 1080, 2300]
    say("mini player at", b); y = (b[1] + b[3]) // 2
    sh(f"input swipe 540 {y} 540 500 500"); time.sleep(4); n = look("player"); say("player texts", texts(n))
    hold_swipe(950, 130, 900, "repeat"); state("after swiping between the two copies"); look("after-swipe-1")
    if sh(f"pidof {pkg}").strip() == PID[0]:
        for k, (a, c) in enumerate(((130, 950), (950, 130), (950, 130), (130, 950))):
            hold_swipe(a, c, 900, f"more{k}"); state(f"extra swipe {k}")
            say("  song shown", [t for t in texts(look(f"more{k}")) if t in ("Alpha", "Bravo", "Charlie")])
        for q in range(6): sh("input swipe 950 900 130 900 1200"); time.sleep(1); sh("input swipe 130 900 950 900 1200"); time.sleep(1)
        state("after 12 more slow swipes"); look("end")
    sh("pkill -INT screenrecord"); time.sleep(4); adb("pull", "/sdcard/v.mp4", f"{OUT}/{tag}.mp4")
    open(f"{OUT}/{tag}-logcat.txt", "w").write(sh("logcat -d -v time *:E")[-200000:]); sh(f"am force-stop {pkg}")
sh("settings put global hide_error_dialogs 1")
songs()
for _ in range(20):
    for f in ("Alpha", "Bravo", "Charlie"):
        sh(f"content call --uri content://media --method scan_file --arg /storage/emulated/0/Music/{f}.wav")
        sh(f"am broadcast -a android.intent.action.MEDIA_SCANNER_SCAN_FILE -d file:///storage/emulated/0/Music/{f}.wav")
    time.sleep(3); say(sh("ls -la /sdcard/Music").strip())
    q = sh("content query --uri content://media/external/audio/media --projection title")
    if all(x in q for x in ("Alpha", "Bravo", "Charlie")): break
say("indexed songs:", q.strip())
for tag, pkg in (("before", "echo.music.iad1tya"), ("after", "echo.music.iad1tya.debug")):
    f = glob.glob(f"apks/{tag}/*.apk")
    try: run(tag, f[0], pkg) if f else say("no apk", tag)
    except Exception as e: say("script error", tag, repr(e))
