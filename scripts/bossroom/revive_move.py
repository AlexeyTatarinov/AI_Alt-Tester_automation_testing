"""Revive wind-up: the reviver walks away (should cancel) and, again, takes a hit (does not cancel in code)."""
from classes import *
from stone import action_id
from bot import move

a = Run()
try:
    rev = action_id(a.host, "ReviveActionPrototype")
    for label, disturb in (("walks away", lambda: move(a.host, hero(a.host, MAGE), 0.0, 0.0, 2.0)),
                           ("is hit", lambda: a.hit(MAGE, 10))):
        for i in (1, 2):
            if str(hero(a.host, ALLY).get_component_property(LIFE, "LifeState.Value", ASM)) != "0":
                hero(a.host, ALLY).call_component_method(SC, "Revive", ASM, parameters=[None, 5000])
            a.ready(2, ally=(4.0, 2.0))
            hero(a.host, ALLY).call_component_method(SC, "ReceiveHP", ASM, parameters=[None, -5000])
            time.sleep(2)
            mine = hp(hero(a.host, MAGE))
            a.request(rev, nid(hero(a.host, ALLY)))
            time.sleep(0.4)
            disturb()
            time.sleep(3)
            print("reviver %-10s try %d: ally life h/c %s | reviver hp %s -> %s" % (
                label, i, a.both(ALLY, LIFE, "LifeState.Value"), mine, hp(hero(a.host, MAGE))), flush=True)
finally:
    a.close()
