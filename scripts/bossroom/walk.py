"""Two bots, no cheats: Rogue (host) and Mage (client) walk the dungeon, fight, break every portal crystal,
pass the switch door, and stop before the boss without waking it. Run after `two_players.py Rogue Mage`.

  python walk.py [start_waypoint]

Heroes get the same requests their own copy sends for player input: move (ServerSendCharacterInputRpc)
and skills (ClientInputSender.RequestAction). No cheats. Log: out/walk.log.
"""
import math
import sys
import time

from alttester import AltDriver, By
from alttester.exceptions import NotFoundException

from bot import chars, hp, move, flat, SC, SENDER, ASM
from break_helpers import BR
from popups import close_popups
from skills import pick
from stone import action_id
from switch import NEAR, FAR, DOOR, state

# The owner's own route through the level on 4 Dec (out/trail.log), thinned out.
ROUTE = [(4.9, -0.9), (3.2, -5.7), (4.6, -11.1), (1.9, -14.7), (-0.2, -19.1), (-2.8, -24.1), (4.3, -23.7),
         (11.9, -23.9), (17.9, -25.1), (23.9, -24.2), (28.3, -21.8), (35.5, -23.2), (38.9, -19.9), (36.3, -14.5),
         (35.0, -9.5), (32.6, -5.1), (36.0, 2.9),
         "DOOR",
         (37.4, 34.4), (54.1, 35.8), (70.1, 35.3), (79.5, 46.0), (83.2, 51.3), (79.5, 57.5), (88.1, 69.7),
         (89.6, 85.3), (88.3, 93.1), (90.5, 80.4), (98.3, 70.8), (113.0, 67.7), (117.4, 63.3), (128.1, 57.9),
         (134.1, 60.4), (124.0, 65.3), (129.7, 57.1), (123.1, 44.0), (130.8, 29.7), (134.6, 24.5), (136.2, 15.6),
         (128.8, 23.5), (122.4, 28.7), (126.6, 12.6), (113.8, 9.6), (96.8, 8.8), (94.8, 4.6), (90.1, -7.7)]
BOSS_KEEP = 16.0   # stop this far from the boss; its detect range is 6.5
FIGHT_R = 9.0      # enemies this close to a hero are fought
CRYSTAL_R = 28.0   # crystals this close to the Rogue are gone for before walking on
door_z = 12.6

host = AltDriver(port=13000, app_name="BossHost", timeout=60)
client = AltDriver(port=13000, app_name="BossClient", timeout=60)
for d in (host, client):
    close_popups(d)
ROGUE, MAGE = "PlayerAvatar0", "PlayerAvatar1"
OWNER = {ROGUE: host, MAGE: client}
log = open("out/walk.log", "a", encoding="utf-8")
started = time.time()
stats = {"faints": {ROGUE: 0, MAGE: 0}, "revives": 0, "heals": 0, "kills": 0, "crystals": set(), "portals": {}}


def say(*a):
    line = "%5.0fs %s" % (time.time() - started, " ".join(str(x) for x in a))
    print(line, flush=True)
    log.write(line + "\n")
    log.flush()


everyone_last = {}
revive_id = action_id(host, "ReviveActionPrototype")
mage0 = chars(client)[MAGE]
bolt = mage0.get_component_property(SC, "CharacterClass.Skill1.ActionID.ID", ASM)
heal = mage0.get_component_property(SC, "CharacterClass.Skill2.ActionID.ID", ASM)
top = {ROGUE: hp(chars(host)[ROGUE]), MAGE: hp(mage0)}
say("start: max hp", top, "| bolt", bolt, "heal", heal, "revive", revive_id)
last_heal = 0.0
was_down = {ROGUE: False, MAGE: False}


def nid(o):
    return o.get_component_property("Unity.Netcode.NetworkObject", "NetworkObjectId", "Unity.Netcode.Runtime")


def request(name, skill, target):
    OWNER[name].find_object(By.NAME, name).call_component_method(SENDER, "RequestAction", ASM, parameters=[{"ID": skill}, 4, nid(target)])


def go(name, x, z):
    me = chars(OWNER[name])[name]
    move(OWNER[name], me, x, 0.0, z)


def safe_hp(o):
    try:
        return hp(o)
    except NotFoundException:
        return 0


def boss_near(world, me):
    for k, o in world.items():
        if not str(k).startswith("Player") and "Boss" in o.name:
            return o, flat(me, o)
    return None, 999


def crystals():
    out = []
    for o in host.find_objects(By.COMPONENT, "Breakable"):
        if "Crystal" in o.name:
            try:
                if not o.get_component_property(BR, "IsBroken", ASM):
                    out.append(o)
            except NotFoundException:
                pass
    return out


def portals_report():
    for p in host.find_objects(By.COMPONENT, "EnemyPortal"):
        try:
            b = p.get_component_property(BR, "IsBroken", ASM)
        except Exception:
            b = "?"
        key = "%s(%.0f,%.0f)" % (p.name, p.worldX, p.worldZ)
        if stats["portals"].get(key) != b:
            stats["portals"][key] = b
            say("portal", key, "broken" if b is True else "ACTIVE" if b is False else b)


def turn(name, world, objective):
    """One decision for one hero. objective: a crystal object or None."""
    global last_heal
    me = world.get(name)
    if me is None:
        return
    mine = safe_hp(me)
    if mine <= 0:
        if not was_down[name]:
            was_down[name] = True
            stats["faints"][name] += 1
            say(name, "FAINTED")
        return
    if was_down[name]:
        was_down[name] = False
        say(name, "back on feet, hp", mine)
    friend_name = MAGE if name == ROGUE else ROGUE
    friend = world.get(friend_name)
    friend_hp = safe_hp(friend) if friend is not None else None
    if friend is not None and friend_hp <= 0:
        if flat(me, friend) > 1.8:
            go(name, friend.worldX, friend.worldZ)
        else:
            request(name, revive_id, friend)
            stats["revives"] += 1
        return
    if name == MAGE and time.time() - last_heal > 2.5:
        hurt = [(mine / top[MAGE], me)]
        if friend is not None:
            hurt.append((friend_hp / top[ROGUE], friend))
        share, who = min(hurt, key=lambda t: t[0])
        if share < 0.65:
            if flat(me, who) > 9:
                go(name, who.worldX, who.worldZ)
            else:
                request(name, heal, who)
                last_heal = time.time()
                stats["heals"] += 1
            return
    foes = sorted((o for k, o in world.items() if not str(k).startswith("Player") and "Boss" not in o.name and flat(me, o) < FIGHT_R),
                  key=lambda o: flat(me, o))
    target = None
    for o in foes[:4]:
        if safe_hp(o) > 0:
            target = o
            break
    if target is None and objective is not None:
        target = objective
    if target is None:
        return "free"
    reach = 8.0 if name == MAGE else 1.8
    if flat(me, target) > reach:
        go(name, target.worldX, target.worldZ)
    else:
        request(name, bolt if name == MAGE else pick(me, name), target)
    return "busy"


def step(objective, waypoint):
    """Both heroes act once; the free ones walk: the Rogue to the waypoint, the Mage behind the Rogue."""
    world = chars(host)
    r = turn(ROGUE, world, objective)
    m = turn(MAGE, world, objective)
    rogue, mage = world.get(ROGUE), world.get(MAGE)
    if r == "free" and waypoint is not None and mage is not None and safe_hp(mage) > 0:
        if flat(rogue, mage) < 7:
            go(ROGUE, *waypoint)
        # else wait for the Mage
    if m == "free" and rogue is not None and flat(mage, rogue) > 3.5:
        go(MAGE, rogue.worldX, rogue.worldZ)
    return world


def both_down(world):
    return all(safe_hp(world[n]) <= 0 for n in (ROGUE, MAGE) if n in world)


def pass_door():
    """Mage holds the near switch, Rogue walks through and holds the far one, Mage follows."""
    say("door: Mage to near switch, Rogue to far switch")
    end = time.time() + 240
    while time.time() < end:
        world = chars(host)
        m, r = world[MAGE], world[ROGUE]
        on_near = abs(m.worldX - NEAR[0]) < 1 and abs(m.worldZ - NEAR[2]) < 1
        if safe_hp(m) > 0 and turn(MAGE, world, None) == "free" and not on_near:
            go(MAGE, NEAR[0], NEAR[2])
        if r.worldZ < door_z + 2 or abs(r.worldX - FAR[0]) + abs(r.worldZ - FAR[2]) > 0.8:
            if turn(ROGUE, world, None) == "free":
                if on_near or r.worldZ > door_z + 2:
                    go(ROGUE, FAR[0], FAR[2])
                else:
                    go(ROGUE, NEAR[0] - 3, NEAR[2] + 2)
        else:
            break
        time.sleep(0.4)
    say("door: Rogue on far switch:", abs(r.worldX - FAR[0]) + abs(r.worldZ - FAR[2]) < 1.5, "| switches/door", state(host))
    end = time.time() + 120
    while time.time() < end:
        world = chars(host)
        m, r = world[MAGE], world[ROGUE]
        if m.worldZ > door_z + 3:
            break
        if abs(r.worldX - FAR[0]) + abs(r.worldZ - FAR[2]) > 0.8:
            go(ROGUE, FAR[0], FAR[2])  # holds the switch even when hit
        if turn(MAGE, world, None) == "free":
            go(MAGE, FAR[0] + 2, FAR[2] - 4)
        time.sleep(0.4)
    say("door: Mage through:", chars(host)[MAGE].worldZ > door_z + 3)


def main(first):
    i = first
    last_pos, last_move = None, time.time()
    seen_doors = set()
    while i < len(ROUTE):
        wp = ROUTE[i]
        if wp == "DOOR":
            pass_door()
            i += 1
            continue
        try:
            world = chars(host)
            rogue = world[ROGUE]
            boss, dist = boss_near(world, rogue)
            if boss is not None and dist < BOSS_KEEP + 6:
                say("BOSS seen at (%.0f, %.0f), %.1f m from Rogue: stop here" % (boss.worldX, boss.worldZ, dist))
                return "boss"
            left = [c for c in crystals() if flat(rogue, c) < CRYSTAL_R]
            if boss is not None:
                left = [c for c in left if flat(boss, c) > BOSS_KEEP]
            objective = min(left, key=lambda c: flat(rogue, c)) if left else None
            world = step(objective, None if objective is not None else wp)
            if both_down(world):
                say("BOTH HEROES DOWN at waypoint", i, wp)
                return "wipe"
            rogue = world[ROGUE]
            if objective is None and math.hypot(rogue.worldX - wp[0], rogue.worldZ - wp[1]) < 2.5:
                say("waypoint", i, wp, "| hp rogue %s mage %s" % (safe_hp(rogue), safe_hp(world[MAGE])))
                i += 1
            pos = (round(rogue.worldX), round(rogue.worldZ))
            if pos != last_pos:
                last_pos, last_move = pos, time.time()
            elif time.time() - last_move > 25 and objective is None:
                say("stuck at", pos, "-> skip waypoint", i, wp)
                i += 1
                last_move = time.time()
            for o in host.find_objects(By.COMPONENT, "SwitchedDoor") + host.find_objects(By.COMPONENT, "FloorSwitch"):
                key = (o.name, round(o.worldX), round(o.worldZ))
                if key not in seen_doors:
                    seen_doors.add(key)
                    say("seen", key)
            for c in host.find_objects(By.COMPONENT, "Breakable"):
                if "Crystal" in c.name and c.get_component_property(BR, "IsBroken", ASM):
                    k = (c.name, round(c.worldX), round(c.worldZ))
                    if k not in stats["crystals"]:
                        stats["crystals"].add(k)
                        say("crystal broken", k)
            portals_report()
        except (NotFoundException, KeyError):
            pass
        time.sleep(0.35)
    return "route end"


if __name__ == "__main__":
    try:
        result = main(int(sys.argv[1]) if len(sys.argv) > 1 else 0)
        world = chars(host)
        say("RESULT", result, "| time %.0f s" % (time.time() - started), "| hp rogue %s mage %s" % (safe_hp(world[ROGUE]), safe_hp(world[MAGE])),
            "| faints", stats["faints"], "| revives", stats["revives"], "| heals", stats["heals"],
            "| crystals broken", len(stats["crystals"]), "| portals", stats["portals"])
        host.get_png_screenshot("out/walk_host.png")
        client.get_png_screenshot("out/walk_client.png")
    finally:
        host.stop()
        client.stop()
