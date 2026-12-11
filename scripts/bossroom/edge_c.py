"""C: both players do the same thing at the same moment. Run right after two_players.py Rogue Mage."""
import math
import sys
import threading
import time

from edge import *
from bot import SENDER, move
from stone import action_id, pots
from switch import walk

TARGET = "Unity.Netcode.NetworkObject"
host, client = driver("BossHost"), driver("BossClient")
cheat(host, "TogglePortals")
cheat(host, "KillAllEnemies")
cheat(host, "ToggleGodMode")
cheat(client, "ToggleGodMode")


def nid(o):
    return o.get_component_property(TARGET, "NetworkObjectId", "Unity.Netcode.Runtime")


def act(d, hero_name, action, target=0):
    d.find_object(By.NAME, hero_name).call_component_method(
        SENDER, "RequestAction", ASM, parameters=[{"ID": action_id(d, action)}, 4, target])


def at_once(*calls):
    """Send the calls back to back from one thread (about 20-50 ms apart). Two threads deadlocked inside the AltTester driver,
    so true parallel sends were not possible; this is close to the same network tick."""
    out, t0 = [], time.time()
    for f in calls:
        try:
            f()
        except Exception as e:
            out.append(type(e).__name__)
    out.append("sent within %.0f ms" % ((time.time() - t0) * 1000))
    return out


def holders():
    return {o.name: o.get_component_property(SC, "HeldNetworkObject.Value", ASM) for k, o in chars(host).items() if str(k).startswith("PlayerAvatar")}


# C1 both pick up the same pot at the same moment
rogue, mage = chars(host)["PlayerAvatar0"], other(host)
found = sorted(pots(host), key=lambda p: math.hypot(p.worldX - mage.worldX, p.worldZ - mage.worldZ))
pot = found[0]
put(host, rogue, pot.worldX + 1.2, pot.worldZ + 0.5)
put(host, mage, pot.worldX - 1.2, pot.worldZ - 0.5)
time.sleep(2)
# control: the Mage alone, from the same spot, can she pick the pot up?
act(client, mage.name, "PickUpActionPrototype", nid(pot))
time.sleep(5)
print("C1.0 control, Mage alone from her spot: holders %s" % holders(), flush=True)
if holders().get(mage.name):
    act(client, mage.name, "DropActionPrototype")
    time.sleep(4)
for round_no in range(1, 4):
    calls = [lambda: act(host, "PlayerAvatar0", "PickUpActionPrototype", nid(pot)),
             lambda: act(client, mage.name, "PickUpActionPrototype", nid(pot))]
    if round_no == 2:
        calls.reverse()    # the client's request goes first this time
    errs = at_once(*calls)
    time.sleep(5)
    h = holders()
    print("C1.%d both pick up pot %s at once: holders %s, errors %s" % (round_no, nid(pot), h, errs), flush=True)
    compare(host, client, "C1.%d copies agree" % round_no)
    who = [n for n, v in h.items() if v]
    if len(who) > 1 and len(set(h[n] for n in who)) == 1:
        print("   BOTH hold the same object", flush=True)
    for n, d in (("PlayerAvatar0", host), (mage.name, client)):
        if h.get(n):
            act(d, n, "DropActionPrototype")
    time.sleep(4)
    put(host, rogue, pot.worldX + 1.2, pot.worldZ + 0.5)
    put(host, mage, pot.worldX - 1.2, pot.worldZ - 0.5)
    time.sleep(2)

if "c1" in sys.argv:
    host.stop(); client.stop(); raise SystemExit
# C3 both hit the same crystal at the same moment
crystals = [o for o in host.find_objects(By.COMPONENT, "Breakable") if "Crystal" in o.name and rd(o, BRK, "IsBroken") is False]
if crystals:
    c = crystals[0]
    put(host, rogue, c.worldX + 1.2, c.worldZ)
    put(host, mage, c.worldX - 1.2, c.worldZ)
    time.sleep(2)
    skill_r = rogue.get_component_property(SC, "CharacterClass.Skill1.ActionID.ID", ASM)
    skill_m = mage.get_component_property(SC, "CharacterClass.Skill1.ActionID.ID", ASM)
    def hit(d, name, skill):
        d.find_object(By.NAME, name).call_component_method(SENDER, "RequestAction", ASM, parameters=[{"ID": skill}, 4, nid(c)])
    for i in range(12):
        at_once(lambda: hit(host, "PlayerAvatar0", skill_r), lambda: hit(client, mage.name, skill_m))
        time.sleep(0.8)
        if rd(c, BRK, "IsBroken") is True:
            break
    time.sleep(3)
    compare(host, client, "C3 same crystal hit by both until broken")
else:
    print("C3 no unbroken crystal found")
client.get_png_screenshot("out/edge_c_client.png")
host.stop()
client.stop()

