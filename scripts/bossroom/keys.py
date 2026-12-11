"""Real key events (AltTester input simulation, not method calls). Run after two_players.py (Tank host, Rogue client).
Keys on the action bar: 1 attack, 2 skill 1, 3 skill 2."""
import time

from alttester import AltKeyCode

from bot import flat
from net_leave import *

host, client = driver("BossHost"), driver("BossClient")
cheat(host, "TogglePortals")
cheat(host, "KillAllEnemies")
time.sleep(2)


def stealth():
    return "/".join(str(other(d).get_component_property(SC, "IsStealthy.Value", ASM)) for d in (host, client))


# Rogue, key 3: sneak (needs no target)
results = []
for i in range(5):
    client.press_key(AltKeyCode.Alpha3, duration=0.1)
    time.sleep(3)
    on = stealth()
    other(host).call_component_method(SC, "ReceiveHP", ASM, parameters=[None, -1])
    time.sleep(2)
    results.append((on, stealth()))
print("key 3 sneak x5 (after press, after a hit):", results, flush=True)

# Tank, hold key 2: shield
for held in (0.1, 1.5):
    me = chars(host)["PlayerAvatar0"]
    me.set_component_property("Unity.BossRoom.Gameplay.GameplayObjects.NetworkHealthState", "HitPoints.Value", ASM, 1200)
    time.sleep(6)
    host.press_key(AltKeyCode.Alpha2, duration=held)
    time.sleep(0.5)
    chars(host)["PlayerAvatar0"].call_component_method(SC, "ReceiveHP", ASM, parameters=[None, -100])
    time.sleep(1.5)
    print("tank holds key 2 for %.1f s, then 100 damage: lost %d" % (held, 1200 - hp(chars(host)["PlayerAvatar0"])), flush=True)

# Rogue, key 2: dash with no selected target goes to the mouse point; just record what happens
a = other(client)
client.press_key(AltKeyCode.Alpha2, duration=0.1)
time.sleep(3)
print("key 2 dash with no target: rogue moved %.1f, copies apart %.1f" % (flat(a, other(client)), flat(other(client), other(host))))
host.stop()
client.stop()
