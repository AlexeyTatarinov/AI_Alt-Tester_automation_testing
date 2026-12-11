"""The simulator's lag spike and disconnect buttons, used on the client.

Run after a fresh two_players.py:  python net_spike.py spike  |  python net_spike.py disconnect
"""
import sys
import time

from alttester import By

from net_leave import *

UI = "Unity.BossRoom.Utils.NetworkSimulatorUIMediator"
host, client = driver("BossHost"), driver("BossClient")
cheat(host, "TogglePortals")
cheat(host, "KillAllEnemies")
time.sleep(2)


def sim():
    return client.find_object(By.COMPONENT, "NetworkSimulatorUIMediator", enabled=False)


def connected():
    return client.find_object(By.COMPONENT, "NetworkManager").get_component_property(
        "Unity.Netcode.NetworkManager", "IsConnectedClient", "Unity.Netcode.Runtime")


def status(label):
    print("   %-26s client scene %s connected %s | host ids %s avatars %s" % (
        label, client.get_current_scene(), connected(), nm_property(host, "ConnectedClientsIds"),
        sorted(map(str, avatars(host)))), flush=True)


if sys.argv[1] == "spike":
    fields = client.find_objects(By.COMPONENT, "TMP_InputField", enabled=False)
    field = next(f for f in fields if "lag" in f.name.lower() or "spike" in f.name.lower() or "duration" in f.name.lower())
    for ms in (3000, 10000, 40000):
        field.set_text(str(ms))
        mine = "PlayerAvatar0"
        start = chars(host)[mine]
        print("lag spike %d ms; host walks during it" % ms, flush=True)
        sim().call_component_method(UI, "TriggerLagSpike", "Unity.BossRoom.Utils", parameters=[])
        move(host, start, start.worldX + (3 if ms != 10000 else -3), 0.0, start.worldZ)
        time.sleep(ms / 1000 / 2)
        status("middle of the spike")
        time.sleep(ms / 1000 / 2 + 8)
        status("8 s after it")
        if client.get_current_scene() != "BossRoom":
            break
        a, b = chars(host)[mine], chars(client)[mine]
        print("   host hero: host copy %s, client copy %s" % (where(a), where(b)), flush=True)
    client.get_png_screenshot("out/net_spike.png")
else:
    print("simulator disconnect on the client")
    sim().call_component_method(UI, "SimulateDisconnect", "Unity.BossRoom.Utils", parameters=[])
    for t in (5, 15, 30, 45, 60):
        time.sleep(5 if t == 5 else (10 if t == 15 else 15))
        status("%d s" % t)
    client.get_png_screenshot("out/net_sim_disconnect.png")
host.stop()
client.stop()
