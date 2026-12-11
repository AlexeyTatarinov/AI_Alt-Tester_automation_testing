import json, time
from alttester import AltDriver
d = AltDriver(port=13000, app_name="BossHost", timeout=60)
t = time.time()
try:
    r = d.call_static_method("UnityEngine.AI.NavMesh", "CalculateTriangulation", "UnityEngine.AIModule", parameters=[])
    s = json.dumps(r)
    print("len", len(s), "time %.1f" % (time.time() - t), type(r))
    if isinstance(r, dict):
        print(list(r.keys()), len(r.get("vertices", [])), str(r.get("vertices", [])[:3]))
    else:
        print(s[:500])
except Exception as e:
    print("ERR", type(e).__name__, e)
d.stop()
