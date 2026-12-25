"""Find local songs in the app and look at each screen."""
import subprocess, time, glob, re, wave, struct, math, os
OUT = "out"; P = "echo.music.iad1tya"; N = [0]
def adb(*a, t=60):
    try: return subprocess.run(["adb", *a], capture_output=True, timeout=t)
    except subprocess.TimeoutExpired: return None
def sh(c, t=60):
    r = adb("shell", c, t=t); return r.stdout.decode(errors="ignore") + r.stderr.decode(errors="ignore") if r else "timeout"
def look(name):
    N[0] += 1; n = f"{N[0]:02d}-{name}"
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
            sh(f"input swipe {x} {y} {x} {y} 900" if long else f"input tap {x} {y}"); print("tap", w, x, y); time.sleep(3); return True
    print("NOT FOUND", want); return False
def songs():
    for k, name in enumerate(("Alpha", "Bravo", "Charlie")):
        with wave.open(f"{name}.wav", "wb") as w:
            w.setnchannels(1); w.setsampwidth(2); w.setframerate(8000)
            w.writeframes(b"".join(struct.pack("<h", int(3000 * math.sin(i * (330 + 110 * k) * 6.28318 / 8000))) for i in range(8000 * 240)))
        adb("push", f"{name}.wav", f"/sdcard/Music/{name}.wav", t=120)
    print(sh("content call --uri content://media --method scan_volume --arg external_primary"))
def main():
    print(adb("install", "-g", glob.glob("apks/before/*.apk")[0], t=300)); songs()
    sh(f"monkey -p {P} -c android.intent.category.LAUNCHER 1"); time.sleep(35)
    for _ in range(3): sh("input swipe 540 1900 540 600 300"); time.sleep(1)
    n = look("welcome"); tap(n, "Continue"); time.sleep(5)
    n = look("home"); tap(n, "Library"); time.sleep(4)
    n = look("library"); tap(n, "Local", "Local songs"); time.sleep(4)
    n = look("local"); tap(n, "Scan device", "Scan local songs", "Settings", "Scan") ; time.sleep(8)
    n = look("scan"); tap(n, "Scan device", "Scan", "Scan local songs"); time.sleep(8)
    n = look("scanned"); sh("input keyevent 4"); time.sleep(3)
    n = look("back"); tap(n, "Alpha"); time.sleep(5)
    n = look("playing"); tap(n, "Alpha", long=True); time.sleep(2)
    look("menu")
try: main()
finally: open(f"{OUT}/logcat.txt", "w").write(sh("logcat -d -v time *:W")[-300000:])
