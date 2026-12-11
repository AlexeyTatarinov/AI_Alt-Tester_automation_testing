"""Ability checks on a clean arena. Host = Mage, client = Rogue (python two_players.py Mage Rogue).

  python abilities.py tool    reliability of scripted casts (Magic Bolt on a frozen imp)
  python abilities.py mage    Magic Bolt and Healing Touch
Every number is read from both copies: "h" = host, "c" = client.
"""
import sys
import time

from alttester import AltDriver, By

from arena import cheat, put, npcs, where, SC
from bot import chars, hp, flat, SENDER, ASM, HP
from popups import close_popups

NET = ("Unity.Netcode.NetworkObject", "NetworkObjectId", "Unity.Netcode.Runtime")
LIFE = "Unity.BossRoom.Gameplay.GameplayObjects.NetworkLifeState"
MAGE, ALLY = "PlayerAvatar0", "PlayerAvatar1"


def nid(o):
    return o.get_component_property(*NET)


def hero(d, name):
    return chars(d)[name]


def set_hp(o, value):
    o.set_component_property(HP, "HitPoints.Value", ASM, value)


class Arena:
    def __init__(self):
        self.host = AltDriver(port=13000, app_name="BossHost", timeout=60)
        self.client = AltDriver(port=13000, app_name="BossClient", timeout=60)
        for d in (self.host, self.client):
            close_popups(d)
        if npcs(self.host):
            cheat(self.host, "TogglePortals")
            cheat(self.host, "KillAllEnemies")
            time.sleep(2)
        me = hero(self.host, MAGE)
        self.bolt = me.get_component_property(SC, "CharacterClass.Skill1.ActionID.ID", ASM)
        self.heal = me.get_component_property(SC, "CharacterClass.Skill2.ActionID.ID", ASM)
        self.max = {n: hero(self.host, n).get_component_property(SC, "CharacterClass.BaseHP.Value", ASM) for n in (MAGE, ALLY)}
        self.place(MAGE, 4, 2)
        self.place(ALLY, 8, 2)
        time.sleep(1)

    def place(self, name, x, z):
        put(self.host, hero(self.host, name), x, z)

    def imp(self, x, z, health=None, kind="SpawnEnemy"):
        before = set(npcs(self.host))
        cheat(self.host, kind)
        key = next(k for k in npcs(self.host) if k not in before)
        o = npcs(self.host)[key]
        o.set_component_property(SC, "enabled", ASM, False)
        put(self.host, o, x, z)
        if health:
            set_hp(o, health)  # damage clamps hp to the class maximum, so only values below it make sense
        time.sleep(1)
        return key

    def foe(self, d, key=None):
        found = npcs(d)
        return found.get(key) if key is not None else next(iter(found.values()), None)

    def cast(self, action, target, wait=2.0):
        self.host.find_object(By.NAME, MAGE).call_component_method(
            SENDER, "RequestAction", ASM, parameters=[{"ID": action}, 4, target])
        time.sleep(wait)

    def values(self, key):
        """{who: (host hp, client hp)} for mage, ally and the imp."""
        out = {n: (hp(hero(self.host, n)), hp(hero(self.client, n))) for n in (MAGE, ALLY)}
        a, b = self.foe(self.host, key), self.foe(self.client)
        out["imp"] = (hp(a) if a else 0, hp(b) if b else 0)
        return out

    def close(self):
        self.host.stop()
        self.client.stop()


def line(v):
    return "mage h/c %s/%s, ally %s/%s, imp %s/%s" % (v[MAGE] + v[ALLY] + v["imp"])


def tool(a):
    key = a.imp(4, 6, kind="SpawnBoss")  # z 9 lands behind an obstacle: no damage there
    full = hp(a.foe(a.host, key))
    print("boss hp:", full)
    target = nid(a.foe(a.host, key))
    print("max hp:", a.max, "| bolt id", a.bolt, "heal id", a.heal)

    def series(label, count, wait, settle=0.0):
        set_hp(a.foe(a.host, key), full)
        time.sleep(1)
        deltas, last = [], full
        for _ in range(count):
            a.cast(a.bolt, target, wait)
            if wait >= 1:
                now = a.values(key)["imp"][0]
                deltas.append(last - now)
                last = now
        time.sleep(settle)
        v = a.values(key)
        print("%s: %d calls, damage total h %d c %d%s" % (
            label, count, full - v["imp"][0], full - v["imp"][1], ", per call %s" % deltas if deltas else ""), flush=True)

    series("A 2 s pause", 20, 2.0)
    series("B no pause", 20, 0.0, 15)
    popup = a.host.find_object(By.NAME, "CheatsPopupPanel", enabled=False)
    go = ("UnityEngine.GameObject", "SetActive", "UnityEngine.CoreModule")
    popup.call_component_method(*go, parameters=[True])
    series("C cheats window open", 5, 2.0)
    popup.call_component_method(*go, parameters=[False])
    cheat(a.host, "ToggleGodMode")
    a.foe(a.host, key).set_component_property(SC, "enabled", ASM, True)
    put(a.host, a.foe(a.host, key), 4, 3.5)
    time.sleep(3)
    series("D imp awake next to mage (god mode)", 10, 2.0)
    print("imp at", where(a.foe(a.host, key)), "mage at", where(hero(a.host, MAGE)))
    cheat(a.host, "ToggleGodMode")  # the boss stays alive: killing it ends the game


def mage(a):
    def check(label, action, target, key, wait=3.0, ready=None):
        if ready:
            ready()
            time.sleep(1.5)
        before, start = a.values(key), hero(a.host, MAGE)
        a.cast(action, target, wait)
        after, end = a.values(key), hero(a.host, MAGE)
        print("%s\n   before %s\n   after  %s | mage walked %.1f, distance to ally %.1f" % (
            label, line(before), line(after), flat(start, end), flat(end, hero(a.host, ALLY))), flush=True)

    key = a.imp(4, 7)
    foe = nid(a.foe(a.host, key))
    me, ally = nid(hero(a.host, MAGE)), nid(hero(a.host, ALLY))
    top = a.max[ALLY]

    def hurt(mage_hp=None, ally_hp=100):
        a.place(MAGE, 4, 2)
        a.place(ALLY, 8, 2)
        set_hp(hero(a.host, MAGE), mage_hp or a.max[MAGE])
        set_hp(hero(a.host, ALLY), ally_hp)

    for round_ in (1, 2, 3):
        check("M1.%d bolt on imp (expect -5)" % round_, a.bolt, foe, key)
    key = a.imp(4, 7)
    check("M2 bolt on ally (expect nothing)", a.bolt, ally, key, ready=hurt)
    check("M3 bolt on self (expect nothing)", a.bolt, me, key, ready=hurt)
    check("M4 heal ally at 100 (expect +250)", a.heal, ally, key, ready=hurt)
    check("M5 heal ally at max-50 (expect max %d)" % top, a.heal, ally, key, ready=lambda: hurt(ally_hp=top - 50))
    check("M6 heal self at 100 (expect +250)", a.heal, me, key, ready=lambda: hurt(mage_hp=100, ally_hp=top))
    cheat(a.host, "KillAllEnemies")
    key2 = a.imp(4, 7, 5)
    check("M7 heal on enemy at 5 hp (expect imp unchanged)", a.heal, nid(a.foe(a.host, key2)), key2, ready=hurt)
    cheat(a.host, "KillAllEnemies")
    for far in (9, 10, 11, 14):
        def ready(far=far):
            hurt()
            a.place(ALLY, 4 + far, 2)
        check("M8 heal ally placed %d m away (range 10)" % far, a.heal, ally, None, wait=5.0, ready=ready)

    def faint():
        hurt(ally_hp=top)
        hero(a.host, ALLY).call_component_method(SC, "ReceiveHP", ASM, parameters=[None, -5000])

    def life():
        return tuple(str(hero(d, ALLY).get_component_property(LIFE, "LifeState.Value", ASM)) for d in (a.host, a.client))

    faint()
    time.sleep(2)
    print("ally life state before heal (h, c):", life())
    check("M9 heal fainted ally", a.heal, ally, None)
    print("ally life state after heal (h, c):", life())
    cheat(a.client, "HealPlayer")
    time.sleep(2)
    print("restored by cheat:", life(), a.values(None)[ALLY])


if __name__ == "__main__":
    arena = Arena()
    try:
        {"tool": tool, "mage": mage}[sys.argv[1]](arena)
    finally:
        arena.close()
