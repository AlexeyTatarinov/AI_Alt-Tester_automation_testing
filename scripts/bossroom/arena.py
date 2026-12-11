"""Clean test arena: portals off, all enemies dead, heroes teleported, one imp spawned and frozen; watch 60 s.
Run after two_players.py."""
import time

from alttester import AltDriver, By

from bot import chars, hp, flat, ASM
from popups import close_popups

CHEATS = "Unity.BossRoom.DebugCheats.DebugCheatsManager"
MOVEMENT = "Unity.BossRoom.Gameplay.GameplayObjects.Character.ServerCharacterMovement"
SC = "Unity.BossRoom.Gameplay.GameplayObjects.Character.ServerCharacter"


def cheat(host, name):
    host.find_object(By.COMPONENT, "DebugCheatsManager").call_component_method(CHEATS, name, "Unity.BossRoom.DebugCheats", parameters=[])
    time.sleep(1.5)


def put(host, o, x, z):
    o.call_component_method(MOVEMENT, "Teleport", ASM, parameters=[{"x": x, "y": 0.0, "z": z}])


def npcs(d):
    """Living non-player characters."""
    out = {}
    for k, o in chars(d).items():
        if not str(k).startswith("PlayerAvatar"):
            try:
                if hp(o) > 0:
                    out[k] = o
            except Exception:
                pass
    return out


def where(o):
    return "(%.1f, %.1f)" % (o.worldX, o.worldZ)


if __name__ == "__main__":
    host = AltDriver(port=13000, app_name="BossHost", timeout=60)
    client = AltDriver(port=13000, app_name="BossClient", timeout=60)
    try:
        started = time.time()
        for d in (host, client):
            close_popups(d)
        print("enemies at start:", len(npcs(host)))
        cheat(host, "TogglePortals")
        cheat(host, "KillAllEnemies")
        time.sleep(2)
        print("after portals off + kill all: host %d, client %d" % (len(npcs(host)), len(npcs(client))))
        for name, x in (("PlayerAvatar0", 4.0), ("PlayerAvatar1", 8.0)):
            put(host, chars(host)[name], x, 2.0)
        time.sleep(1.5)
        for name in ("PlayerAvatar0", "PlayerAvatar1"):
            print("teleport", name, "host", where(chars(host)[name]), "client", where(chars(client)[name]))
        before = set(npcs(host))
        cheat(host, "SpawnEnemy")
        new = [o for k, o in npcs(host).items() if k not in before]
        print("spawned:", [(o.name, where(o), hp(o)) for o in new])
        imp = new[0]
        imp.set_component_property(SC, "enabled", ASM, False)  # stops its AI; it can still be hit
        put(host, imp, 8.0, 8.0)
        time.sleep(1.5)
        key = next(k for k in npcs(host) if k not in before)
        first = npcs(host)[key]
        print("imp teleported: host", where(first), "client", [where(o) for o in npcs(client).values()])
        print("ready in %.0f s" % (time.time() - started), flush=True)
        heroes = [hp(chars(host)[n]) for n in ("PlayerAvatar0", "PlayerAvatar1")]
        for second in (20, 40, 60):
            time.sleep(20)
            now = npcs(host)
            me = now.get(key)
            print("%2d s: enemies %d, imp %s moved %.1f hp %s | heroes hp %s" % (
                second, len(now), where(me) if me else "gone", flat(me, first) if me else -1, hp(me) if me else None,
                [hp(chars(host)[n]) for n in ("PlayerAvatar0", "PlayerAvatar1")]), flush=True)
        print("heroes hp before watch", heroes)
        client.get_png_screenshot("out/arena.png")
    finally:
        host.stop()
        client.stop()
