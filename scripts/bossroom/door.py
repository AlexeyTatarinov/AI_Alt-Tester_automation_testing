from alttester import AltDriver, By
from switch import NEAR, walk
d = AltDriver(port=13000, app_name="BossClient", timeout=60)
walk(d, "PlayerAvatar1", NEAR)
for t in ("SwitchedDoor", "FloorSwitch"):
    print(t, [(o.name, round(o.worldX, 1), round(o.worldZ, 1)) for o in d.find_objects(By.COMPONENT, t)])
d.stop()
