"""Rogue / Archer / Tank ability checks. The tested class hosts, a Mage is the ally:

  python two_players.py Rogue Mage && python classes.py rogue   (same for archer, tank)
Numbers are printed as host/client. The boss is used where damage exceeds an imp's 15 hp; it is never killed.
"""
import sys
import time

from abilities import *

AXIS_Z = 2.0  # the line z=2 going to -x from (4, 2) is clear for at least 13 m
RELEASE = 5   # SkillTriggerStyle.UIRelease


class Run(Arena):
    def __init__(self):
        super().__init__()
        me = hero(self.host, MAGE)
        self.s1, self.s2 = self.bolt, self.heal
        try:
            self.s3 = me.get_component_property(SC, "CharacterClass.Skill3.ActionID.ID", ASM)
        except Exception:
            self.s3 = None
        cheat(self.host, "KillAllEnemies")
        time.sleep(2)
        self.boss = None
        self.target = None  # key of the current enemy

    def request(self, action, target=0, style=4):
        self.host.find_object(By.NAME, MAGE).call_component_method(
            SENDER, "RequestAction", ASM, parameters=[{"ID": action}, style, target])

    def hold(self, action, seconds, target=0, wait=3.0):
        self.request(action, target)
        time.sleep(seconds)
        self.request(action, target, RELEASE)
        time.sleep(wait)

    def hit(self, name, amount=100):
        hero(self.host, name).call_component_method(SC, "ReceiveHP", ASM, parameters=[None, -amount])

    def both(self, name, component, prop):
        return "/".join(str(hero(d, name).get_component_property(component, prop, ASM)) for d in (self.host, self.client))

    def foe_hp(self):
        a, b = self.foe(self.host, self.target), self.foe(self.client)
        return hp(a) if a else 0, hp(b) if b else 0

    def foe_id(self):
        return nid(self.foe(self.host, self.target))

    def new_imp(self, x, z=AXIS_Z):
        cheat(self.host, "KillAllEnemies")
        time.sleep(2)
        self.target = self.imp(x, z)

    def new_boss(self, x=4.0, z=AXIS_Z):
        if self.boss is None:
            cheat(self.host, "KillAllEnemies")
            time.sleep(2)
            self.boss = self.imp(x, z, kind="SpawnBoss")
        self.target = self.boss
        put(self.host, self.foe(self.host, self.boss), x, z)
        time.sleep(1)

    def ready(self, hero_x, ally=(4.0, 6.0)):
        self.place(MAGE, hero_x, AXIS_Z)
        self.place(ALLY, *ally)
        for n in (MAGE, ALLY):
            set_hp(hero(self.host, n), self.max[n])
        time.sleep(2)

    def check(self, label, act):
        before = (self.foe_hp(), self.both(MAGE, HP, "HitPoints.Value"), self.both(ALLY, HP, "HitPoints.Value"))
        start = hero(self.host, MAGE)
        act()
        after = (self.foe_hp(), self.both(MAGE, HP, "HitPoints.Value"), self.both(ALLY, HP, "HitPoints.Value"))
        end = hero(self.host, MAGE)
        print("%-52s enemy %s/%s -> %s/%s | self %s -> %s | ally %s -> %s | walked %.1f" % (
            (label,) + before[0] + after[0] + (before[1], after[1], before[2], after[2], flat(start, end))), flush=True)


def rogue(a):
    shiv, dash, sneak = a.s1, a.s2, a.s3
    a.new_imp(4)
    a.ready(0.5)
    a.check("R1 shiv on imp from 3.5 m (15, walks in)", lambda: a.cast(shiv, a.foe_id(), 3))
    a.new_imp(4)
    a.ready(0.5)
    a.check("R2 shiv on ally (nothing)", lambda: a.cast(shiv, nid(hero(a.host, ALLY)), 4))
    a.ready(0.5)
    a.check("R3 shiv on self (nothing)", lambda: a.cast(shiv, nid(hero(a.host, MAGE)), 3))

    def stealth(label):
        print("%-52s stealthy h/c: %s" % (label, a.both(MAGE, SC, "IsStealthy.Value")), flush=True)

    a.ready(-6)
    a.cast(sneak, 0, 2.5)
    stealth("R4 sneak, 2.5 s later (True)")
    time.sleep(10)
    stealth("R5 sneak, 12 s later (still True)")
    a.hit(MAGE, 10)
    time.sleep(1.5)
    stealth("R6 after being hit (False)")
    a.cast(sneak, 0, 0.3)
    a.hit(MAGE, 10)
    time.sleep(2.5)
    stealth("R7 hit during 1 s wind-up (False)")
    a.new_boss()
    a.ready(2.5)
    a.cast(sneak, 0, 2.5)
    stealth("R8 before attack (True)")
    a.check("R9 shiv on boss from stealth (-15)", lambda: a.cast(shiv, a.foe_id(), 2.5))
    stealth("R10 after attack (False)")
    for i in (1, 2):
        a.check("R11.%d shiv on boss (-15)" % i, lambda: a.cast(shiv, a.foe_id(), 2.5))
    for d in (8, 12):
        a.new_boss()
        a.ready(4 - d)
        a.check("R12 dash to boss from %d m (-30)" % d, lambda: a.cast(dash, a.foe_id(), 3))
    a.new_boss()
    a.ready(-5)

    def twice():
        a.cast(dash, a.foe_id(), 1.2)  # dash lasts 1 s, reuse 2 s
        a.place(MAGE, -5, AXIS_Z)
        time.sleep(0.2)
        a.cast(dash, a.foe_id(), 3)

    a.check("R13 two dashes 1.5 s apart (reuse 2 s: only -30)", twice)
    a.ready(-5, ally=(-1.0, AXIS_Z))
    a.check("R14 dash targeting ally (no damage to ally)", lambda: a.cast(dash, nid(hero(a.host, ALLY)), 3))

    def hit_in_dash():
        a.request(dash, a.foe_id())
        time.sleep(0.4)
        a.hit(MAGE)
        time.sleep(2.5)

    a.new_boss()
    a.ready(-5)
    a.check("R15 100 damage during dash (invulnerable)", hit_in_dash)
    a.check("R16 100 damage after dash (-100)", lambda: (a.hit(MAGE), time.sleep(1.5)))


def archer(a):
    shot, charged, volley = a.s1, a.s2, a.s3
    a.new_imp(4)
    a.ready(-4)
    a.check("A1 shot on imp (-5)", lambda: a.cast(shot, a.foe_id(), 3))
    a.ready(-4)
    a.check("A2 shot on ally (nothing)", lambda: a.cast(shot, nid(hero(a.host, ALLY)), 3))
    a.new_boss()
    a.ready(-4)
    for i in (1, 2, 3):
        a.check("A3.%d shot on boss (-5)" % i, lambda: a.cast(shot, a.foe_id(), 3))
    a.ready(-6, ally=(-1.0, AXIS_Z))
    a.check("A4 shot with ally in the line (boss -5, ally same)", lambda: a.cast(shot, a.foe_id(), 3))
    a.ready(-4)
    for seconds, want in ((0.1, 5), (0.6, 10), (1.6, 15)):
        a.check("A5 charged, held %.1f s (about -%d)" % (seconds, want), lambda s=seconds: a.hold(charged, s, a.foe_id()))

    def interrupted():
        a.request(charged, a.foe_id())
        time.sleep(0.4)
        a.hit(MAGE, 10)
        time.sleep(0.3)
        a.request(charged, a.foe_id(), RELEASE)
        time.sleep(3)

    a.check("A6 charged, hit while charging (no arrow)", interrupted)

    def rain(x, z):
        data = {"ActionID": {"ID": volley}, "Position": {"x": x, "y": 0.0, "z": z}, "ShouldQueue": False}
        hero(a.host, MAGE).call_component_method(SC, "ServerPlayActionRpc", ASM, parameters=[data])
        time.sleep(4)

    a.ready(-4)
    a.check("A7 volley on boss (-7)", lambda: rain(4, AXIS_Z))
    a.check("A8 volley centre 3 m from boss (radius 4: -7)", lambda: rain(1, AXIS_Z))
    a.check("A9 volley centre 7 m from boss (nothing)", lambda: rain(-3, AXIS_Z))
    a.ready(-4, ally=(4.0, 3.5))
    a.check("A10 volley with ally inside (ally unhurt)", lambda: rain(4, AXIS_Z))
    a.place(MAGE, 4, -30)
    time.sleep(2)
    where_now = hero(a.host, MAGE)
    print("archer moved to", where(where_now), flush=True)
    a.check("A11 volley asked from beyond range 20 (nothing)", lambda: rain(4, AXIS_Z))


def tank(a):
    hammer, aura = a.s1, a.s2
    a.new_imp(4)
    a.ready(0.5)
    a.check("T1 hammer on imp (-10)", lambda: a.cast(hammer, a.foe_id(), 3))
    a.ready(0.5)
    a.check("T2 hammer on ally (nothing)", lambda: a.cast(hammer, nid(hero(a.host, ALLY)), 4))
    a.new_boss()
    a.ready(1.5)
    for i in (1, 2, 3):
        a.check("T3.%d hammer on boss (-10)" % i, lambda: a.cast(hammer, a.foe_id(), 2.5))
    a.new_boss()

    def guarded(label, seconds, after=0.5, who=MAGE):
        a.ready(-6, ally=(-4.0, AXIS_Z))

        def act():
            if seconds is not None:
                a.hold(aura, seconds, 0, after)
            a.hit(who)
            time.sleep(1.5)

        a.check(label, act)
        time.sleep(6)

    guarded("T4 no shield, 100 damage (-100)", None)
    guarded("T5 shield tapped 0.1 s (about -50)", 0.1)
    guarded("T6 shield held 0.5 s (about -37)", 0.5)
    guarded("T7 shield held full 1.5 s (0)", 1.5)
    guarded("T8 100 damage 6 s after full shield (-100)", 1.5, 6.0)
    guarded("T9 ally next to full shield is hit (observe)", 1.5, who=ALLY)


if __name__ == "__main__":
    run = Run()
    try:
        {"rogue": rogue, "archer": archer, "tank": tank}[sys.argv[1]](run)
    finally:
        run.close()
