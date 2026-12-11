"""M8: Healing Touch range. Only spots where the teleport really lands where asked are used."""
from abilities import *

a = Arena()
try:
    cheat(a.host, "KillAllEnemies")
    time.sleep(2)
    for dx, dz in ((-1, 0), (0, -1), (-0.707, -0.707), (0.707, -0.707)):
        landed = []
        for d in (9, 11):
            a.place(ALLY, 4 + dx * d, 2 + dz * d)
            time.sleep(1)
            o = hero(a.host, ALLY)
            landed.append(abs(o.worldX - 4 - dx * d) + abs(o.worldZ - 2 - dz * d))
        print("direction", (dx, dz), "landing error at 9/11:", [round(e, 1) for e in landed], flush=True)
        if max(landed) < 0.6:
            break
    else:
        raise SystemExit("no clear direction")
    for d in (8, 9.5, 11, 13):
        a.place(MAGE, 4, 2)
        a.place(ALLY, 4 + dx * d, 2 + dz * d)
        set_hp(hero(a.host, ALLY), 100)
        time.sleep(1.5)
        start = hero(a.host, MAGE)
        real = flat(start, hero(a.host, ALLY))
        a.cast(a.heal, nid(hero(a.host, ALLY)), 6.0)
        end = hero(a.host, MAGE)
        print("asked %s m, real %.1f m: ally hp h %s c %s, mage walked %.1f, ended %.1f m from ally" % (
            d, real, hp(hero(a.host, ALLY)), hp(hero(a.client, ALLY)), flat(start, end), flat(end, hero(a.host, ALLY))), flush=True)
finally:
    a.close()
