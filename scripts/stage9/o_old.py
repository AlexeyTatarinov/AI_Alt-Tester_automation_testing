from g9 import *
import sys
HARE = (-138.81, -3.85, -326.21); PALM = (-197.95, -6.30, -394.87); SPAWN = (-195.58, -9.42, -376.9)
n = int(sys.argv[1]); F = os.path.join(R9, "old_%d.json" % n); R = {"try": n}
def dump(): jdump(F, R)
prestage("old%d" % n); off = log_mark(); hyg("start")


def first_move():
    t0 = time.time(); i = 0; p0 = None
    while time.time() - t0 < 40:
        key("W" if (i // 2) % 2 == 0 else "S", 0.1); i += 1
        try:
            p = ppos()
            if p0 is None: p0 = p
            elif dxz(p, p0) > 0.1: return round(time.time() - t0, 2)
        except Exception:
            pass
        time.sleep(0.4)
    return None


try:
    # 262a: после New Game
    guard.restore_window("old")
    d.find_object(By.NAME, "Button New Game", enabled=False).click()
    for _ in range(15):
        time.sleep(0.4)
        try: d.find_object(By.NAME, "PopupButton - 1", enabled=False).click(); break
        except Exception: pass
    t = time.time()
    while time.time() - t < 60:
        try:
            if "Beach" in scenes() and pig(): break
        except Exception: pass
        time.sleep(0.2)
    R["262_new_game_s"] = first_move(); print("262 new game first move", R["262_new_game_s"], flush=True); dump()
    time.sleep(5)
    # 416: пальма
    autosync(True)
    vx, vz = SPAWN[0] - PALM[0], SPAWN[2] - PALM[2]; m = math.hypot(vx, vz)
    teleport("T1", PALM[0] + vx / m * 3, PALM[1] + 0.5, PALM[2] + vz / m * 3); time.sleep(2.0); autosync(False)
    last = dxz(ppos(), PALM); r = {"start_dist": round(last, 2), "approach": []}
    still = 0
    for i in range(25):
        step_towards(PALM, 0.15); time.sleep(0.2); dist = dxz(ppos(), PALM); r["approach"].append(round(dist, 2))
        still = still + 1 if dist > last - 0.03 else 0
        last = min(last, dist)
        if still >= 2: break
    p0 = ppos(); r["stop_dist"] = round(dxz(p0, PALM), 2); r["state_at_stop"] = pstate()
    away = (p0[0] + (p0[0] - PALM[0]) * 8, p0[1], p0[2] + (p0[2] - PALM[2]) * 8)
    key(choose_key(p0, away), 0.3); time.sleep(1.0); p1 = ppos()
    r["step_back_m"] = round(dxz(p0, p1), 2); r["state_after"] = pstate()
    moves = {}
    for k in ("W", "S", "A", "D"):
        a = ppos(); key(k, 0.5); time.sleep(0.4); moves[k] = round(dxz(a, ppos()), 2)
    r["moves"] = moves; r["state_end"] = pstate()
    R["416"] = r; print("416", r, flush=True); dump()
    # 483: E в диалоге
    autosync(True)
    ok = False
    for dist in (1.3, 1.1, 1.0, 1.5):
        teleport("T1", HARE[0] - 11, HARE[1] + 0.3, HARE[2]); time.sleep(1.5)
        teleport("T1", HARE[0] - dist, HARE[1] + 0.3, HARE[2]); time.sleep(2.0)
        for i in range(5):
            if hint_on(): ok = True; break
            step_towards(HARE, 0.12); time.sleep(0.4)
        if ok: break
    autosync(False)
    assert ok, "нет подсказки у BardHare"
    key("E", 0.1); time.sleep(1.5)
    r = {"dialog": dlg(), "first_line": line(), "E": []}
    for i in range(5):
        key("E", 0.1); time.sleep(1.0); r["E"].append(line())
    r["E_advanced"] = any(x != r["first_line"] for x in r["E"])
    key("Space", 0.1); time.sleep(1.0); r["after_space"] = line(); r["space_advanced"] = r["after_space"] != r["first_line"]
    k = 0
    while dlg() and gstate() != 0 and k < 30:
        key("Space", 0.1); k += 1; time.sleep(1.0)
    time.sleep(2); r["state_end"] = sname(gstate())
    R["483"] = r; print("483", r, flush=True); dump()
    # 262b: после загрузки через меню читов
    t0 = cheat_click("Town_Market")
    while time.time() - t0 < 30:
        time.sleep(0.2)
        try:
            if "Town_Market" in scenes() and "Beach" not in scenes() and pig_active(): break
        except Exception: pass
    if cheat_open(): key("C", 0.1)
    R["262_cheat_load_s"] = first_move(); print("262 cheat load first move", R["262_cheat_load_s"], flush=True)
except Exception as e:
    import traceback; traceback.print_exc(); R["error"] = "%s: %s" % (type(e).__name__, str(e)[:300]); print("ERR", R["error"], flush=True)
finally:
    autosync(False); R["exc"] = exc_summary(off); dump(); print("exc", R["exc"]["by_type"], flush=True)
