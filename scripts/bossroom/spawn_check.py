"""Read-only: each portal's spawner flag and how many enemies stand within 12 m of it."""
import math, time
from alttester import AltDriver, By
from bot import chars
ASM = "Unity.BossRoom.Gameplay"
WS = "Unity.BossRoom.Gameplay.GameplayObjects.ServerWaveSpawner"
d = AltDriver(port=13000, app_name="BossHost", timeout=30)
w = chars(d)
foes = [o for k, o in w.items() if not str(k).startswith("Player") and "Boss" not in o.name]
print(time.strftime("%H:%M:%S"), "enemies on level:", len(foes))
for p in d.find_objects(By.COMPONENT, "EnemyPortal"):
    on = p.get_component_property(WS, "m_IsSpawnerEnabled", ASM)
    n = sum(1 for o in foes if math.hypot(o.worldX - p.worldX, o.worldZ - p.worldZ) < 12)
    print("portal (%.0f,%.0f) spawner on: %s, enemies within 12 m: %d" % (p.worldX, p.worldZ, on, n))
d.stop()
