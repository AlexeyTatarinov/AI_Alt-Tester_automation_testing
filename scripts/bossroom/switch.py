"""Walk the client's hero to the transition-area floor switch; compare switch and door state in both copies.
Run after two_players.py."""
import math
import time

from alttester import AltDriver, By

from bot import chars, hp, move, SWITCH, DOOR, ASM

NEAR = (42.4, 0.0, 4.2)   # switch before the door
FAR = (37.8, 0.0, 34.8)   # switch behind the door
CHEATS = "Unity.BossRoom.DebugCheats.DebugCheatsManager"


def state(d):
    return ([d_.get_component_property(SWITCH, "IsSwitchedOn.Value", ASM) for d_ in d.find_objects(By.COMPONENT, "FloorSwitch")],
            [d_.get_component_property(DOOR, "IsOpen.Value", ASM) for d_ in d.find_objects(By.COMPONENT, "SwitchedDoor")])


def walk(d, name, point, seconds=70):
    end = time.time() + seconds
    while True:
        me = chars(d)[name]
        left = math.hypot(me.worldX - point[0], me.worldZ - point[2])
        if left < 0.7 or time.time() > end:
            time.sleep(1)
            print("  %s at (%.1f, %.1f), %.1f from target, hp %s" % (name, me.worldX, me.worldZ, left, hp(me)))
            return left < 0.7
        move(d, me, *point)
        time.sleep(2)


def show(label, host, client):
    h, c = state(host), state(client)
    print("%s: switches %s door %s, copies agree: %s" % (label, h[0], h[1], h == c))
    return h, h == c


if __name__ == "__main__":
    host = AltDriver(port=13000, app_name="BossHost", timeout=60)
    client = AltDriver(port=13000, app_name="BossClient", timeout=60)
    try:
        # Setup only: dev-build cheats, so enemies do not stop the walk.
        for d in (host, client):
            d.find_object(By.COMPONENT, "DebugCheatsManager").call_component_method(CHEATS, "ToggleGodMode", "Unity.BossRoom.DebugCheats", parameters=[])
            time.sleep(1)
        cheats = host.find_object(By.COMPONENT, "DebugCheatsManager")
        cheats.call_component_method(CHEATS, "KillAllEnemies", "Unity.BossRoom.DebugCheats", parameters=[])
        time.sleep(3)
        ok = walk(client, "PlayerAvatar1", NEAR)
        near, same1 = show("client on near switch", host, client)
        ok = ok and any(near[1])
        ok = walk(host, "PlayerAvatar0", FAR) and ok          # host goes through the open door
        both, same2 = show("host on far switch", host, client)
        ok = walk(client, "PlayerAvatar1", (NEAR[0] + 3, 0.0, NEAR[2])) and ok
        held, same3 = show("client left, host holds", host, client)
        ok = ok and any(held[1])
        ok = walk(host, "PlayerAvatar0", (FAR[0], 0.0, FAR[2] + 3)) and ok
        none, same4 = show("nobody on a switch", host, client)
        ok = ok and not any(none[1])
        client.get_png_screenshot("bossroom/out/switch.png")
        print("RESULT switch:", "PASS" if ok and same1 and same2 and same3 and same4 else "FAIL")
    finally:
        host.stop()
        client.stop()
