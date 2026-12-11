"""Carry a "heavy" pot onto the floor switch, drop it, step off, inspect properties. Run after two_players.py."""
import math
import time

from alttester import AltDriver, By

from bot import chars, SC, SENDER, ASM
from switch import NEAR, CHEATS, state, walk

GDS = "Unity.BossRoom.Gameplay.GameplayObjects.GameDataSource"
GO = ("UnityEngine.GameObject", "UnityEngine.CoreModule")


def action_id(d, name):
    return d.find_object(By.COMPONENT, "GameDataSource").get_component_property(GDS, name + ".ActionID.ID", ASM)


def pots(d):
    return d.find_objects(By.COMPONENT, "PickUpState")


def info(d, pot_id):
    p = next(o for o in pots(d) if o.id == pot_id)
    return "pos (%.1f, %.1f, %.1f) layer %s tag %s" % (p.worldX, p.worldY, p.worldZ,
        p.get_component_property("UnityEngine.Transform", "gameObject.layer", GO[1]), p.get_component_property("UnityEngine.Transform", "gameObject.tag", GO[1]))


def held(d):
    return chars(d)["PlayerAvatar1"].get_component_property(SC, "HeldNetworkObject.Value", ASM)


def act(d, action, target=0):
    d.find_object(By.NAME, "PlayerAvatar1").call_component_method(
        SENDER, "RequestAction", ASM, parameters=[{"ID": action_id(d, action)}, 4, target])


if __name__ == "__main__":
    host = AltDriver(port=13000, app_name="BossHost", timeout=60)
    client = AltDriver(port=13000, app_name="BossClient", timeout=60)
    try:
        for d, method in ((host, "ToggleGodMode"), (client, "ToggleGodMode"), (host, "KillAllEnemies")):
            d.find_object(By.COMPONENT, "DebugCheatsManager").call_component_method(CHEATS, method, "Unity.BossRoom.DebugCheats", parameters=[])
            time.sleep(1)
        walk(client, "PlayerAvatar1", NEAR)
        print("hero on switch:", state(host))
        me = chars(client)["PlayerAvatar1"]
        found = sorted(pots(client), key=lambda p: math.hypot(p.worldX - me.worldX, p.worldZ - me.worldZ))
        print("pick-up pots:", [(p.name, round(p.worldX, 1), round(p.worldZ, 1)) for p in found])
        pot = found[0]
        print("pot before:", info(host, pot.id))
        target = pot.get_component_property("Unity.Netcode.NetworkObject", "NetworkObjectId", "Unity.Netcode.Runtime")
        for attempt in range(3):
            walk(client, "PlayerAvatar1", (pot.worldX + 1.5, 0.0, pot.worldZ), 40)
            act(client, "PickUpActionPrototype", target)
            time.sleep(5)
            if held(host):
                break
        print("held object id:", held(host), "(pot is %s)" % target)
        if not held(host):
            raise SystemExit("RESULT stone: could not pick up the pot")
        walk(client, "PlayerAvatar1", NEAR)
        print("carrying on switch:", state(host))
        act(client, "DropActionPrototype")
        time.sleep(4)
        print("dropped, held:", held(host), "| pot", info(host, pot.id))
        walk(client, "PlayerAvatar1", (NEAR[0] + 4, 0.0, NEAR[2]), 30)
        time.sleep(3)
        h, c = state(host), state(client)
        print("hero stepped off: host %s client %s | pot host %s | client %s" % (h, c, info(host, pot.id), info(client, pot.id)))
        client.get_png_screenshot("bossroom/out/stone.png")
        print("RESULT stone presses switch:", "YES" if any(h[0]) else "NO")
    finally:
        host.stop()
        client.stop()
