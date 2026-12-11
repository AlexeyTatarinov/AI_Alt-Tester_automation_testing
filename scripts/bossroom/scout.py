"""List level objects the host copy has loaded: portals, crystals, doors, switches, enemies, boss."""
from collections import Counter
from alttester import AltDriver, By
d = AltDriver(port=13000, app_name="BossHost", timeout=60)
for comp in ("EnemyPortal", "Breakable", "SwitchedDoor", "FloorSwitch", "InteractiveBossDoor", "ServerSceneTrigger", "ClientSceneLoader"):
    try:
        objs = d.find_objects(By.COMPONENT, comp)
    except Exception as e:
        objs = []
    print(comp, len(objs))
    for o in objs:
        print("   %-40s (%.1f, %.1f)" % (o.name, o.worldX, o.worldZ))
ch = d.find_objects(By.COMPONENT, "ServerCharacter")
print("characters", Counter(o.name.split("(")[0].strip() for o in ch))
for o in ch:
    if "Boss" in o.name or "Player" in o.name:
        print("   %-30s (%.1f, %.1f)" % (o.name, o.worldX, o.worldZ))
print("scenes:", [s for s in d.get_all_loaded_scenes()])
d.stop()
