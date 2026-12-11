"""Where are the heroes: on the NavMesh? Which triangle, how big is that walkable patch, is it joined to the level?"""
import json, math
from alttester import AltDriver
from bot import chars
d = AltDriver(port=13000, app_name="BossHost", timeout=30)
w = chars(d)
heroes = {k: (o.worldX, o.worldY, o.worldZ) for k, o in w.items() if str(k).startswith("Player")}
print("heroes:", {k: tuple(round(v, 1) for v in p) for k, p in heroes.items()})
for k, p in heroes.items():
    try:
        r = d.call_static_method("UnityEngine.AI.NavMesh", "SamplePosition", "UnityEngine.AIModule",
                                 parameters=[{"x": p[0], "y": p[1], "z": p[2]}, {}, 1.0, -1])
        print(k, "SamplePosition:", str(r)[:200])
    except Exception as e:
        print(k, "SamplePosition failed:", type(e).__name__, str(e)[:150])
d.get_png_screenshot("out/void_host.png")
d.stop()
nav = json.load(open("out/navmesh.json"))
tris = nav["tris"]
for k, p in heroes.items():
    best = min(tris, key=lambda t: math.hypot(sum(q[0] for q in t) / 3 - p[0], sum(q[1] for q in t) / 3 - p[2]))
    print(k, "nearest navmesh triangle:", [tuple(round(v, 1) for v in q) for q in best])
