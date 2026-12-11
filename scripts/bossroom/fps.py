"""Frames per second and focus of both copies; run any time."""
import time
from alttester import AltDriver

ds = {a: AltDriver(port=13000, app_name=a, timeout=30) for a in ("BossHost", "BossClient")}


def get(d, cls, prop):
    return d.call_static_method("UnityEngine." + cls, "get_" + prop, "UnityEngine.CoreModule")


for a, d in ds.items():
    t, f = time.time(), get(d, "Time", "frameCount")
    time.sleep(5)
    f2 = get(d, "Time", "frameCount")
    print(a, "focused", get(d, "Application", "isFocused"), "fps %.0f" % ((f2 - f) / (time.time() - t)),
          "| runInBackground", get(d, "Application", "runInBackground"), "target", get(d, "Application", "targetFrameRate"),
          "vsync", get(d, "QualitySettings", "vSyncCount"))
for d in ds.values():
    d.stop()
