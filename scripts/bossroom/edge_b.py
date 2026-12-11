"""B: the client leaves at awkward moments (carrying a pot, while reviving, while being revived). Run right after two_players.py Rogue Mage."""
import math
import re
import sys
import time

from edge import *
from bot import SENDER, move
from stone import action_id, pots
from switch import walk

LOG = r"C:\Games\BossRoom_build\host.log"
host, client = driver("BossHost"), driver("BossClient")
cheat(host, "TogglePortals")
cheat(host, "KillAllEnemies")
def god(want):
    """Make the Rogue's god mode what we want (the cheat only toggles, so read it first)."""
    r = chars(host)["PlayerAvatar0"]
    if bool(r.get_component_property("Unity.BossRoom.Gameplay.GameplayObjects.NetworkLifeState", "IsGodMode.Value", ASM)) != want:
        cheat(host, "ToggleGodMode")
    return bool(chars(host)["PlayerAvatar0"].get_component_property("Unity.BossRoom.Gameplay.GameplayObjects.NetworkLifeState", "IsGodMode.Value", ASM))


print("Rogue god mode on:", god(True), flush=True)
TARGET = "Unity.Netcode.NetworkObject"


def log_marks():
    try:
        return len(open(LOG, encoding="utf-8", errors="ignore").read().splitlines())
    except OSError:
        return 0


def log_errors(since):
    lines = open(LOG, encoding="utf-8", errors="ignore").read().splitlines()[since:]
    bad = [l for l in lines if re.search(r"Exception|NullReference|Error\b|ERROR", l)]
    return bad


def nid(o):
    return o.get_component_property(TARGET, "NetworkObjectId", "Unity.Netcode.Runtime")


def act(d, hero_name, action, target=0):
    d.find_object(By.NAME, hero_name).call_component_method(
        SENDER, "RequestAction", ASM, parameters=[{"ID": action_id(d, action)}, 4, target])


def held(d, o):
    return o.get_component_property(SC, "HeldNetworkObject.Value", ASM)


def back(label, kill_it=False):
    """The client leaves (quit, or process killed) and comes back; returns the client's new hero on the host."""
    global client
    if kill_it:
        client.stop()
        kill("client")
        time.sleep(8)
        launch("client")
        from two_players import connect
        client = connect("BossClient")
    else:
        leave(client)
        time.sleep(8)
    scene = join(client)
    time.sleep(4)
    print("   %s: client scene %s, host scene %s, heroes %s" % (label, scene, host.get_current_scene(), avatars(host)), flush=True)
    return scene


def pick_pot():
    me = other(host)
    found = sorted(pots(host), key=lambda p: math.hypot(p.worldX - me.worldX, p.worldZ - me.worldZ))
    pot = found[0]
    for _ in range(3):
        walk(client, me.name, (pot.worldX + 1.5, 0.0, pot.worldZ), 40)
        act(client, me.name, "PickUpActionPrototype", nid(pot))
        time.sleep(5)
        if held(host, other(host)):
            return pot
    return None


def pot_info(pot_id):
    try:
        p = next(o for o in pots(host) if o.id == pot_id)
        return "pos (%.1f, %.1f)" % (p.worldX, p.worldZ)
    except StopIteration:
        return "gone"


def scenario_b1(kill_it):
    tag = "B1%s" % ("b killed" if kill_it else "a quit")
    mark = log_marks()
    pot = pick_pot()
    if pot is None:
        print(tag, "could not pick up a pot, skipped")
        return
    pid = pot.id
    print("%s: client hero carries a pot (held id %s), pot %s" % (tag, held(host, other(host)), pot_info(pid)), flush=True)
    back(tag, kill_it)
    me = other(host)
    print("   after return: hero holds %s, pot %s" % (held(host, me), pot_info(pid)), flush=True)
    compare(host, client, tag + " copies agree after return")
    # can the new hero pick the pot up again?
    ok = False
    for _ in range(3):
        walk(client, me.name, (next(o for o in pots(host) if o.id == pid).worldX + 1.5, 0.0, next(o for o in pots(host) if o.id == pid).worldZ), 40)
        act(client, me.name, "PickUpActionPrototype", nid(next(o for o in pots(host) if o.id == pid)))
        time.sleep(5)
        if held(host, other(host)):
            ok = True
            break
    print("   %s pick up again works: %s | host log errors: %d" % (tag, ok, len(log_errors(mark))), flush=True)
    for l in log_errors(mark)[:3]:
        print("      ", l[:160])
    act(client, other(host).name, "DropActionPrototype")
    time.sleep(3)


def faint(o):
    o.call_component_method(SC, "ReceiveHP", ASM, parameters=[None, -5000])


def scenario_b2():
    mark = log_marks()
    rogue, mage = chars(host)["PlayerAvatar0"], other(host)
    put(host, rogue, mage.worldX + 1.2, mage.worldZ)
    time.sleep(1)
    print("   Rogue god mode on:", god(False), flush=True)
    faint(rogue)
    time.sleep(2)
    print("B2 Rogue fainted (life %s)" % rd(chars(host)["PlayerAvatar0"], "Unity.BossRoom.Gameplay.GameplayObjects.NetworkLifeState", "LifeState.Value"), flush=True)
    print("B2 Mage (client) starts to revive, Mage (client) starts to revive and leaves at once", flush=True)
    act(client, mage.name, "ReviveActionPrototype", nid(rogue))
    time.sleep(0.4)
    back("B2")
    rogue = chars(host)["PlayerAvatar0"]
    life = rd(rogue, "Unity.BossRoom.Gameplay.GameplayObjects.NetworkLifeState", "LifeState.Value")
    print("   after return: Rogue life %s (0 alive, 1 fainted), hp %s" % (life, hp(rogue)), flush=True)
    compare(host, client, "B2 copies agree after return")
    mage = other(host)
    put(host, mage, rogue.worldX + 1.2, rogue.worldZ)
    time.sleep(1)
    faint(chars(host)["PlayerAvatar0"])
    time.sleep(2)
    rogue = chars(host)["PlayerAvatar0"]
    print("   Rogue fainted again, life %s; the NEW Mage revives" % rd(rogue, "Unity.BossRoom.Gameplay.GameplayObjects.NetworkLifeState", "LifeState.Value"), flush=True)
    act(client, mage.name, "ReviveActionPrototype", nid(rogue))
    time.sleep(4)
    rogue = chars(host)["PlayerAvatar0"]
    print("   new Mage revives the Rogue: life %s (0 = alive) hp %s | host log errors: %d" % (
        rd(rogue, "Unity.BossRoom.Gameplay.GameplayObjects.NetworkLifeState", "LifeState.Value"), hp(rogue), len(log_errors(mark))), flush=True)


def scenario_b3():
    mark = log_marks()
    rogue, mage = chars(host)["PlayerAvatar0"], other(host)
    put(host, rogue, mage.worldX + 1.2, mage.worldZ)
    time.sleep(1)
    faint(mage)
    time.sleep(2)
    print("B3 Mage (client) fainted, Rogue starts to revive, the client leaves at once", flush=True)
    act(host, "PlayerAvatar0", "ReviveActionPrototype", nid(mage))
    time.sleep(0.3)
    back("B3")
    rogue = chars(host)["PlayerAvatar0"]
    x = rogue.worldX
    move(host, rogue, x + 3, 0.0, rogue.worldZ)
    time.sleep(3)
    moved = abs(chars(host)["PlayerAvatar0"].worldX - x)
    print("   Rogue can still move: %.1f m | hero count host %d | host log errors: %d" % (moved, len(avatars(host)), len(log_errors(mark))), flush=True)
    for l in log_errors(mark)[:3]:
        print("      ", l[:160])
    compare(host, client, "B3 copies agree after return")
    for i in range(6):
        time.sleep(15)
        print("   +%d s: host scene %s, client scene %s, heroes %s" % (15 * (i + 1), host.get_current_scene(), client.get_current_scene(), avatars(host)), flush=True)


if "b1" in sys.argv or len(sys.argv) == 1:
    scenario_b1(False)
    scenario_b1(True)
if "b2" in sys.argv or len(sys.argv) == 1:
    scenario_b2()
if "b3" in sys.argv or len(sys.argv) == 1:
    scenario_b3()
client.get_png_screenshot("out/edge_b_client.png")
host.stop()
client.stop()
