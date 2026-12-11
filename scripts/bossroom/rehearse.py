"""Two bots, no cheats: break both crystals, clear the first room, pass the door together.
The door stage runs the real partner.py for the host; this script plays the owner on the client. Run after two_players.py."""
import math
import sys
import time

from alttester import AltDriver, By
from alttester.exceptions import NotFoundException

from bot import chars, hp, move, flat, SC, SENDER, ASM
from switch import NEAR, FAR, DOOR, state, walk
from stone import action_id
from break_helpers import breakables, broken
from popups import close_popups
from skills import pick
from partner import Partner

host = AltDriver(port=13000, app_name="BossHost", timeout=60)
client = AltDriver(port=13000, app_name="BossClient", timeout=60)
for d in (host, client):
    close_popups(d)
door_z = 12.6  # InteractiveBossDoor; its subscene loads only when a hero comes near
print("door z", round(door_z, 1))
if "god" in sys.argv:  # dev-build cheat, both heroes: the bots lose the fight without it
    for d in (host, client):
        d.find_object(By.COMPONENT, "DebugCheatsManager").call_component_method(
            "Unity.BossRoom.DebugCheats.DebugCheatsManager", "ToggleGodMode", "Unity.BossRoom.DebugCheats", parameters=[])
        time.sleep(1)
    print("GOD MODE on for both heroes")
HEROES = ((host, "PlayerAvatar0"), (client, "PlayerAvatar1"))


def foes(everyone):
    return [o for k, o in everyone.items() if not str(k).startswith("PlayerAvatar") and o.worldZ < door_z - 2]


def alive():
    out = []
    for o in foes(chars(host)):
        try:
            if hp(o) > 0:
                out.append(o)
        except NotFoundException:
            pass  # despawned between two requests
    return out


def request(d, name, skill, target):
    d.find_object(By.NAME, name).call_component_method(SENDER, "RequestAction", ASM, parameters=[{"ID": skill}, 4, target])


def hero_turn(d, name, crystal=None):
    """One decision for one hero: revive a fainted friend, else hit the crystal, else the nearest enemy."""
    everyone = chars(d)
    me = everyone[name]
    if hp(me) <= 0:
        return
    friend = everyone.get("PlayerAvatar1" if name == "PlayerAvatar0" else "PlayerAvatar0")
    if friend is not None and hp(friend) <= 0:
        target, skill = friend, action_id(d, "ReviveActionPrototype")
    else:
        skill = me.get_component_property(SC, "CharacterClass.Skill1.ActionID.ID", ASM)
        if crystal is not None:
            target = breakables(d).get(crystal)
        else:
            near = sorted((o for o in foes(everyone)), key=lambda o: flat(me, o))
            target = next((o for o in near[:4] if hp(o) > 0), None)  # NotFound is caught by fight()
    if target is None:
        return
    if flat(me, target) > 2.0:
        move(d, me, target.worldX, 0.0, target.worldZ)
    else:
        if target is not friend or friend is None or hp(friend) > 0:
            skill = pick(me, name)
        request(d, name, skill, target.get_component_property("Unity.Netcode.NetworkObject", "NetworkObjectId", "Unity.Netcode.Runtime"))


def team():
    return "hp host %s client %s" % tuple(hp(chars(host)[n]) for _, n in HEROES)


def fight(until, seconds, crystal=None):
    end = time.time() + seconds
    while time.time() < end:
        if until():
            return True
        for d, name in HEROES:
            try:
                hero_turn(d, name, crystal)
            except NotFoundException:
                pass
        if all(hp(chars(host)[n]) <= 0 for _, n in HEROES):
            print("both heroes fainted")
            return False
        time.sleep(0.5)
    return until()


if "mobs" not in sys.argv and "door" not in sys.argv:  # "mobs": crystals already broken in this game
    portal = host.find_object(By.COMPONENT, "EnemyPortal")
    crystals = [o for o in breakables(host).values() if "crystal" in o.name.lower()]
    crystals.sort(key=lambda o: math.hypot(o.worldX - 8, o.worldZ - 2))
    print("enemies in first room at start:", len(alive()), "|", team())
    for c in crystals:
        ok = fight(lambda: broken(host, c.id) is True, 300, crystal=c.id)
        print("crystal %s broken: %s (host %s client %s) | enemies %d | %s" % (c.name, ok, broken(host, c.id), broken(client, c.id), len(alive()), team()), flush=True)
        if not ok:
            break
    print("portal broken: host %s client %s" % (broken(host, portal.id), broken(client, portal.id)))
if "door" in sys.argv:  # door stage only
    cleared = False
else:
    cleared = fight(lambda: not alive(), 600)
left = [(o.name, round(o.worldX), round(o.worldZ), hp(o)) for o in alive()]
print("room cleared:", cleared, "left:", len(left), left[:8], "|", team(), flush=True)
time.sleep(5)
print("enemies in first room 5 s later:", len(alive()))
client.get_png_screenshot("out/cleared.png")

partner = Partner(host)  # same code as the live partner, stepped here on the host's driver


def pump(seconds, until=lambda: False):
    end = time.time() + seconds
    while time.time() < end and not until():
        try:
            partner.step()
        except NotFoundException:
            pass
        time.sleep(0.3)


def host_off_far():
    h = chars(host)["PlayerAvatar0"]
    return math.hypot(h.worldX - FAR[0], h.worldZ - FAR[2])


try:
    started = time.time()
    walk(client, "PlayerAvatar1", NEAR)
    pump(90, lambda: host_off_far() < 0.8)
    print("partner on far switch after %.0f s:" % (time.time() - started), state(host), flush=True)
    pump(5)
    print("owner still on near, 5 s later:", state(host), "partner distance to switch %.1f" % host_off_far())
    stayed, shut = True, False
    end = time.time() + 90
    while time.time() < end and chars(client)["PlayerAvatar1"].worldZ <= door_z + 2:
        stayed = stayed and host_off_far() < 1.5
        shut = shut or not any(state(host)[1])
        move(client, chars(client)["PlayerAvatar1"], FAR[0], 0.0, FAR[2] - 6)
        pump(1)
    through = chars(client)["PlayerAvatar1"].worldZ > door_z + 2
    print("owner through the door:", through, "| partner stayed on switch meanwhile:", stayed, "| door seen closed:", shut)
    pump(10)
    h = chars(host)["PlayerAvatar0"]
    print("after: partner at (%.1f, %.1f), %s" % (h.worldX, h.worldZ, team()))
    client.get_png_screenshot("out/through.png")
    print("RESULT door:", "PASS" if through and stayed and not shut else "FAIL")
finally:
    host.stop()
    client.stop()
