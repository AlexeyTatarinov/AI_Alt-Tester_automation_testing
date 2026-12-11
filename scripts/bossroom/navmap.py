"""Save the game's NavMesh (out/navmesh.json) and draw it with portals, crystals and the boss (out/navmap.png)."""
import json
from alttester import AltDriver, By
from PIL import Image, ImageDraw
d = AltDriver(port=13000, app_name="BossHost", timeout=60)
r = d.call_static_method("UnityEngine.AI.NavMesh", "CalculateTriangulation", "UnityEngine.AIModule", parameters=[])
V = [(v["x"], v["z"]) for v in r["vertices"]]
I = r["indices"]
tris = [(V[I[k]], V[I[k+1]], V[I[k+2]]) for k in range(0, len(I), 3)]
marks = []
for o in d.find_objects(By.COMPONENT, "EnemyPortal"):
    marks.append(("P", o.worldX, o.worldZ))
for o in d.find_objects(By.COMPONENT, "Breakable"):
    if "Crystal" in o.name:
        marks.append(("c", o.worldX, o.worldZ))
for o in d.find_objects(By.COMPONENT, "ServerCharacter"):
    if "Boss" in o.name:
        marks.append(("B", o.worldX, o.worldZ))
d.stop()
json.dump({"tris": tris, "marks": marks}, open("out/navmesh.json", "w"))
xs = [p[0] for t in tris for p in t]; zs = [p[1] for t in tris for p in t]
print("tris", len(tris), "x %.0f..%.0f z %.0f..%.0f" % (min(xs), max(xs), min(zs), max(zs)))
S, x0, z1 = 6, min(xs) - 5, max(zs) + 5
W, H = int((max(xs) - x0 + 5) * S), int((z1 - min(zs) + 5) * S)
img = Image.new("RGB", (W, H), "white"); g = ImageDraw.Draw(img)
f = lambda x, z: ((x - x0) * S, (z1 - z) * S)
for t in tris:
    g.polygon([f(*p) for p in t], fill=(200, 220, 255), outline=(170, 190, 230))
col = {"P": "purple", "c": "red", "B": "black"}
for k, x, z in marks:
    X, Z = f(x, z); rr = 7 if k != "c" else 4
    g.ellipse((X - rr, Z - rr, X + rr, Z + rr), fill=col[k]); g.text((X + 8, Z - 6), "%s(%.0f,%.0f)" % (k, x, z), fill=col[k])
img.save("out/navmap.png"); print(marks)
