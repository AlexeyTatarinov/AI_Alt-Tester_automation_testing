"""Edge-case checks for host/client agreement (owner's list A..F, 2026-12-11).

Helpers: a world snapshot read from one copy, a diff between the host and the client copy.
Setup uses the game's own debug cheats (as in the earlier network runs); the checks read state only.
"""
import time

from alttester import By
from alttester.exceptions import NotFoundException

from arena import cheat, put, where, SC
from bot import chars, hp, ASM, HP, flat
from net_leave import driver, leave, join, kill, launch, other, LIFE, avatars

BRK = "Unity.BossRoom.Gameplay.GameplayObjects.Breakable"
DOORC = "Unity.BossRoom.Gameplay.GameplayObjects.SwitchedDoor"
SWC = "Unity.BossRoom.Gameplay.GameplayObjects.FloorSwitch"
PORT = "Unity.BossRoom.Gameplay.GameplayObjects.EnemyPortal"


def rd(o, comp, prop):
    try:
        return o.get_component_property(comp, prop, ASM)
    except Exception as e:
        return "ERR:" + type(e).__name__


def snap(d):
    """Everything a player could notice, as {key: value}. Hero names are not used (a rejoined hero gets a new name)."""
    s = {}
    for o in d.find_objects(By.COMPONENT, "Breakable"):
        s["breakable %s (%.0f,%.0f)" % (o.name, o.worldX, o.worldZ)] = rd(o, BRK, "IsBroken")
    for o in d.find_objects(By.COMPONENT, "SwitchedDoor"):
        s["door (%.0f,%.0f) open" % (o.worldX, o.worldZ)] = rd(o, DOORC, "IsOpen.Value")
    for o in d.find_objects(By.COMPONENT, "FloorSwitch"):
        s["switch (%.0f,%.0f) pressed" % (o.worldX, o.worldZ)] = rd(o, SWC, "IsSwitchedOn.Value")
    heroes, enemies, boss = [], 0, None
    for k, o in chars(d).items():
        try:
            h = hp(o)
        except NotFoundException:
            continue
        if str(k).startswith("PlayerAvatar"):
            heroes.append((h, str(rd(o, "Unity.BossRoom.Gameplay.GameplayObjects.NetworkLifeState", "LifeState.Value")),
                           rd(o, SC, "HeldNetworkObject.Value"), round(o.worldX / 3), round(o.worldZ / 3)))
        elif h > 0:
            enemies += 1
            if "Boss" in o.name:
                boss = h
    s["heroes (hp, life, held, 3 m cell)"] = sorted(map(str, heroes))
    s["enemies alive"] = enemies
    s["boss hp"] = boss
    return s


def diff(a, b):
    """Differences between two snapshots; objects present on one side only are listed too."""
    out = []
    for k in sorted(set(a) | set(b)):
        if a.get(k, "<missing>") != b.get(k, "<missing>"):
            out.append("%s: host %s | client %s" % (k, a.get(k, "<missing>"), b.get(k, "<missing>")))
    return out


def compare(host, client, label, settle=3):
    time.sleep(settle)
    a, b = snap(host), snap(client)
    d = diff(a, b)
    brief = lambda x: "enemies %s boss %s breakables broken %d/%d heroes %d" % (
        x["enemies alive"], x["boss hp"], sum(1 for k, v in x.items() if k.startswith("breakable") and v is True),
        sum(1 for k in x if k.startswith("breakable")), len(eval(str(x["heroes (hp, life, held, 3 m cell)"]))))
    print("%-46s %s" % (label, "SAME (%d values)" % len(a) if not d else "DIFFERENT (%d)" % len(d)), flush=True)
    print("      host: %s | client: %s" % (brief(a), brief(b)), flush=True)
    for line in d[:12]:
        print("     ", line, flush=True)
    return d


def break_all(host, names=("Crystal",), near=None):
    n = 0
    for o in host.find_objects(By.COMPONENT, "Breakable"):
        if any(x in o.name for x in names) and (near is None or flat(o, near) < 60):
            o.call_component_method(BRK, "Break", ASM, parameters=[])
            n += 1
    return n
