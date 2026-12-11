"""A1: something happens in the game, the client leaves and comes back, then host and client copies are compared.
Run right after two_players.py (both heroes in the dungeon)."""
import time

import sys
from edge import *

host, client = driver("BossHost"), driver("BossClient")
cheat(host, "TogglePortals")
cheat(host, "KillAllEnemies")
compare(host, client, "A0 baseline right after the start")


def rejoin(label):
    leave(client)
    time.sleep(8)
    scene = join(client)
    print("   (client scene after rejoin: %s)" % scene, flush=True)
    time.sleep(3)
    return compare(host, client, label)


# A1 broken crystals, pots, pillars; door opened; Rogue hurt; Mage fainted
n = break_all(host, ("Crystal", "Pot", "Pillar", "Vase"))
cheat(host, "ToggleDoor")
rogue = chars(host)["PlayerAvatar0"]
rogue.set_component_property(HP, "HitPoints.Value", ASM, 321)
other(host).call_component_method(SC, "ReceiveHP", ASM, parameters=[None, -5000])
time.sleep(3)
print("A1 setup: %d breakables broken, door toggled, Rogue 321 HP, Mage fainted" % n, flush=True)
compare(host, client, "A1 before leaving (both copies)")
rejoin("A1 after the client left and came back")

if "boss" in sys.argv:
    # god mode for both heroes (each copy's cheat affects its own hero) so the boss cannot end the game
    cheat(host, "ToggleGodMode")
    cheat(client, "ToggleGodMode")
    cheat(host, "SpawnBoss")
    time.sleep(2)
    for k, o in chars(host).items():
        if "Boss" in o.name:
            o.set_component_property(HP, "HitPoints.Value", ASM, 200)
    time.sleep(2)
    compare(host, client, "A2 boss at 200 HP, before leaving")
    rejoin("A2 after the client left and came back")
    cheat(host, "KillTarget")
    for k, o in chars(host).items():
        if "Boss" in o.name:
            o.call_component_method(SC, "ReceiveHP", ASM, parameters=[None, -5000])
    time.sleep(12)
    compare(host, client, "A3 boss killed, both copies")
    print("   scenes: host %s, client %s" % (host.get_current_scene(), client.get_current_scene()), flush=True)
    client.get_png_screenshot("out/edge_a3_client.png")
    host.stop(); client.stop()
    raise SystemExit

# (A2 without god mode removed: the boss kills the heroes and ends the game)
client.get_png_screenshot("out/edge_a_client.png")
host.stop()
client.stop()
