"""Why did 0 of 20 bolts hurt the frozen boss at (4, 9)? Vary target kind, spot and freezing."""
from abilities import *

a = Arena()
try:
    boss = None
    for kind, z, frozen in (("SpawnEnemy", 6, True), ("SpawnEnemy", 9, True), ("SpawnBoss", 9, True), ("SpawnBoss", 6, True), ("SpawnBoss", 6, False)):
        if boss is None:
            cheat(a.host, "KillAllEnemies")
            time.sleep(3)
        a.place(MAGE, 4, 2)
        a.place(ALLY, 8, 2)
        if kind == "SpawnBoss" and boss is not None:
            key = boss
            put(a.host, a.foe(a.host, key), 4, z)
            time.sleep(1)
        else:
            key = a.imp(4, z, kind=kind)
            boss = key if kind == "SpawnBoss" else None
        o = a.foe(a.host, key)
        if not frozen:
            cheat(a.host, "ToggleGodMode")
            o.set_component_property(SC, "enabled", ASM, True)
        before = hp(o)
        c = a.foe(a.client)
        spots = (where(a.foe(a.host, key)), where(c), where(hero(a.host, MAGE)))
        for _ in range(3):
            a.cast(a.bolt, nid(o))
        print(kind, "z", z, "frozen" if frozen else "awake", "| target h/c, mage", spots, "| hp", before, "->", a.values(key)["imp"], flush=True)
        if not frozen:
            cheat(a.host, "ToggleGodMode")
finally:
    a.close()
