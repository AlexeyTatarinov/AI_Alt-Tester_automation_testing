"""Rotate a hero's skills: second and third when their pause is over, otherwise the first."""
import time

from bot import SC, ASM

PAUSE = {2: 6.0, 3: 12.0}  # our own spacing between uses, seconds
_ids, _used = {}, {}


def pick(hero, name):
    if name not in _ids:
        ids = {}
        for n in (1, 2, 3):
            try:
                ids[n] = hero.get_component_property(SC, "CharacterClass.Skill%d.ActionID.ID" % n, ASM)
            except Exception as e:  # a class may lack a slot
                print(name, "skill", n, "not available:", type(e).__name__)
        _ids[name] = {n: i for n, i in ids.items() if i is not None and i != 12}  # 12 = TankShieldBuff: not an attack
        print(name, "skill action ids:", ids, flush=True)
    for n in (3, 2):
        if n in _ids[name] and time.time() - _used.get((name, n), 0) > PAUSE[n]:
            _used[(name, n)] = time.time()
            print(name, "uses skill", n, flush=True)
            return _ids[name][n]
    return _ids[name][1]
