"""Three or four players on one PC.  python multi.py 3|4   (starts the copies itself; AltTester server must run)."""
import subprocess
import sys
import time

from alttester import By

from net_leave import *
from bot import SENDER

N = int(sys.argv[1])
APP = {"host": "BossHost", "client": "BossClient", "p3": "BossP3", "p4": "BossP4"}
PASSIVE = ["p3", "p4"][:N - 2]  # in the game, but not connected to AltTester (it takes two copies)
GS = "Unity.BossRoom.Gameplay.GameState.ClientCharSelectState"
NO = "Unity.Netcode.NetworkObject"
NETHP = "Unity.BossRoom.Gameplay.GameplayObjects.NetworkHealthState"


def netprop(o, name):
    return o.get_component_property(NO, name, "Unity.Netcode.Runtime")


def heroes(d):
    """{owner client id: hero} as this copy sees it."""
    return {netprop(o, "OwnerClientId"): o for k, o in chars(d).items() if str(k).startswith("PlayerAvatar")}


def view(d):
    return {k: (round(o.worldX), round(o.worldZ), hp(o), str(o.get_component_property(LIFE, "LifeState.Value", ASM)))
            for k, o in sorted(heroes(d).items())}


def agree(label, ds):
    views = [view(d) for d in ds]
    same = all(v == views[0] for v in views)
    print("%-38s copies agree: %s | %s" % (label, same, views[0] if same else views), flush=True)
    return same


def start(which):
    ps("Start-Process '%s\%s\BossRoom.exe' -ArgumentList '-screen-fullscreen','0','-screen-width','640',"
       "'-screen-height','360','-logFile','%s\%s.log'" % (BUILD, which, BUILD, which))
    time.sleep(15)
    d = driver(APP[which])
    d.wait_for_current_scene_to_be("MainMenu", timeout=90)
    mute(d)
    return d


def enter(d):
    tap(d, By.NAME, "IP Start Button")
    tap(d, By.PATH, "//IPPopup/Tab Buttons/JoinButton")
    tap(d, By.NAME, "Join IP Connection Button")
    d.wait_for_current_scene_to_be("CharSelect", timeout=60)


def pick(d, seat):
    state_obj = d.wait_for_object(By.COMPONENT, "ClientCharSelectState", timeout=15)
    for method, args in (("OnPlayerClickedSeat", [str(seat)]), ("OnPlayerClickedReady", [])):
        state_obj.call_component_method(GS, method, ASM, parameters=args)
        time.sleep(2)


def detach(d):
    """Close the copy's AltTester connection; the game keeps running and stays in the session."""
    dlg = d.find_object(By.COMPONENT, "AltDialog", enabled=False)
    try:
        dlg.call_component_method("AltTester.AltTesterUnitySDK.UI.AltDialog", "stopCommunicationClient",
                                  "AltTesterUIModule", parameters=[])
    except Exception as e:
        print("   detached (%s)" % type(e).__name__, flush=True)
    try:
        d.stop()
    except Exception:
        pass
    time.sleep(5)


def own(d):
    me = d.find_object(By.COMPONENT, "NetworkManager").get_component_property(
        "Unity.Netcode.NetworkManager", "LocalClientId", "Unity.Netcode.Runtime")
    return heroes(d)[me]


def act(d, skill, target):
    mine = own(d)
    d.find_object(By.NAME, mine.name).call_component_method(
        SENDER, "RequestAction", ASM, parameters=[{"ID": skill}, 4, target])


def skill1(d):
    return own(d).get_component_property(SC, "CharacterClass.Skill1.ActionID.ID", ASM)


ps("Get-Process BossRoom -ErrorAction SilentlyContinue | Stop-Process -Force; exit 0")
time.sleep(3)
host = start("host")
tap(host, By.NAME, "IP Start Button")
tap(host, By.NAME, "Host IP Connection Button")
host.wait_for_current_scene_to_be("CharSelect", timeout=60)
# passive copies first (client ids 1, 2): the host is not ready yet, so the game cannot start
for which, seat in zip(PASSIVE, (4, 6)):
    d = start(which)
    enter(d)
    pick(d, seat)
    detach(d)
client = start("client")
enter(client)
print("players in char select:", nm_property(host, "ConnectedClientsIds"), flush=True)
pick(client, 2)
pick(host, 0)
ds = [host, client]
for d in ds:
    d.wait_for_current_scene_to_be("BossRoom", timeout=90)
time.sleep(15)
for d in ds:
    close_popups(d)
print("heroes per copy:", [len(heroes(d)) for d in ds])
cheat(host, "TogglePortals")
cheat(host, "KillAllEnemies")
time.sleep(3)
agree("M1 everyone in the dungeon", ds)
for d in ds:
    t, f = time.time(), d.call_static_method("UnityEngine.Time", "get_frameCount", "UnityEngine.CoreModule")
    time.sleep(2)
    print("   fps about %.0f" % ((d.call_static_method("UnityEngine.Time", "get_frameCount", "UnityEngine.CoreModule") - f) / (time.time() - t)))

cid = nm_property(client, "LocalClientId")
others = sorted(k for k in heroes(host) if k not in (0, cid))
ids = [0, cid] + others  # Tank, Archer, Mage, Rogue
print("heroes by client id on host:", sorted(heroes(host)), "| passive:", others)


def passive_act(key, skill, target):
    data = {"ActionID": {"ID": skill}, "TargetIds": [target], "ShouldQueue": False, "ShouldClose": True}
    heroes(host)[key].call_component_method(SC, "ServerPlayActionRpc", ASM, parameters=[data])


for d in ds:
    me = own(d)
    move(d, me, me.worldX + 2, 0.0, me.worldZ + 2)
time.sleep(8)
agree("M2 everyone walked at once", ds)

spots = [(1.0, 2.0), (2.0, 0.0), (6.0, 0.0), (6.5, 2.0)]
cheat(host, "SpawnBoss")
boss = next(iter(npcs(host).values()))
boss.set_component_property(SC, "enabled", ASM, False)
put(host, boss, 4.0, 3.0)
for key, spot in zip(ids, spots):
    put(host, heroes(host)[key], *spot)
time.sleep(5)
skills = [heroes(host)[k].get_component_property(SC, "CharacterClass.Skill1.ActionID.ID", ASM) for k in ids]
amounts = [10, 5, 5, 15][:N]
for round_ in (1, 2, 3):
    before = [hp(next(iter(npcs(d).values()))) for d in ds]
    target = netprop(next(iter(npcs(host).values())), "NetworkObjectId")
    for d, s in zip(ds, skills):
        act(d, s, target)
    for key, s in zip(others, skills[2:]):
        passive_act(key, s, target)
    time.sleep(6)
    after = [hp(next(iter(npcs(d).values()))) for d in ds]
    print("M3.%d all %d hit the boss once: lost per copy %s (expect %d)" % (
        round_, N, [a - b for a, b in zip(before, after)], sum(amounts)), flush=True)


def faint(key):
    heroes(host)[key].call_component_method(SC, "ReceiveHP", ASM, parameters=[None, -5000])
    time.sleep(2)


from stone import action_id

rev = action_id(host, "ReviveActionPrototype")
victim = others[0]
put(host, boss, 4.0, 12.0)
for key, spot in zip(ids, [(3.0, 2.0), (4.0, 2.0), (5.0, 2.0), (4.0, 1.0)]):
    put(host, heroes(host)[key], *spot)
time.sleep(4)
faint(victim)
agree("M4 one hero down", ds)
helpers = [key for key in ids if key != victim]
for d in ds:
    act(d, rev, netprop(heroes(d)[victim], "NetworkObjectId"))
for key in others[1:]:
    passive_act(key, rev, netprop(heroes(host)[victim], "NetworkObjectId"))
time.sleep(5)
agree("M4 %d players revive at once (400 hp)" % len(helpers), ds)

leaver = client
leaver_id = cid
heroes(host)[leaver_id].set_component_property(NETHP, "HitPoints.Value", ASM, 222)
time.sleep(2)
leave(leaver)
time.sleep(10)
print("M5 client quits: ids", nm_property(host, "ConnectedClientsIds"), "| heroes per copy", [len(heroes(host))])
agree("   the host", [host])
print("M6 comes back mid-game:", join(leaver))
time.sleep(5)
print("   heroes per copy", [len(heroes(d)) for d in ds])
agree("   all copies (hp 222 expected for one)", ds)

faint(0)
agree("M7 host's hero down, others up", ds)
print("   scenes:", [d.get_current_scene() for d in ds])
for key in [k for k in heroes(host) if k != 0]:
    faint(key)
time.sleep(12)
print("M8 everyone down:", [d.get_current_scene() for d in ds], flush=True)
leave(host)
time.sleep(12)
print("M9 host quits from the result screen:", [d.get_current_scene() for d in ds], flush=True)
client.get_png_screenshot("out/multi_%d_host_left.png" % N)
for d in ds:
    d.stop()
time.sleep(3)
for which in ["host", "client"] + PASSIVE:
    with open(r"%s\%s.log" % (BUILD, which), encoding="utf-8", errors="replace") as f:
        bad = [line.strip()[:160] for line in f if "Exception" in line and "AltTester" not in line]
    print("log %-6s exception lines %d: %s" % (which, len(bad), sorted(set(bad))[:6]))
