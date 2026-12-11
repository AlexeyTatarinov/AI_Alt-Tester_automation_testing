"""AltTester-driven partner bot for Boss Room. Run after two_players.py (both copies already in the dungeon).

  python bot.py checks                 movement, floor switch + door, in both copies
  python bot.py bot easy|normal|hard   the client's hero hunts enemies for 60 s

The bot calls game methods (move RPC, RequestAction); it does not press mouse or keys.
Difficulty = reaction time and the share of attacks it really makes.
"""
import math
import random
import sys
import time

from alttester import AltDriver, By
from alttester.exceptions import NotFoundException

ASM = "Unity.BossRoom.Gameplay"
SC = "Unity.BossRoom.Gameplay.GameplayObjects.Character.ServerCharacter"
HP = "Unity.BossRoom.Gameplay.GameplayObjects.NetworkHealthState"
SENDER = "Unity.BossRoom.Gameplay.UserInput.ClientInputSender"
SWITCH = "Unity.BossRoom.Gameplay.GameplayObjects.FloorSwitch"
DOOR = "Unity.BossRoom.Gameplay.GameplayObjects.SwitchedDoor"
LEVELS = {"easy": (1.5, 0.3), "normal": (0.8, 0.6), "hard": (0.3, 0.95)}  # reaction s, hit share


def flat(a, b):
    return math.hypot(a.worldX - b.worldX, a.worldZ - b.worldZ)


def chars(d):
    return {o.name if o.name.startswith("PlayerAvatar") else o.id: o
            for o in d.find_objects(By.COMPONENT, "ServerCharacter")}


def hp(o):
    return o.get_component_property(HP, "HitPoints.Value", ASM)


def move(d, hero, x, y, z):
    hero.call_component_method(SC, "ServerSendCharacterInputRpc", ASM, parameters=[{"x": x, "y": y, "z": z}])


def checks(host, client):
    results = []
    me = chars(client)["PlayerAvatar1"]
    start = (me.worldX, me.worldZ)
    move(client, me, me.worldX + 4, me.worldY, me.worldZ - 4)
    time.sleep(4)
    a, b = chars(client)["PlayerAvatar1"], chars(host)["PlayerAvatar1"]
    walked = math.hypot(a.worldX - start[0], a.worldZ - start[1])
    print("move: walked %.1f, copies differ by %.2f" % (walked, flat(a, b)))
    results.append(walked > 2 and flat(a, b) < 0.5)

    switches = client.find_objects(By.COMPONENT, "FloorSwitch")
    me = chars(client)["PlayerAvatar1"]
    print("floor switches:", [(s.name, round(flat(me, s), 1)) for s in switches])

    def state(d):
        return ([s.get_component_property(SWITCH, "IsSwitchedOn.Value", ASM) for s in d.find_objects(By.COMPONENT, "FloorSwitch")],
                [s.get_component_property(DOOR, "IsOpen.Value", ASM) for s in d.find_objects(By.COMPONENT, "SwitchedDoor")])

    print("before: host", state(host), "client", state(client))
    for s in sorted(switches, key=lambda s: flat(me, s)):
        move(client, me, s.worldX, s.worldY, s.worldZ)
        for _ in range(20):
            time.sleep(1)
            me = chars(client)["PlayerAvatar1"]
            if flat(me, s) < 0.7:
                break
        time.sleep(1)
        print("at %s, distance %.1f: host %s client %s" % (s.name, flat(me, s), state(host), state(client)))
        if any(state(host)[0]):
            results.append(state(host) == state(client) and any(state(host)[1]))
            break
    else:
        print("no switch pressed")
        results.append(False)
    print("RESULT checks (move, switch):", results)


def bot(host, client, level, seconds=60):
    delay, share = LEVELS[level]
    sender = client.find_object(By.NAME, "PlayerAvatar1")
    me = chars(client)["PlayerAvatar1"]
    skill = me.get_component_property(SC, "CharacterClass.Skill1.ActionID.ID", ASM)
    kind = me.get_component_property(SC, "CharacterClass.CharacterType", ASM)
    reach = 7.0 if str(kind) in ("Archer", "Mage", "1", "2") else 1.8
    my_start = hp(me)
    print("bot:", level, "class", kind, "hp", my_start)
    attacks = skipped = 0
    hurt = {}
    end = time.time() + seconds
    while time.time() < end:
        try:
            everyone = chars(client)
            me = everyone.pop("PlayerAvatar1")
            if hp(me) <= 0:
                print("bot fainted")
                break
            foes = sorted((o for k, o in everyone.items() if not str(k).startswith("PlayerAvatar")), key=lambda o: flat(me, o))
            foe = next((o for o in foes[:4] if hp(o) > 0), None)
            if foe is None:
                print("no enemies left nearby")
                break
            now = hp(foe)
            hurt.setdefault(foe.id, [now, now])[1] = now
            if flat(me, foe) > reach:
                move(client, me, foe.worldX, foe.worldY, foe.worldZ)
            elif random.random() < share:
                target = foe.get_component_property(SC, "NetworkObjectId", ASM)
                sender.call_component_method(SENDER, "RequestAction", ASM, parameters=[{"ID": skill}, 4, target])  # 4 = UI
                attacks += 1
            else:
                skipped += 1
            time.sleep(delay)
        except NotFoundException:
            continue  # an enemy despawned between two requests
    time.sleep(2)
    mine = (hp(chars(host)["PlayerAvatar1"]), hp(chars(client)["PlayerAvatar1"]))
    left = {k: o for k, o in chars(client).items()}
    damage = sum(first - (hp(left[i]) if i in left else 0) for i, (first, _) in hurt.items())
    print("attacks %d, skipped %d, damage to enemies %d" % (attacks, skipped, damage))
    print("bot hp %d -> host sees %d, client sees %d" % (my_start, mine[0], mine[1]))


if __name__ == "__main__":
    host = AltDriver(port=13000, app_name="BossHost", timeout=60)
    client = AltDriver(port=13000, app_name="BossClient", timeout=60)
    try:
        if sys.argv[1] == "checks":
            checks(host, client)
        else:
            bot(host, client, sys.argv[2])
    finally:
        host.stop()
        client.stop()
