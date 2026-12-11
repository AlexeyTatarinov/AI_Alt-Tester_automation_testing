import time
from alttester import AltDriver, By
from bot import chars, move
from switch import NEAR, state
h = AltDriver(port=13000, app_name="BossHost", timeout=60)
c = AltDriver(port=13000, app_name="BossClient", timeout=60)
def pos(d):
    return {k: (round(o.worldX, 1), round(o.worldY, 1), round(o.worldZ, 1)) for k, o in chars(d).items() if str(k).startswith("Player")}
h.find_object(By.COMPONENT, "DebugCheatsManager").call_component_method("Unity.BossRoom.DebugCheats.DebugCheatsManager", "KillAllEnemies", "Unity.BossRoom.DebugCheats", parameters=[]); time.sleep(3)
print("now: host view", pos(h), state(h), "\n     client view", pos(c), state(c))
move(c, chars(c)["PlayerAvatar1"], *NEAR)
for i in range(8):
    time.sleep(2)
    print(i * 2 + 2, "s", pos(h), state(h))
print("switch objects", [(o.worldX, o.worldY, o.worldZ) for o in h.find_objects(By.COMPONENT, "FloorSwitch")])
c.get_png_screenshot("out/diag.png")
h.stop(); c.stop()
