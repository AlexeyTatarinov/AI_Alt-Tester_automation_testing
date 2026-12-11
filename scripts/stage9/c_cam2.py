from g9 import *
prestage("cam2"); R = {}
def yaw():
    return d.find_object(By.NAME, "Main Camera", enabled=True).get_component_property("UnityEngine.Transform", "eulerAngles", CORE)["y"]
for k in ("L", "J", "L", "J"):
    a = yaw(); key(k, 0.2); time.sleep(1.5); b = yaw()
    r = round((b - a + 180) % 360 - 180, 2); R.setdefault(k, []).append(r); print(k, 0.2, r, flush=True)
jdump(os.path.join(R9, "camera_short.json"), R)
