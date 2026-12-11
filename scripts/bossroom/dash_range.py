"""Rogue dash from several distances on the clear line, with positions. Boss already in the level."""
from classes import *

a = Run()
try:
    if a.boss is None:
        pass
        a.new_boss()
    for d, bx in ((7, -2.0), (5, -4.0), (12, 4.0)):
        a.new_boss(bx)
        a.ready(bx - d)
        before, me, boss = a.foe_hp()[0], where(hero(a.host, MAGE)), where(a.foe(a.host, a.target))
        a.cast(a.s2, a.foe_id(), 4)
        print("dash from %2d m: hero %s -> %s, boss %s, damage %d" % (d, me, where(hero(a.host, MAGE)), boss, before - a.foe_hp()[0]), flush=True)
finally:
    a.close()
