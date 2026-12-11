"""F2: every ability of the two heroes against each kind of destructible (pot, crystal, pillar, spawner portal).
Run on a fresh game after two_players.py (any two classes). Setup (teleports, god mode, enemies off) uses the dev cheats."""
import sys, time
from edge import *
from bot import SENDER, hp

LOG = r"C:\Games\BossRoom_build\host.log"
host, client = driver("BossHost"), driver("BossClient")
for d in (host, client):
    cheat(d, "ToggleGodMode")
cheat(host, "TogglePortals")
ch = chars(host)
for n in ("PlayerAvatar0", "PlayerAvatar1"):
    put(host, ch[n], 40, 4)
time.sleep(5)
for n in ("PlayerAvatar0", "PlayerAvatar1"):
    put(host, chars(host)[n], 37.8, 34.8)
time.sleep(8)
# no KillAllEnemies here: in the hall it kills the boss, which ends the game with a win
mark = len(open(LOG, encoding="utf-8", errors="ignore").read())


def nid(o):
    return o.get_component_property("Unity.Netcode.NetworkObject", "NetworkObjectId", "Unity.Netcode.Runtime")


def pool(kind):
    return sorted((o for o in host.find_objects(By.COMPONENT, BRK) if o.name.startswith(kind)), key=lambda o: (o.worldX, o.worldZ))


def gone(d, objid):
    return not any(o.id == objid for o in d.find_objects(By.COMPONENT, BRK))


def state(d, target_id, name):
    for o in d.find_objects(By.COMPONENT, BRK):
        if o.id == target_id:
            v = rd(o, BRK, "IsBroken")
            return "broken" if v is True else ("intact" if v is False else str(v))
    return "gone"


kinds = [("pot", "BreakablePot"), ("crystal", "BreakableCrystal"), ("pillar", "BreakablePillar"), ("portal", "EnemySpawner")]
used = {k: 0 for k, _ in kinds}
rows, diffs = [], []
for who, d_ctrl, hero in (("host hero", host, "PlayerAvatar0"), ("client hero", client, "PlayerAvatar1")):
    me = chars(d_ctrl)[hero]
    cls = me.get_component_property(SC, "CharacterClass.CharacterType", ASM)
    skills = [me.get_component_property(SC, "CharacterClass.Skill%d.ActionID.ID" % i, ASM) for i in (1, 2, 3)]
    for kind, prefix in kinds:
        for si, sk in enumerate(skills, 1):
            targets = pool(prefix)
            if prefix == "EnemySpawner":
                targets = [o for o in host.find_objects(By.COMPONENT, PORT)]
            if used[kind] >= len(targets):
                rows.append((who, cls, si, kind, "no target left")); print(rows[-1], flush=True); continue
            t = targets[used[kind]]; used[kind] += 1
            tid, tx, tz = t.id, t.worldX, t.worldZ
            if sk is None: continue
            put(host, chars(host)[hero], tx + 1.2, tz)
            time.sleep(2)
            try:
                chars(d_ctrl)[hero].call_component_method(SENDER, "RequestAction", ASM, parameters=[{"ID": sk}, 4, nid(t)])
            except Exception as e:
                rows.append((who, cls, si, kind, "ERR " + type(e).__name__)); print(rows[-1], flush=True); continue
            time.sleep(4)
            if prefix == "EnemySpawner":
                a = "gone" if not any(o.id == tid for o in host.find_objects(By.COMPONENT, PORT)) else "alive"
                b = "gone" if not any(o.id == tid for o in client.find_objects(By.COMPONENT, PORT)) else "alive"
            else:
                a, b = state(host, tid, kind), state(client, tid, kind)
            rows.append((who, cls, si, kind, "host %s | client %s" % (a, b)))
            if a != b:
                diffs.append(rows[-1])
            print(rows[-1], flush=True)
log = open(LOG, encoding="utf-8", errors="ignore").read()[mark:]
bad = [l for l in log.splitlines() if "Exception" in l or "NullReference" in l]
print("DIFFERENT copies:", len(diffs), diffs[:5])
print("host log errors:", len(bad), [b[:120] for b in bad[:3]])
host.stop(); client.stop()
