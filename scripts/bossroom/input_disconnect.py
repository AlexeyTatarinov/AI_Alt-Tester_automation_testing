"""Run after two_players.py. 1) real mouse click through AltTester moves the client's hero; 2) the client disappears."""
import math
import subprocess
import time

from alttester import AltDriver, By

from bot import chars

host = AltDriver(port=13000, app_name="BossHost", timeout=60)
client = AltDriver(port=13000, app_name="BossClient", timeout=60)

# Popups cover the floor; the game ignores clicks over UI.
for name in ("CheatsPopupPanel", "HowToPlayPopupPanel", "NetworkSimulatorPopupPanel"):
    client.find_object(By.NAME, name).call_component_method(
        "UnityEngine.GameObject", "SetActive", "UnityEngine.CoreModule", parameters=[False])
time.sleep(1)

moved = False
for dx, dy in ((150, 0), (-150, 0), (0, -100), (0, 100)):
    a = chars(client)["PlayerAvatar1"]
    client.click({"x": a.x + dx, "y": a.y + dy})
    time.sleep(3)
    b, h = chars(client)["PlayerAvatar1"], chars(host)["PlayerAvatar1"]
    walked = math.hypot(b.worldX - a.worldX, b.worldZ - a.worldZ)
    diff = math.hypot(b.worldX - h.worldX, b.worldZ - h.worldZ)
    print("click offset (%d,%d): walked %.2f, copies differ %.2f" % (dx, dy, walked, diff))
    moved = moved or walked > 0.5
client.get_png_screenshot("bossroom/out/click.png")
print("RESULT real click:", "PASS" if moved else "FAIL")
client.stop()


def host_state():
    nm = host.find_object(By.COMPONENT, "NetworkManager")
    ids = nm.get_component_property("Unity.Netcode.NetworkManager", "ConnectedClientsIds", "Unity.Netcode.Runtime")
    return ids, sorted(str(k) for k in chars(host) if str(k).startswith("PlayerAvatar"))


print("before kill:", host_state())
subprocess.run(["powershell", "-NoProfile", "-Command",
                "Get-Process BossRoom | Where-Object Path -like '*\\client\\*' | Stop-Process -Force"], check=True)
start = time.time()
while time.time() - start < 60:
    ids, avatars = host_state()
    if ids == [0]:
        break
    time.sleep(2)
print("after kill (%.0f s): ids %s avatars %s" % (time.time() - start, ids, avatars))
print("RESULT disconnect:", "PASS" if ids == [0] and avatars == ["PlayerAvatar0"] else "CHECK")
host.stop()
try:
    AltDriver(port=13000, app_name="BossClient", timeout=10)
except Exception as e:
    print("driver for the killed copy:", type(e).__name__, e)
