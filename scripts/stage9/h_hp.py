from g9 import *
import sys
sys.path.insert(0, r"Test_Ai\scripts\stage9")
F = os.path.join(R9, "cc98_run2.json"); R = {"locations": {}, "fights": []}
def dump(): jdump(F, R)
prestage("hp"); off = log_mark(); hyg("start")


def prop(o, p, comp="Damageable"):
    try: return o.get_component_property(comp, p, ASM)
    except Exception as e: return "ERR " + type(e).__name__


def enemies():
    out = []
    for o in d.find_objects(By.COMPONENT, "Damageable", enabled=True):
        if o.name.startswith("PigChef"): continue
        out.append(o)
    return out


def pos(o):
    o.update_object(); return (o.worldX, o.worldY, o.worldZ)


def info(o):
    return {"name": o.name, "id": o.id, "config": str(prop(o, "_healthConfigSO.name"))[:60], "InitialHealth": prop(o, "_healthConfigSO.InitialHealth"),
            "health": prop(o, "_currentHealthSO.CurrentHealth"), "GetHit": prop(o, "GetHit"), "IsDead": prop(o, "IsDead"), "pos": [round(v, 2) for v in pos(o)]}


def near(o, dist=1.1):
    cp = pos(o); pp = ppos(); vx, vz = pp[0] - cp[0], pp[2] - cp[2]; n = math.hypot(vx, vz)
    if n < 0.2: vx, vz, n = -1, 0, 1
    teleport("T1", cp[0] + vx / n * dist, cp[1] + 0.3, cp[2] + vz / n * dist)


def fight(o, loc):
    f = {"location": loc, "start": info(o), "swings": []}; R["fights"].append(f); dump()
    print("fight", f["start"], flush=True)
    counted = 0
    autosync(True)
    try:
        near(o, 1.3); time.sleep(1.0)
        for n in range(1, 21):
            try:
                if dxz(ppos(), pos(o)) > 1.5: near(o, 1.1); time.sleep(0.4)
                step_towards(pos(o), 0.08)
                b = (prop(o, "_currentHealthSO.CurrentHealth"), prop(o, "IsDead"))
                key("F", 0.1)
                flags = []
                for i in range(4):
                    flags.append((prop(o, "_currentHealthSO.CurrentHealth"), prop(o, "GetHit"), prop(o, "IsDead"))); time.sleep(0.15)
                a = flags[-1]
                hit = any(x[1] is True or x[2] is True or (isinstance(x[0], int) and x[0] != b[0]) for x in flags)
                if hit: counted += 1
                s = {"swing": n, "before": b, "reads_hp_gethit_isdead": flags, "counted": hit, "counted_total": counted, "dist": round(dxz(ppos(), pos(o)), 2), "player_hp": health()}
            except Exception as e:
                s = {"swing": n, "err": "%s: %s" % (type(e).__name__, str(e)[:120]), "counted_total": counted}
            f["swings"].append(s); dump(); print(json.dumps(s, ensure_ascii=False), flush=True)
            if "err" in s or any(x[2] is True for x in s.get("reads_hp_gethit_isdead", [])):
                break
            time.sleep(2.0)
    finally:
        autosync(False)
    f["counted"] = counted
    f["died"] = any(x[2] is True for s in f["swings"] for x in s.get("reads_hp_gethit_isdead", []))
    time.sleep(4)
    f["still_present"] = any(e.id == o.id for e in enemies())
    dump(); print("=> died", f["died"], "counted hits", counted, "swings", len(f["swings"]), "present", f["still_present"], flush=True)


try:
    guard.restore_window("hp new game")
    print("new game", new_game(), "ready", wait_ready(45), flush=True); time.sleep(10)
    START = time.time()
    for loc in ("Mountain_Cave", "Field_Farms", "Field_Hill"):
        if time.time() - START > 8 * 60: R["stopped"] = "лимит времени перед " + loc; break
        autosync(False)
        ok = goto_loc(loc); print("goto", loc, ok, flush=True)
        if not ok[0]: R["locations"][loc] = "не загрузилась"; continue
        wait_ready(40); time.sleep(3); hyg("tick")
        es = enemies()
        R["locations"][loc] = [info(e) for e in es]; dump()
        print(loc, [(x["name"], x["config"], x["InitialHealth"], x["health"]) for x in R["locations"][loc]], flush=True)
        done = {}
        for e in es:
            kind = e.name.split(" (")[0]
            if done.get(kind, 0) >= 2 or kind in ("Gluecose_FarmAttack",): continue
            if not any(k in kind for k in ("PlantCritter", "Klipper", "Groen", "Rock", "Critter")): continue
            done[kind] = done.get(kind, 0) + 1
            fight(e, loc)
finally:
    autosync(False)
    R["exc"] = exc_summary(off); dump(); print("exc", R["exc"]["total"], R["exc"]["by_type"], R["exc"]["first_stacks"])
