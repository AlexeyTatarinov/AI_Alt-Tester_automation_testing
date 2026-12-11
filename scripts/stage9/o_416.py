from g9 import *
PALM = (-197.95, -6.30, -394.87); SPAWN = (-195.58, -9.42, -376.9)
F = os.path.join(R9, "old_416_diag.json"); R = {"tries": []}
prestage("416"); off = log_mark(); hyg("start")
def pr(p):
    o = pig()
    try: return o.get_component_property("Protagonist", p, ASM)
    except Exception as e: return "ERR " + type(e).__name__
try:
    guard.restore_window("416"); print(new_game(), wait_ready(45), flush=True); time.sleep(6)
    vx, vz = SPAWN[0] - PALM[0], SPAWN[2] - PALM[2]; m = math.hypot(vx, vz)
    for n in range(1, 4):
        autosync(True); teleport("T1", PALM[0] + vx / m * 3, PALM[1] + 0.5, PALM[2] + vz / m * 3); time.sleep(2.0); autosync(False)
        r = {"n": n, "path": []}; last = dxz(ppos(), PALM); still = 0
        for i in range(25):
            step_towards(PALM, 0.15); time.sleep(0.2); p = ppos(); dist = dxz(p, PALM)
            r["path"].append([round(v, 2) for v in p] + [round(dist, 2), pstate()])
            still = still + 1 if dist > last - 0.03 else 0; last = min(last, dist)
            if still >= 2: break
        r["stop_dist"] = round(dxz(ppos(), PALM), 2); r["state"] = pstate()
        r["lastHit"] = {k: str(pr("lastHit." + k)) for k in ("collider.name", "normal", "point")}
        p0 = ppos()
        for k in ("S", "W", "A", "D"):
            key(k, 0.5); time.sleep(0.3)
        r["moved_after_keys"] = round(dxz(p0, ppos()), 2); r["state_after_keys"] = pstate()
        R["tries"].append(r); jdump(F, R)
        print(n, r["stop_dist"], r["state"], r["lastHit"], "moved", r["moved_after_keys"], r["state_after_keys"], "start", r["path"][0][:3], "end", r["path"][-1][:3], flush=True)
        if r["state_after_keys"] == "Sliding":
            d.get_png_screenshot(os.path.join(R9, "shots", "416_stuck_%d.png" % n)); break
finally:
    autosync(False); R["exc"] = exc_summary(off); jdump(F, R); print("exc", R["exc"]["by_type"])
