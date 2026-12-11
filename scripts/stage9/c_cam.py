from g9 import *
F = os.path.join(R9, "camera.json"); R = {"keys": [], "mouse_no_rmb": [], "mouse_rmb": []}
def dump(): jdump(F, R)
IS = "Unity.InputSystem"
prestage("cam"); off = log_mark(); hyg("start")
guard.restore_window("cam new game")
print("new game", new_game(), "ready", wait_ready(45), flush=True); time.sleep(6)
cm = first("CameraManager")


def cam():
    s = {"x": rd(cm, "CameraManager", "freeLookVCam.m_XAxis.Value"), "y": rd(cm, "CameraManager", "freeLookVCam.m_YAxis.Value"),
         "in_x": rd(cm, "CameraManager", "freeLookVCam.m_XAxis.m_InputAxisValue")}
    o = d.find_object(By.NAME, "Main Camera", enabled=True)
    e = o.get_component_property("UnityEngine.Transform", "eulerAngles", CORE)
    s["yaw"] = round(e["y"], 2); s["pitch"] = round(e["x"], 2)
    return s


def delta(a, b):
    return {"dyaw": round((b["yaw"] - a["yaw"] + 180) % 360 - 180, 2), "dpitch": round((b["pitch"] - a["pitch"] + 180) % 360 - 180, 2),
            "dx": round(b["x"] - a["x"], 3), "dy": round(b["y"] - a["y"], 4)}


def devices():
    out = {}
    n = sg("UnityEngine.InputSystem.InputSystem", "devices.Count", IS); out["count"] = n
    if isinstance(n, int):
        out["names"] = [sg("UnityEngine.InputSystem.InputSystem", "devices[%d].name" % i, IS) for i in range(n)]
    out["Mouse.current.name"] = sg("UnityEngine.InputSystem.Mouse", "current.name", IS)
    return out


try:
    R["state"] = sname(gstate()); R["start"] = cam(); R["devices_before"] = devices()
    time.sleep(3); R["idle_3s"] = delta(R["start"], cam())
    print("start", R["start"], "idle", R["idle_3s"], "\ndevices", R["devices_before"], flush=True)
    for k in ("L", "J", "I", "K"):
        a = cam(); key(k, 1.0); time.sleep(1.5); b = cam()
        r = {"key": k, "hold_s": 1.0, "before": a, "after": b, "delta": delta(a, b)}; R["keys"].append(r); dump()
        print(k, r["delta"], flush=True)

    def move(x, y):
        d.move_mouse({"x": x, "y": y}, duration=0.3, wait=True)

    move(300, 200); time.sleep(1.5)
    R["devices_after_move"] = devices(); print("devices after move", R["devices_after_move"], flush=True)
    for i, x in enumerate((600, 300, 600)):
        a = cam(); move(x, 200); time.sleep(1.5); b = cam()
        r = {"n": i + 1, "to_x": x, "delta": delta(a, b), "in_x_after": b["in_x"]}; R["mouse_no_rmb"].append(r); dump(); print("noRMB", r, flush=True)
    move(300, 200); time.sleep(1.0)
    for i, x in enumerate((600, 300, 600)):
        a = cam(); d.key_down(AltKeyCode.Mouse1); time.sleep(0.4)
        try:
            move(x, 200); time.sleep(0.4)
        finally:
            d.key_up(AltKeyCode.Mouse1)
        time.sleep(1.5); b = cam()
        r = {"n": i + 1, "to_x": x, "delta": delta(a, b), "in_x_after": b["in_x"]}; R["mouse_rmb"].append(r); dump(); print("RMB", r, flush=True)
    R["devices_end"] = devices(); print("devices end", R["devices_end"], flush=True)
    R["state_end"] = sname(gstate())
finally:
    R["exc"] = exc_summary(off); dump(); print("state", R.get("state"), R.get("state_end"), "exc", R["exc"]["by_type"], flush=True)
