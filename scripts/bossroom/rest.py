"""Revive, and each class against a crystal and a pot.

  two_players.py Mage Rogue  && rest.py revive
  two_players.py <Class> Mage && rest.py break mage|rogue|archer|tank
"""
import sys
import time

from alttester import By

from classes import *
from break_helpers import breakables, BR
from stone import action_id

NETHP = "Unity.BossRoom.Gameplay.GameplayObjects.NetworkHealthState"


def revive(a):
    rev = action_id(a.host, "ReviveActionPrototype")
    top = a.max[ALLY]

    def state(name):
        life = a.both(name, LIFE, "LifeState.Value")
        return "life %s hp %s" % (life, a.both(name, HP, "HitPoints.Value"))

    def setup(distance=2.0):
        for d, n in ((a.host, MAGE), (a.host, ALLY)):
            if str(hero(d, n).get_component_property(LIFE, "LifeState.Value", ASM)) != "0":
                hero(d, n).call_component_method(SC, "Revive", ASM, parameters=[None, 5000])
        a.ready(4 - distance, ally=(4.0, 2.0))

    def down(name):
        hero(a.host, name).call_component_method(SC, "ReceiveHP", ASM, parameters=[None, -5000])
        time.sleep(2)

    def report(label, name):
        print("%-55s %s" % (label, state(name)), flush=True)

    print("life: 0 = alive, 1 = fainted; values host/client")
    setup()
    down(ALLY)
    report("V0 ally knocked down", ALLY)
    a.cast(rev, nid(hero(a.host, ALLY)), 4)
    report("V1 revive from 2 m (alive, hp 400)", ALLY)
    setup()
    set_hp(hero(a.host, ALLY), 500)
    a.cast(rev, nid(hero(a.host, ALLY)), 4)
    report("V2 revive a standing ally at 500 (unchanged)", ALLY)
    setup(8)
    down(ALLY)
    start = hero(a.host, MAGE)
    a.cast(rev, nid(hero(a.host, ALLY)), 6)
    print("   walked %.1f" % flat(start, hero(a.host, MAGE)))
    report("V3 revive from 8 m (walks in, alive)", ALLY)
    setup()
    down(ALLY)
    a.request(rev, nid(hero(a.host, ALLY)))
    time.sleep(0.4)
    a.hit(MAGE, 10)
    time.sleep(3)
    report("V4 reviver hit during 1 s wind-up (stays down)", ALLY)
    setup()
    down(MAGE)
    a.cast(a.s1, nid(hero(a.host, ALLY)), 3)
    report("V5 fainted hero before being revived", MAGE)
    a.client.find_object(By.NAME, ALLY).call_component_method(
        SENDER, "RequestAction", ASM, parameters=[{"ID": rev}, 4, nid(hero(a.client, MAGE))])
    time.sleep(5)
    report("V6 client player revives the host (alive, hp 400)", MAGE)


def breakable(a, klass):
    skills = {"mage": (("bolt", a.s1), ("heal", a.s2)), "rogue": (("shiv", a.s1), ("dash", a.s2)),
              "archer": (("shot", a.s1), ("charged", a.s2), ("volley", "volley")), "tank": (("hammer", a.s1),)}[klass]
    cheat(a.host, "ToggleGodMode")
    for word, spot in (("crystal", (41.7, -17.0)), ("pot", (46.7, -17.4))):
        a.place(MAGE, spot[0] - 4, spot[1])
        time.sleep(4)
        cheat(a.host, "KillAllEnemies")
        found = [o for o in breakables(a.host).values() if word in o.name.lower()]
        key = min(found, key=lambda o: abs(o.worldX - spot[0]) + abs(o.worldZ - spot[1])).id

        def obj(d):
            return breakables(d)[key]

        def value():
            return "/".join(str(obj(d).get_component_property(NETHP, "HitPoints.Value", ASM)) for d in (a.host, a.client))

        for name, action in skills:
            obj(a.host).call_component_method(BR, "Unbreak", ASM, parameters=[])
            o = obj(a.host)
            for dx, dz in ((-3, 0), (0, -3), (0, 3), (3, 0)):
                a.place(MAGE, o.worldX + dx, o.worldZ + dz)
                time.sleep(2.5)
                before, me = value(), hero(a.host, MAGE)
                target = nid(obj(a.host))
                if action == "volley":
                    data = {"ActionID": {"ID": a.s3}, "Position": {"x": o.worldX, "y": 0.0, "z": o.worldZ}, "ShouldQueue": False}
                    hero(a.host, MAGE).call_component_method(SC, "ServerPlayActionRpc", ASM, parameters=[data])
                    time.sleep(4)
                elif name == "charged":
                    a.hold(action, 1.6, target)
                else:
                    a.cast(action, target, 3.5)
                after = value()
                if after != before or name == "heal":
                    break
            print("%-7s on %-7s hp %s -> %s (from %.1f m, %s)" % (
                name, word, before, after, flat(me, obj(a.host)), obj(a.host).name), flush=True)
            time.sleep(1)


if __name__ == "__main__":
    run = Run()
    try:
        if sys.argv[1] == "revive":
            revive(run)
        else:
            breakable(run, sys.argv[2])
    finally:
        run.close()
