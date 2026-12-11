"""The client under the game's own network simulator: hits, dash, pot, switch and door. Copies must agree.

Run after a fresh two_players.py (host Tank, client Rogue):  python net_bad.py
"""
import time

import sys

from alttester import AltDriver, By
from alttester.exceptions import NotFoundException

from arena import cheat, put, npcs, where, SC
from bot import chars, hp, flat, move, ASM, SENDER, HP
from break_helpers import breakables, BR
from popups import close_popups
from switch import NEAR, state

UI = ("Unity.BossRoom.Utils.NetworkSimulatorUIMediator", "Unity.BossRoom.Utils")
NO = ("Unity.Netcode.NetworkObject", "NetworkObjectId", "Unity.Netcode.Runtime")
NETHP = "Unity.BossRoom.Gameplay.GameplayObjects.NetworkHealthState"
HERO = "PlayerAvatar1"
PRESETS = tuple(sys.argv[1:]) or ("None", "Home Broadband [", "Congested", "3G [")

host = AltDriver(port=13000, app_name="BossHost", timeout=90)
client = AltDriver(port=13000, app_name="BossClient", timeout=90)


def options():
    found = client.find_object(By.NAME, "PresetDropdown", enabled=False).get_component_property(
        "TMPro.TMP_Dropdown", "options", "Unity.TextMeshPro", max_depth=3)
    return [o["text"] for o in found]


def preset(index):
    client.find_object(By.COMPONENT, "NetworkSimulatorUIMediator", enabled=False).call_component_method(
        UI[0], "OnPresetChanged", UI[1], parameters=[index])
    time.sleep(5)


def rtt():
    return client.find_object(By.COMPONENT, "UnityTransport").call_component_method(
        "Unity.Netcode.Transports.UTP.UnityTransport", "GetCurrentRtt", "Unity.Netcode.Runtime", parameters=[0])


def cast(skill, target):
    client.find_object(By.NAME, HERO).call_component_method(
        SENDER, "RequestAction", ASM, parameters=[{"ID": skill}, 4, target])


def boss(d):
    return next(iter(npcs(d).values()))


def pot_hp(d, key):
    return breakables(d)[key].get_component_property(NETHP, "HitPoints.Value", ASM)


def wait_for(check, limit=10):
    """Seconds until check() is true, or None. Includes the time AltTester itself takes."""
    start = time.time()
    while time.time() - start < limit:
        try:
            if check():
                return round(time.time() - start, 1)
        except NotFoundException:
            pass  # the object is being reloaded
    return None


for d in (host, client):
    close_popups(d)
cheat(host, "TogglePortals")
cheat(host, "KillAllEnemies")
time.sleep(2)
put(host, chars(host)["PlayerAvatar0"], 4.0, 8.0)
cheat(host, "SpawnBoss")
b = boss(host)
b.set_component_property(SC, "enabled", ASM, False)
put(host, b, 4.0, 2.0)
shiv = chars(client)[HERO].get_component_property(SC, "CharacterClass.Skill1.ActionID.ID", ASM)
dash = chars(client)[HERO].get_component_property(SC, "CharacterClass.Skill2.ActionID.ID", ASM)
names = options()
print("presets:", names, flush=True)

for wanted in PRESETS:
    index = next(i for i, n in enumerate(names) if (n == wanted if wanted == "None" else wanted in n))
    preset(index)
    print("\n== %s | round trip %s ms" % (names[index], rtt()), flush=True)

    put(host, chars(host)[HERO], 2.0, 2.0)
    time.sleep(3)
    set_to = 500
    boss(host).set_component_property(NETHP, "HitPoints.Value", ASM, set_to)
    time.sleep(2)
    target = boss(client).get_component_property(*NO)
    for _ in range(5):
        cast(shiv, target)
        time.sleep(2.5)
    time.sleep(3)
    print("  5 hits of 15: boss lost host %s client %s (expect 75)" % (500 - hp(boss(host)), 500 - hp(boss(client))), flush=True)

    put(host, chars(host)[HERO], -4.0, 2.0)
    time.sleep(3)
    before = hp(boss(host))
    cast(dash, target)
    time.sleep(6)
    a, c = chars(host)[HERO], chars(client)[HERO]
    print("  dash: host %s client %s (apart %.1f) | damage %d" % (where(a), where(c), flat(a, c), before - hp(boss(host))), flush=True)

    put(host, chars(host)[HERO], 42.4, -17.4)
    time.sleep(6)
    found = [o for o in breakables(host).values() if "pot" in o.name.lower()]
    pot = min(found, key=lambda o: abs(o.worldX - 46.7) + abs(o.worldZ + 17.4))
    pot.call_component_method(BR, "Unbreak", ASM, parameters=[])
    put(host, chars(host)[HERO], pot.worldX - 1.5, pot.worldZ)
    time.sleep(4)
    seen = pot_hp(client, pot.id)
    cast(shiv, breakables(client)[pot.id].get_component_property(*NO))
    took = wait_for(lambda: pot_hp(client, pot.id) == 0)
    time.sleep(2)
    print("  pot before the hit: client saw hp %s, hero host %s client %s, pot %s" % (
        seen, where(chars(host)[HERO]), where(chars(client)[HERO]), where(pot)))
    print("  pot: broken after %s s on client | hp host %s client %s" % (took, pot_hp(host, pot.id), pot_hp(client, pot.id)), flush=True)

    put(host, chars(host)[HERO], NEAR[0], NEAR[2] - 4)
    time.sleep(6)
    print("  switch before: host %s client %s" % (state(host), state(client)))
    move(client, chars(client)[HERO], *NEAR)
    took = wait_for(lambda: any(state(client)[1]), 20)
    time.sleep(3)
    a, c = chars(host)[HERO], chars(client)[HERO]
    print("  walked on switch: door open after %s s | host %s client %s | hero apart %.1f" % (
        took, state(host), state(client), flat(a, c)), flush=True)

preset(names.index("None"))
host.stop()
client.stop()
