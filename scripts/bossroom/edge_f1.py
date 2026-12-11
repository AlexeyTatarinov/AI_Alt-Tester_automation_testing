"""F1: the door closes on a hero standing in the doorway. Run after two_players.py (heroes get moved by the Teleport cheat, setup only)."""
import time, math
from edge import *
from bot import SWITCH, DOOR, move
from switch import state, walk

host, client = driver("BossHost"), driver("BossClient")
cheat(host, "ToggleGodMode"); cheat(client, "ToggleGodMode"); cheat(host, "KillAllEnemies")
mark = len(open(r"C:\Games\BossRoom_build\host.log", encoding="utf-8", errors="ignore").read())
ch = chars(host)
put(host, ch["PlayerAvatar0"], 40, 4); put(host, ch["PlayerAvatar1"], 40, 4)
time.sleep(5)
cm = chars(client)["PlayerAvatar1"]
walk(client, "PlayerAvatar1", (42.4, 0.0, 4.2), 40)          # the Mage stands on the near switch (walks for real)
time.sleep(3)
print("switch on, door:", state(host), flush=True)
rogue = chars(host)["PlayerAvatar0"]
put(host, rogue, 34.0, 12.6)                                  # the Rogue is moved into the doorway
time.sleep(3)
r = chars(host)["PlayerAvatar0"]
print("Rogue in doorway at (%.1f, %.1f)" % (r.worldX, r.worldZ), flush=True)
put(host, chars(host)["PlayerAvatar1"] if False else chars(host)["PlayerAvatar1"], 30, 12.6)   # Mage steps off the switch (side of the door)
time.sleep(5)
print("Mage off the switch, door:", state(host), flush=True)
for i in range(3):
    r = chars(host)["PlayerAvatar0"]
    print("  +%ds Rogue at (%.1f, %.1f) hp %s" % (5 * (i + 1), r.worldX, r.worldZ, hp(r)), flush=True)
    time.sleep(5)
r = chars(host)["PlayerAvatar0"]
before = (r.worldX, r.worldZ)
move(host, r, 30.0, 0.0, 12.6)
time.sleep(4)
r = chars(host)["PlayerAvatar0"]
print("Rogue ordered to walk west: moved %.1f m, now (%.1f, %.1f)" % (math.hypot(r.worldX - before[0], r.worldZ - before[1]), r.worldX, r.worldZ), flush=True)
compare(host, client, "F1 copies agree")
a = chars(client)["PlayerAvatar0"]
print("client sees Rogue at (%.1f, %.1f)" % (a.worldX, a.worldZ), "door client:", state(client), flush=True)
log = open(r"C:\Games\BossRoom_build\host.log", encoding="utf-8", errors="ignore").read()[mark:]
print("host log errors:", sum(1 for l in log.splitlines() if any(w in l for w in ("Exception", "NullReference"))))
host.stop(); client.stop()
