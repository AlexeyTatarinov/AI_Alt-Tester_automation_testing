"""Two bots by rules, no route given, no cheats. Rogue (host) and Mage (client). Run after `two_players.py Rogue Mage`.

Rules (owner, 7 Dec):
  - walk and explore until attacked; when attacked, fight;
  - more than 3 enemies near: fight until 2 or fewer are left;
  - then go for portal crystals (they stop new enemies); clear the rest of the enemies afterwards;
  - low health: the Mage heals; a fallen hero is revived;
  - never wake the boss: all paths keep away from it; stop when every crystal is broken and the level is explored.
Paths: the game's own NavMesh (read once), A* over its triangles, boss zone forbidden once the boss is seen.
Log: out/walk2.log.
"""
import heapq
import math
import sys
import time

from alttester import AltDriver, By
from alttester.exceptions import NotFoundException

from bot import chars, hp, move, flat, SC, SENDER, SWITCH, DOOR, ASM
from break_helpers import BR
from popups import close_popups
from stone import action_id

BOSS_R = 15.0      # no path point closer than this to the boss (its detect range is 6.5)
NEAR_R = 9.0       # an enemy this close to a hero counts as "near"
SEEN_R = 14.0      # navmesh this close to a hero counts as explored
MANY = 3           # more than this many near enemies: fight first
LOW = 0.65         # heal below this share of max health

host = AltDriver(port=13000, app_name="BossHost", timeout=60)
client = AltDriver(port=13000, app_name="BossClient", timeout=60)
for d in (host, client):
    close_popups(d)
ROGUE, MAGE = "PlayerAvatar0", "PlayerAvatar1"
OWNER = {ROGUE: host, MAGE: client}
log = open("out/walk2.log", "a", encoding="utf-8")
started = time.time()


def say(*a):
    line = "%s %5.0fs %s" % (time.strftime("%H:%M:%S"), time.time() - started, " ".join(str(x) for x in a))
    print(line, flush=True)
    log.write(line + "\n")
    log.flush()


# ---------- NavMesh graph ----------
nav = host.call_static_method("UnityEngine.AI.NavMesh", "CalculateTriangulation", "UnityEngine.AIModule", parameters=[])
V = [(round(v["x"], 2), round(v["z"], 2)) for v in nav["vertices"]]
I = nav["indices"]
TRI = [(V[I[k]], V[I[k + 1]], V[I[k + 2]]) for k in range(0, len(I), 3)]
CEN = [((a[0] + b[0] + c[0]) / 3, (a[1] + b[1] + c[1]) / 3) for a, b, c in TRI]
edges = {}
for t, (a, b, c) in enumerate(TRI):
    for e in ((a, b), (b, c), (c, a)):
        edges.setdefault(frozenset(e), []).append(t)
ADJ = {t: set() for t in range(len(TRI))}
for ts in edges.values():
    for t in ts:
        ADJ[t].update(x for x in ts if x != t)
# vertices shared but not whole edges (tile borders): join triangles whose centroids are close and share a vertex
by_vertex = {}
for t, tri in enumerate(TRI):
    for p in tri:
        by_vertex.setdefault(p, []).append(t)
for ts in by_vertex.values():
    for t in ts:
        ADJ[t].update(x for x in ts if x != t)
say("navmesh: %d triangles" % len(TRI))

boss_pos = None
hall_seen = None
WAIT_RESET = 185   # BR-19: hall portals restart about 180 s after the hall loads; break them after that
seen = set()
unreachable = set()


def d2(p, q):
    return math.hypot(p[0] - q[0], p[1] - q[1])


def tri_at(p):
    return min(range(len(TRI)), key=lambda t: d2(CEN[t], p))


def banned(t):
    return boss_pos is not None and d2(CEN[t], boss_pos) < BOSS_R


def path(p, goal):
    """A* over triangle centroids; returns a list of points, or None."""
    s, g = tri_at(p), tri_at(goal)
    if banned(g):
        return None
    best = {s: 0.0}
    prev = {}
    todo = [(d2(CEN[s], CEN[g]), s)]
    while todo:
        _, t = heapq.heappop(todo)
        if t == g:
            out = []
            while t in prev:
                out.append(CEN[t])
                t = prev[t]
            out.reverse()
            return out + [goal]
        for n in ADJ[t]:
            if banned(n):
                continue
            c = best[t] + d2(CEN[t], CEN[n])
            if c < best.get(n, 1e9):
                best[n] = c
                prev[n] = t
                heapq.heappush(todo, (c + d2(CEN[n], CEN[g]), n))
    return None


def length(pts, start):
    total, last = 0.0, start
    for q in pts:
        total += d2(last, q)
        last = q
    return total


# ---------- game reads and requests ----------
revive_id = action_id(host, "ReviveActionPrototype")
m0 = chars(client)[MAGE]
BOLT = m0.get_component_property(SC, "CharacterClass.Skill1.ActionID.ID", ASM)
HEAL = m0.get_component_property(SC, "CharacterClass.Skill2.ActionID.ID", ASM)
SHIV = chars(host)[ROGUE].get_component_property(SC, "CharacterClass.Skill1.ActionID.ID", ASM)  # owner: no dash for now, first skill only
TOP = {n: chars(host)[n].get_component_property(SC, "CharacterClass.BaseHP.Value", ASM) for n in (ROGUE, MAGE)}  # class max, not current hp
stats = {"faints": {ROGUE: 0, MAGE: 0}, "revives": 0, "heals": 0, "stuck": [], "crystals": set()}
last_heal = 0.0
down = {ROGUE: False, MAGE: False}


def nid(o):
    return o.get_component_property("Unity.Netcode.NetworkObject", "NetworkObjectId", "Unity.Netcode.Runtime")


def request(name, skill, target):
    OWNER[name].find_object(By.NAME, name).call_component_method(SENDER, "RequestAction", ASM, parameters=[{"ID": skill}, 4, nid(target)])


def go(name, x, z):
    move(OWNER[name], chars(OWNER[name])[name], x, 0.0, z)


def life(o):
    try:
        return hp(o)
    except NotFoundException:
        return 0


def pos(o):
    return (o.worldX, o.worldZ)


def is_enemy(k, o):
    return not str(k).startswith("Player")


broken_at = {}   # crystal key -> time it broke
scenes_seen = None


hall_load = None
LATE = 60      # "late" mode: wait this long at the door after the hall scene loads, then enter the room
watch_next = 0.0
door_done = False


def scenes_check(world):
    global scenes_seen, hall_load
    now = host.get_all_loaded_scenes()
    if hall_load is None and "DungeonBossRoom" in now:
        hall_load = time.time()
        say("HALL SCENE LOADED (DungeonBossRoom)")
    if now != scenes_seen:
        say("scenes loaded:", now, "| heroes", {n: "(%.0f,%.0f)" % pos(world[n]) for n in (ROGUE, MAGE) if n in world})
        scenes_seen = now


def unbroken_crystals():
    out = []
    for o in host.find_objects(By.COMPONENT, "Breakable"):
        if "Crystal" not in o.name:
            continue
        try:
            if o.get_component_property(BR, "IsBroken", ASM):
                k = (o.name, round(o.worldX), round(o.worldZ))
                if k not in broken_at:
                    broken_at[k] = time.time()
                    stats["crystals"].add(k)
                    say("crystal broken", k)
            else:
                k = (o.name, round(o.worldX), round(o.worldZ))
                if k in broken_at:
                    w = chars(host)
                    say("CRYSTAL RESTORED", k, "%.0f s after it broke" % (time.time() - broken_at.pop(k)),
                        "| heroes", {n: "(%.0f,%.0f)" % pos(w[n]) for n in (ROGUE, MAGE) if n in w}, "| object id", o.id)
                out.append(o)
        except NotFoundException:
            pass
    return out


portal_state = {}
wired = set()


def wiring():
    for p in host.find_objects(By.COMPONENT, "EnemyPortal"):
        key = "(%.0f,%.0f)" % (p.worldX, p.worldZ)
        if key in wired:
            continue
        wired.add(key)
        try:
            els = p.get_component_property("Unity.BossRoom.Gameplay.GameplayObjects.EnemyPortal", "m_BreakableElements", ASM, max_depth=2)
            say("portal", key, "crystals:", [(e.get("name"), e.get("transform", {}).get("position")) if isinstance(e, dict) else e for e in els] if isinstance(els, list) else els)
        except Exception as e:
            say("portal", key, "wiring not readable:", type(e).__name__, str(e)[:120])


def portals():
    for p in host.find_objects(By.COMPONENT, "EnemyPortal"):
        try:
            b = p.get_component_property(BR, "IsBroken", ASM)
        except Exception:
            continue
        key = "(%.0f,%.0f)" % (p.worldX, p.worldZ)
        if portal_state.get(key) != b:
            say("portal", key, "BROKEN" if b else "active" if key not in portal_state else "ACTIVE AGAIN")
            portal_state[key] = b


# ---------- one hero's combat decision ----------
def fight_turn(name, world, target):
    """Hit `target` (enemy or crystal) with this hero; the Mage heals and revives first."""
    global last_heal
    me = world[name]
    other = world.get(MAGE if name == ROGUE else ROGUE)
    if other is not None and life(other) <= 0:
        if flat(me, other) > 1.8:
            go(name, other.worldX, other.worldZ)
        else:
            request(name, revive_id, other)
            stats["revives"] += 1
        return True
    if name == MAGE and time.time() - last_heal > 2.5:
        cands = [(life(me) / TOP[MAGE], me)] + ([(life(other) / TOP[ROGUE], other)] if other is not None else [])
        share, who = min(cands, key=lambda c: c[0])
        if share < LOW:
            if flat(me, who) > 9:
                go(name, who.worldX, who.worldZ)
            else:
                request(name, HEAL, who)
                last_heal = time.time()
                stats["heals"] += 1
            return True
    if target is None:
        return False
    reach = 8.0 if name == MAGE else 1.8
    if flat(me, target) > reach:
        go(name, target.worldX, target.worldZ)
    else:
        request(name, BOLT if name == MAGE else SHIV, target)
    return True


def near_enemies(world, me):
    out = []
    for k, o in world.items():
        if is_enemy(k, o) and "Boss" not in o.name and flat(me, o) < NEAR_R:
            if boss_pos is not None and d2(pos(o), boss_pos) < BOSS_R - 3:
                continue  # never chase into the boss zone
            if life(o) > 0:
                out.append(o)
    return sorted(out, key=lambda o: flat(me, o))


# ---------- doors with floor switches ----------
done_doors = set()


def door_check(world):
    """A closed switch door close by, with two switches: Mage holds the near one, Rogue crosses and holds the far one."""
    doors = host.find_objects(By.COMPONENT, "SwitchedDoor")
    sw = host.find_objects(By.COMPONENT, "FloorSwitch")
    r = world[ROGUE]
    for dr in doors:
        key = (round(dr.worldX), round(dr.worldZ))
        if key in done_doors or flat(r, dr) > 12 or len(sw) < 2:
            continue
        if dr.get_component_property(DOOR, "IsOpen.Value", ASM):
            continue
        near, far = sorted(sw, key=lambda s: flat(r, s))[:2]
        say("door at", key, "closed: Mage to switch (%.0f,%.0f), Rogue to far switch (%.0f,%.0f)" % (near.worldX, near.worldZ, far.worldX, far.worldZ))
        end = time.time() + 240
        while time.time() < end:
            w = chars(host)
            m, r = w[MAGE], w[ROGUE]
            if not fight_turn(MAGE, w, None) and flat(m, near) > 0.8:
                go(MAGE, near.worldX, near.worldZ)
            if flat(r, far) <= 0.8:
                break
            if not fight_turn(ROGUE, w, None):
                go(ROGUE, far.worldX, far.worldZ)
            time.sleep(0.4)
        say("door: Rogue on far switch", flat(chars(host)[ROGUE], far) <= 0.8)
        end = time.time() + 120
        while time.time() < end:
            w = chars(host)
            m, r = w[MAGE], w[ROGUE]
            if flat(m, far) < 3:
                break
            if flat(r, far) > 0.8:
                go(ROGUE, far.worldX, far.worldZ)
            if not fight_turn(MAGE, w, None):
                go(MAGE, far.worldX + 1.5, far.worldZ)
            time.sleep(0.4)
        say("door: Mage crossed", flat(chars(host)[MAGE], far) < 3)
        global door_done
        door_done = True
        done_doors.add(key)
        return True
    return False


def guard_tick(world):
    for n in (ROGUE, MAGE):
        if n in world and life(world[n]) > 0:
            ne = near_enemies(world, world[n])
            fight_turn(n, world, ne[0] if ne else None)


def crystals_at(portal):
    return [c for c in unbroken_crystals() if d2(pos(c), portal) < 9]


def walk_to(point, label, timeout=90):
    """Both heroes go to a point together, fighting on the way. Returns True when the Rogue is within 4 m."""
    end = time.time() + timeout
    while time.time() < end:
        world = chars(host)
        r, m = world[ROGUE], world[MAGE]
        if d2(pos(r), point) < 4:
            return True
        ne = near_enemies(world, r)
        if len(ne) > MANY or (ne and flat(r, ne[0]) < 3):
            guard_tick(world)
        else:
            if not fight_turn(MAGE, world, ne[0] if ne else None) and flat(m, r) > 4:
                go(MAGE, r.worldX, r.worldZ)
            if flat(m, r) < 10:
                p = path(pos(r), point)
                nxt = point
                if p:
                    nxt = next((q for q in reversed(p) if seg_clear(pos(r), q)), p[0])
                go(ROGUE, nxt[0], nxt[1])
        time.sleep(0.35)
    say("could not reach", label, "in %d s" % timeout)
    return False


def second_lap():
    """Owner's plan: break each portal right when it comes back, in the order south, two east, north; then pull with more time."""
    say("SECOND LAP: order", LAP)
    lap_start = None
    for portal in LAP:
        stand = (portal[0] + (-6 if portal[0] > 120 else 0), portal[1] + (6 if portal[1] < 0 else -6 if portal[1] > 90 else 0))
        walk_to(stand, "portal %s" % (portal,))
        waited = time.time()
        while not crystals_at(portal):          # still broken: wait right next to it
            guard_tick(chars(host))
            time.sleep(0.4)
            if time.time() - waited > 200:
                say("portal", portal, "did not come back in 200 s")
                break
        if time.time() - waited > 1:
            say("portal %s came back after waiting %.0f s next to it" % (portal, time.time() - waited))
        if lap_start is None:
            lap_start = time.time()
        end = time.time() + 90
        while time.time() < end:
            left = crystals_at(portal)
            if not left:
                break
            world = chars(host)
            ne = near_enemies(world, world[ROGUE])
            c = min(left, key=lambda c: flat(world[ROGUE], c))
            if len(ne) > MANY:
                guard_tick(world)
            else:
                fight_turn(ROGUE, world, c)
                fight_turn(MAGE, world, ne[0] if ne else c)
            time.sleep(0.35)
        say("portal %s broken, %.0f s into the lap" % (portal, time.time() - lap_start))
    took = time.time() - lap_start
    w = chars(host)
    say("SECOND LAP DONE in %.0f s: about %.0f s left to pull the boss before the first portal returns | hp rogue %d mage %d" %
        (took, 180 - took, life(w[ROGUE]), life(w[MAGE])))


def boss_fight(limit=240):
    """Both heroes on the boss; the Mage heals and revives first (fight_turn), adds are ignored."""
    say("BOSS FIGHT: pulling the boss")
    start, nxt, hits = time.time(), 0, {ROGUE: 0, MAGE: 0}
    while time.time() - start < limit:
        try:
            world = chars(host)
            boss = next((o for k, o in world.items() if is_enemy(k, o) and "Boss" in o.name), None)
            bhp = life(boss) if boss is not None else 0
            if boss is None or bhp <= 0:
                say("BOSS DEAD after %.0f s | hp rogue %d mage %d | scenes %s" % (time.time() - start, life(world[ROGUE]), life(world[MAGE]), host.get_all_loaded_scenes()))
                return "boss dead"   # the game goes to PostGame (win) after 7 s; heroes vanish, so no guard here
            if all(life(world[n]) <= 0 for n in (ROGUE, MAGE)):
                say("BOTH DOWN in the boss fight | boss hp %d" % bhp)
                return "wipe at boss"
            for n in (ROGUE, MAGE):
                if life(world[n]) > 0:
                    fight_turn(n, world, boss)
            portals()
            unbroken_crystals()
            if time.time() >= nxt:
                nxt = time.time() + 5
                adds = sum(1 for k, o in world.items() if is_enemy(k, o) and "Boss" not in o.name and life(o) > 0 and d2(pos(o), pos(boss)) < 20)
                say("boss fight +%.0f s | boss hp %d | rogue %d mage %d | adds near %d | boss at (%.0f,%.0f)" %
                    (time.time() - start, bhp, life(world[ROGUE]), life(world[MAGE]), adds, boss.worldX, boss.worldZ))
        except (NotFoundException, KeyError):
            pass
        time.sleep(0.3)
    say("boss fight time limit")
    return "boss not dead"


def guard(seconds):
    """Stay put, fight what comes, watch the portals (code says they restart 180 s after breaking)."""
    say("GUARD %d s: standing still, fighting only what comes close, watching portals" % seconds)
    end = time.time() + seconds
    while time.time() < end:
        try:
            world = chars(host)
            portals()
            unbroken_crystals()
            for n in (ROGUE, MAGE):
                if n in world and life(world[n]) > 0:
                    ne = near_enemies(world, world[n])
                    fight_turn(n, world, ne[0] if ne else None)
            if all(life(world[n]) <= 0 for n in (ROGUE, MAGE)):
                say("BOTH DOWN while guarding")
                return
        except (NotFoundException, KeyError):
            pass
        time.sleep(0.4)
    w = chars(host)
    say("guard over | hp rogue %d mage %d" % (life(w[ROGUE]), life(w[MAGE])))


EP = "Unity.BossRoom.Gameplay.GameplayObjects.EnemyPortal"
WS = "Unity.BossRoom.Gameplay.GameplayObjects.ServerWaveSpawner"


def portal_inner(p):
    out = {}
    for comp, field in ((EP, "m_CoroDormant"), (WS, "m_IsSpawnerEnabled"), (WS, "m_IsStarted"), (BR, "IsBroken")):
        try:
            v = p.get_component_property(comp, field, ASM, max_depth=1)
            out[field] = "running" if field == "m_CoroDormant" and v not in (None, "null", {}) else ("none" if field == "m_CoroDormant" else v)
        except Exception as e:
            out[field] = type(e).__name__
    return out


def probe(seconds):
    """Owner's portal question: right after the hall loads, nothing broken yet, is a portal's 180 s restart timer already running?"""
    say("PROBE: heroes stay at the hall entrance and break nothing; portal inner state every 10 s for %d s" % seconds)
    end, nxt, first = time.time() + seconds, 0, None
    while time.time() < end:
        try:
            world = chars(host)
            for n in (ROGUE, MAGE):
                if n in world and life(world[n]) > 0:
                    ne = near_enemies(world, world[n])
                    if ne:
                        fight_turn(n, world, ne[0])
                    elif flat(world[n], world[ROGUE if n == MAGE else MAGE]) > 3:
                        pass
            if time.time() >= nxt:
                nxt = time.time() + 10
                rows = []
                for p in host.find_objects(By.COMPONENT, "EnemyPortal"):
                    rows.append("(%.0f,%.0f) %s" % (p.worldX, p.worldZ, portal_inner(p)))
                say("portals:", " | ".join(rows))
                unbroken_crystals()
        except (NotFoundException, KeyError):
            pass
        time.sleep(0.4)


def watch(world):
    """Owner's test: every 10 s after the hall loads, per portal: spawner on/off, restart timer, crystals left, enemies within 30 m."""
    global watch_next
    if hall_load is None or time.time() < watch_next:
        return
    watch_next = time.time() + 10
    enemies = [o for k, o in world.items() if is_enemy(k, o) and "Boss" not in o.name and life(o) > 0]
    rows = []
    for p in host.find_objects(By.COMPONENT, "EnemyPortal"):
        if p.worldX < 60:
            continue
        inner = portal_inner(p)
        near = sum(1 for e in enemies if d2(pos(e), pos(p)) < 30)
        hero = min(d2(pos(world[n]), pos(p)) for n in (ROGUE, MAGE) if n in world)
        rows.append("(%.0f,%.0f) spawner %s timer %s broken %s | enemies<30m %d | nearest hero %.0f m" %
                    (p.worldX, p.worldZ, inner.get("m_IsSpawnerEnabled"), inner.get("m_CoroDormant"), inner.get("IsBroken"), near, hero))
    say("WATCH hall+%.0f s:" % (time.time() - hall_load), " || ".join(rows))


# ---------- E: host and client copies must agree (owner's list) ----------
parity = {"next": 0.0, "ticks": 0, "diffs": [], "prev": {}}


def parity_tick():
    """Every 30 s compare the world on both copies. Hero HP and enemy counts move during a fight, so only differences that
    are still there at the next tick (30 s later) are counted: crystals, portals, doors, switches, boss, hero life states."""
    if "parity" not in sys.argv or time.time() < parity["next"]:
        return
    parity["next"] = time.time() + 30
    from edge import snap
    try:
        a, b = snap(host), snap(client)
    except Exception as e:
        say("PARITY snapshot failed:", type(e).__name__)
        return
    parity["ticks"] += 1
    now = {}
    for k in sorted(set(a) | set(b)):
        va, vb = a.get(k, "<missing>"), b.get(k, "<missing>")
        if k.startswith("heroes"):
            ha = sorted(eval(x)[1] for x in va); hb = sorted(eval(x)[1] for x in vb)   # life states only
            va, vb = ha, hb
        elif k == "enemies alive":
            if abs(va - vb) <= 1:
                continue
        elif k == "boss hp":
            if va is None and vb is None or (va is not None and vb is not None and abs(va - vb) <= 50):
                continue
        if va != vb:
            now[k] = (va, vb)
    persistent = {k: v for k, v in now.items() if parity["prev"].get(k) == v}
    for k, v in persistent.items():
        parity["diffs"].append((time.strftime("%H:%M:%S"), k, v))
        say("PARITY DIFF (persistent): %s: host %s | client %s" % (k, v[0], v[1]))
    parity["prev"] = now
    say("PARITY tick %d: %d values compared, %d differ now, %d persistent | enemies %s/%s" % (
        parity["ticks"], len(a), len(now), len(persistent), a.get("enemies alive"), b.get("enemies alive")))


# ---------- main loop ----------
LAP = [(96, -20), (138, 22), (138, 61), (88, 96)]
BOSS_ORDER = LAP   # far-first was too slow (run boss1): use the order that worked, south, two east, north
prog = {"best": None, "t": time.time(), "direct_until": 0.0, "n": 0}
skip_until = {}


def seg_clear(a, b):
    """True when the straight segment a-b stays out of the boss zone."""
    if boss_pos is None:
        return True
    ax, az = a; bx, bz = b; px, pz = boss_pos
    dx, dz = bx - ax, bz - az
    L = dx * dx + dz * dz
    t = 0 if L == 0 else max(0, min(1, ((px - ax) * dx + (pz - az) * dz) / L))
    return math.hypot(ax + t * dx - px, az + t * dz - pz) >= BOSS_R


def next_point(here):
    """The farthest point of our path the hero can be sent to without the straight line crossing the boss zone;
    the game's own pathfinding does the rest (bridges)."""
    for q in reversed(plan):
        if seg_clear(here, q):
            return q
    return plan[0]


plan, plan_goal, plan_kind = [], None, None
last_spot, last_moved = None, time.time()


def choose_goal(rogue, crystals):
    """Crystal first (nearest by path), else the nearest unexplored navmesh."""
    here = pos(rogue)
    best = None
    if ("lap" in sys.argv or "boss" in sys.argv) and boss_pos is not None:
        # lap: owner's order; boss: far portals first, the one nearest the boss last
        for portal in (BOSS_ORDER if "boss" in sys.argv else LAP):
            mine = [c for c in crystals if d2(pos(c), portal) < 9]
            if mine:
                c = min(mine, key=lambda c: flat(rogue, c))
                p = path(here, pos(c))
                if p is not None:
                    return p, pos(c), "crystal"
        return None, None, None
    for c in crystals:
        if boss_pos is not None and d2(pos(c), boss_pos) < BOSS_R:
            continue
        if skip_until.get((round(c.worldX), round(c.worldZ)), 0) > time.time():
            continue
        if boss_pos is not None and d2(pos(c), boss_pos) > 70:
            continue  # after the boss is seen: hall crystals only (the way back is behind a closed door)
        p = path(here, pos(c))
        if p is not None:
            L = length(p, here)
            if best is None or L < best[0]:
                best = (L, p, pos(c), "crystal")
    if best:
        return best[1:]
    if boss_pos is not None:
        return None, None, None   # hall: crystals only, no exploring near the boss
    cands = sorted((t for t in range(len(TRI)) if t not in seen and t not in unreachable and not banned(t)),
                   key=lambda t: d2(CEN[t], here))
    for t in cands[:12]:
        p = path(here, CEN[t])
        if p is None:
            unreachable.add(t)
            continue
        return p, CEN[t], "explore"
    return None, None, None


def main():
    global boss_pos, plan, plan_goal, plan_kind, last_spot, last_moved
    say("start: max hp", TOP)
    if "probe" in sys.argv:
        for p in host.find_objects(By.COMPONENT, "EnemyPortal"):
            say("at start, portal (%.0f,%.0f)" % (p.worldX, p.worldZ), portal_inner(p))
    mode = None
    while True:
        if time.time() - started > 900:
            say("time limit 15 min")
            guard(60)
            return "time limit"
        try:
            world = chars(host)
            rogue, mage = world[ROGUE], world[MAGE]
            for n in (ROGUE, MAGE):
                dead = life(world[n]) <= 0
                if dead and not down[n]:
                    stats["faints"][n] += 1
                    say(n, "FAINTED at (%.0f,%.0f)" % pos(world[n]))
                elif down[n] and not dead:
                    say(n, "back on feet")
                down[n] = dead
            if down[ROGUE] and down[MAGE]:
                say("BOTH DOWN")
                return "wipe"
            for k, o in world.items():
                if is_enemy(k, o) and "Boss" in o.name and boss_pos is None:
                    boss_pos = pos(o)
                    say("boss seen at (%.0f,%.0f): its zone of %.0f m is now off limits" % (boss_pos[0], boss_pos[1], BOSS_R))
                    plan = []
                    global hall_seen
                    hall_seen = time.time()
                    if "probe" in sys.argv:
                        probe(230)
                        return "probe done"
            if boss_pos is not None and min(d2(pos(rogue), boss_pos), d2(pos(mage), boss_pos)) < 8:
                say("TOO CLOSE TO BOSS: Rogue %.1f m, Mage %.1f m" % (d2(pos(rogue), boss_pos), d2(pos(mage), boss_pos)))
            for t in range(len(TRI)):
                if t not in seen and (d2(CEN[t], pos(rogue)) < SEEN_R or d2(CEN[t], pos(mage)) < SEEN_R):
                    seen.add(t)
            portals()
            wiring()
            parity_tick()
            scenes_check(world)
            crystals = unbroken_crystals()
            watch(world)
            if "late" in sys.argv and (hall_load is None or time.time() - hall_load < LATE) and door_done:
                guard_tick(world)   # owner's test: stand at the door/button, the room is not entered yet
                time.sleep(0.4)
                continue
            if hall_seen is not None and time.time() - hall_seen < WAIT_RESET and "nowait" not in sys.argv:
                left = WAIT_RESET - (time.time() - hall_seen)
                if int(left) % 30 == 0:
                    say("waiting for the hall portal reset (BR-19): %.0f s left" % left)
                guard_tick(world)
                time.sleep(0.4)
                continue
            if door_check(world):
                plan = []
                continue
            # leader: the Rogue, or the Mage while the Rogue is down
            near = near_enemies(world, rogue) + [o for o in near_enemies(world, mage) if flat(rogue, o) >= NEAR_R]
            if len(near) > MANY:
                m = "fight (%d near)" % len(near)
                fight_turn(ROGUE, world, near[0]) if not down[ROGUE] else None
                fight_turn(MAGE, world, near_enemies(world, mage)[0] if near_enemies(world, mage) else near[0]) if not down[MAGE] else None
            else:
                target_c = None
                if crystals:
                    here = pos(rogue)
                    reachable = [c for c in crystals if boss_pos is None or BOSS_R <= d2(pos(c), boss_pos) <= 70]
                    reachable.sort(key=lambda c: flat(rogue, c))
                    if reachable and flat(rogue, reachable[0]) < 6:
                        target_c = reachable[0]
                if target_c is not None:
                    m = "crystal"
                    if not down[ROGUE]:
                        fight_turn(ROGUE, world, target_c)
                    if not down[MAGE]:
                        fight_turn(MAGE, world, near[0] if near else target_c)
                elif near and (not plan or plan_kind != "crystal"):
                    m = "fight (%d near)" % len(near)
                    if not down[ROGUE]:
                        fight_turn(ROGUE, world, near[0])
                    if not down[MAGE]:
                        fight_turn(MAGE, world, near[0])
                else:
                    # walk: re-plan when needed
                    if not plan or (plan_kind == "explore" and crystals) or (plan_goal and d2(pos(rogue), plan_goal) < 2.5):
                        plan, plan_goal, plan_kind = choose_goal(rogue, crystals)
                        prog["best"], prog["t"], prog["direct_until"] = None, time.time(), 0.0
                        if plan is None and skip_until and max(skip_until.values()) > time.time():
                            plan = []
                            time.sleep(0.5)
                            continue  # a skipped crystal is still left: wait and try again
                        if plan is None:
                            first = min((t for k, t in broken_at.items() if k[1] > 60), default=None)
                            if first:
                                say("LAP: first hall crystal to last took %.0f s" % (time.time() - first))
                            say("READY TO PULL THE BOSS: all crystals broken | portals", portal_state,
                                "| first hall crystal broke %.0f s ago, so about %.0f s left before portals restart" % ((time.time() - first), 180 - (time.time() - first)) if first else "")
                            say("heroes: Rogue (%.0f,%.0f) %.0f m from boss, Mage (%.0f,%.0f) %.0f m" % (rogue.worldX, rogue.worldZ, d2(pos(rogue), boss_pos), mage.worldX, mage.worldZ, d2(pos(mage), boss_pos)))
                            if "boss" in sys.argv:
                                return boss_fight()
                            if "lap" in sys.argv:
                                second_lap()
                                guard(60)
                            else:
                                guard(200)
                            return "ready for boss"
                        say("go to %s (%.0f,%.0f), path %.0f m" % (plan_kind, plan_goal[0], plan_goal[1], length(plan, pos(rogue))))
                    m = "walk to " + plan_kind
                    while plan and d2(pos(rogue), plan[0]) < 3:
                        plan.pop(0)
                    leader, follower = (ROGUE, MAGE) if not down[ROGUE] else (MAGE, ROGUE)
                    mage_busy = fight_turn(MAGE, world, near[0] if near else None) if not down[MAGE] else False
                    if not mage_busy and not down[MAGE] and leader == ROGUE and flat(mage, rogue) > 4:
                        go(MAGE, rogue.worldX, rogue.worldZ)
                    apart = leader == ROGUE and not down[MAGE] and flat(mage, rogue) > 9
                    if apart and flat(mage, rogue) > 12 and not near:
                        m = "regroup"
                        go(ROGUE, mage.worldX, mage.worldZ)   # owner: stay together; the Rogue goes back to the Mage
                        prog["best"], prog["t"] = None, time.time()
                    elif apart:
                        prog["t"] = time.time()  # waiting for the Mage is not being stuck
                    elif plan:
                        nxt = next_point(pos(world[leader]))
                        if time.time() < prog["direct_until"]:
                            nxt = plan_goal  # fallback: let the game path to the goal itself
                        if not (leader == MAGE and fight_turn(MAGE, world, None)):
                            go(leader, nxt[0], nxt[1])
                    # owner: no progress for 10 s with nobody to fight = a passage problem
                    dist = d2(pos(rogue), plan_goal) if plan_goal else None
                    if dist is not None and not down[ROGUE] and not apart:
                        if prog["best"] is None or dist < prog["best"] - 1:
                            prog["best"], prog["t"] = dist, time.time()
                        elif time.time() - prog["t"] > 10 and not near:
                            spot = (round(rogue.worldX), round(rogue.worldZ))
                            prog["n"] += 1
                            shot = "out/passage_%d.png" % prog["n"]
                            try:
                                host.get_png_screenshot(shot)
                            except Exception:
                                shot = "no screenshot"
                            say("PASSAGE PROBLEM #%d: Rogue made no progress for 10 s at %s, %.1f m from %s %s | Mage at (%.0f,%.0f) | %s" %
                                (prog["n"], spot, dist, plan_kind, tuple(round(v) for v in plan_goal), mage.worldX, mage.worldZ, shot))
                            stats["stuck"].append(spot)
                            if time.time() < prog["direct_until"] + 1:
                                say("  direct path did not help either: skipping this goal for 60 s")
                                skip_until[tuple(round(v) for v in plan_goal)] = time.time() + 60
                                if plan_kind == "explore":
                                    unreachable.add(tri_at(plan_goal))
                                plan = []
                            else:
                                say("  trying the game's own path straight to the goal for 10 s")
                                prog["direct_until"] = time.time() + 10
                            prog["best"], prog["t"] = None, time.time()
            if m != mode:
                say(m, "| hp rogue %d mage %d" % (life(rogue), life(mage)))
                mode = m
        except (NotFoundException, KeyError):
            pass
        time.sleep(0.3)


if __name__ == "__main__":
    try:
        result = main()
    except KeyboardInterrupt:
        result = "stopped"
    w = chars(host)
    if ROGUE not in w:
        say("RESULT", result, "| %.0f s" % (time.time() - started), "| scenes", host.get_all_loaded_scenes(), "| heals", stats["heals"], "| faints", stats["faints"])
        host.get_png_screenshot("out/walk2_host.png")
        host.stop(); client.stop()
        sys.exit(0)
    say("PARITY summary: %d ticks, %d persistent differences %s" % (parity["ticks"], len(parity["diffs"]), parity["diffs"][:5]))
    say("RESULT", result, "| %.0f s" % (time.time() - started), "| hp rogue %d mage %d" % (life(w[ROGUE]), life(w[MAGE])),
        "| faints", stats["faints"], "| revives", stats["revives"], "| heals", stats["heals"],
        "| crystals broken", len(stats["crystals"]), "| stuck", stats["stuck"], "| portals", portal_state,
        "| explored %d/%d" % (len(seen), len(TRI)), "| boss", boss_pos)
    host.get_png_screenshot("out/walk2_host.png")
    client.get_png_screenshot("out/walk2_client.png")
    host.stop()
    client.stop()
