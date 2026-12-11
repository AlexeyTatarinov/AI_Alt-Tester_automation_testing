"""Break one vase and the crystals of one enemy portal with the client's hero; compare both copies.
Run after two_players.py."""
import math
import time

from alttester import AltDriver, By

from bot import chars, hp, SC, SENDER, ASM
from switch import CHEATS, walk

NO = ("Unity.Netcode.NetworkObject", "Unity.Netcode.Runtime")
BR = "Unity.BossRoom.Gameplay.GameplayObjects.Breakable"


def breakables(d):
    return {o.id: o for o in d.find_objects(By.COMPONENT, "Breakable")}


def broken(d, i):
    o = breakables(d).get(i)
    return "gone" if o is None else o.get_component_property(BR, "IsBroken", ASM)


def attack(client, i, seconds=90):
    sender = client.find_object(By.NAME, "PlayerAvatar1")
    skill = chars(client)["PlayerAvatar1"].get_component_property(SC, "CharacterClass.Skill1.ActionID.ID", ASM)
    end = time.time() + seconds
    while time.time() < end:
        o = breakables(client).get(i)
        if o is None or broken(client, i) is True:
            return True
        target = o.get_component_property(NO[0], "NetworkObjectId", NO[1])
        sender.call_component_method(SENDER, "RequestAction", ASM, parameters=[{"ID": skill}, 4, target])
        time.sleep(1.5)
    return False


if __name__ == "__main__":
    host = AltDriver(port=13000, app_name="BossHost", timeout=60)
    client = AltDriver(port=13000, app_name="BossClient", timeout=60)
    try:
        for d, method in ((host, "ToggleGodMode"), (client, "ToggleGodMode")):
            d.find_object(By.COMPONENT, "DebugCheatsManager").call_component_method(CHEATS, method, "Unity.BossRoom.DebugCheats", parameters=[])
            time.sleep(1)
        me = chars(client)["PlayerAvatar1"]
        every = sorted(breakables(client).values(), key=lambda o: math.hypot(o.worldX - me.worldX, o.worldZ - me.worldZ))
        print("breakables:", len(every))
        for o in every:
            print("   %-28s (%6.1f, %6.1f)" % (o.name, o.worldX, o.worldZ))
        portals = client.find_objects(By.COMPONENT, "EnemyPortal")
        print("portals:", [(p.name, round(p.worldX, 1), round(p.worldZ, 1)) for p in portals])
        results = []
        vase = next(o for o in every if "pot" in o.name.lower())
        ok = attack(client, vase.id)
        time.sleep(2)
        print("vase %s: broken by script %s | host %s client %s" % (vase.name, ok, broken(host, vase.id), broken(client, vase.id)))
        results.append(ok and broken(host, vase.id) == broken(client, vase.id))

        portal = min(portals, key=lambda p: math.hypot(p.worldX - me.worldX, p.worldZ - me.worldZ))
        crystals = sorted((o for o in breakables(client).values() if "crystal" in o.name.lower()),
                          key=lambda o: math.hypot(o.worldX - portal.worldX, o.worldZ - portal.worldZ))[:2]
        print("portal", portal.name, "crystals", [c.name for c in crystals])
        print("portal broken before: host %s" % broken(host, portal.id))
        for c in crystals:
            walk(client, "PlayerAvatar1", (c.worldX, 0.0, c.worldZ), 30)
            ok = attack(client, c.id)
            time.sleep(2)
            print("crystal %s: broken %s | host %s client %s | portal broken: host %s client %s" % (
                c.name, ok, broken(host, c.id), broken(client, c.id), broken(host, portal.id), broken(client, portal.id)))
            results.append(ok)
        spawner = host.find_object_at_coordinates if False else None
        results.append(broken(host, portal.id) is True and broken(client, portal.id) is True)
        client.get_png_screenshot("bossroom/out/break.png")
        count = lambda: len([k for k in chars(host) if not str(k).startswith("PlayerAvatar")])
        host.find_object(By.COMPONENT, "DebugCheatsManager").call_component_method(CHEATS, "KillAllEnemies", "Unity.BossRoom.DebugCheats", parameters=[])
        time.sleep(3)
        a = count()
        time.sleep(25)
        print("enemies on map right after kill: %d, 25 s later: %d" % (a, count()))
        print("RESULT break (vase, crystal, crystal, portal dormant):", results)
    finally:
        host.stop()
        client.stop()
