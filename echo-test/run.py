"""First look at the released app on an emulator: open a song and record what is on screen."""
import subprocess, time, glob
OUT = "out"
def adb(*a, t=60):
    try:
        return subprocess.run(["adb", *a], capture_output=True, timeout=t)
    except subprocess.TimeoutExpired:
        return None
def shell(c, t=60):
    r = adb("shell", c, t=t)
    return r.stdout.decode(errors="ignore") + r.stderr.decode(errors="ignore") if r else "timeout"
def shot(n):
    r = adb("exec-out", "screencap", "-p")
    if r: open(f"{OUT}/{n}.png", "wb").write(r.stdout)
def dump(n):
    shell("uiautomator dump /sdcard/u.xml", 40)
    open(f"{OUT}/{n}.xml", "w").write(shell("cat /sdcard/u.xml"))
print(shell("wm size"))
apk = sorted(glob.glob("apks/before/*.apk"))[0]
print(apk, adb("install", "-g", apk, t=300))
P = "echo.music.iad1tya"
print(shell(f"cmd package resolve-activity --brief {P}"))
adb("logcat", "-c")
shell(f"monkey -p {P} -c android.intent.category.LAUNCHER 1")
for i in (10, 25, 40):
    time.sleep(15 if i > 10 else 10); shot(f"01-start-{i}")
dump("01")
shell(f"am start -a android.intent.action.VIEW -d 'https://music.youtube.com/watch?v=Gas2xbdk_o8' -p {P}")
for i in (10, 25):
    time.sleep(13); shot(f"02-link-{i}")
dump("02")
shell("input swipe 540 2050 540 400 300"); time.sleep(4); shot("03-swipe-up"); dump("03")
open(f"{OUT}/logcat.txt", "w").write(shell("logcat -d -v time *:W", 60)[-400000:])
