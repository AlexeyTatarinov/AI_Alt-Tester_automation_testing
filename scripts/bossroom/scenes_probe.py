from alttester import AltDriver, By
from bot import chars
d = AltDriver(port=13000, app_name="BossHost", timeout=60)
print("loaded:", d.get_all_loaded_scenes())
for o in d.find_objects(By.COMPONENT, "ServerAdditiveSceneLoader"):
    for comp in ("UnityEngine.BoxCollider", "UnityEngine.SphereCollider"):
        try:
            c = o.get_component_property(comp, "center", "UnityEngine.PhysicsModule")
            s = o.get_component_property(comp, "size" if "Box" in comp else "radius", "UnityEngine.PhysicsModule")
            sc = o.get_component_property("UnityEngine.Transform", "lossyScale", "UnityEngine.CoreModule")
            print(o.name, (round(o.worldX), round(o.worldZ)), comp.split(".")[-1], "center", {k: c[k] for k in "xyz"}, "size", s if not isinstance(s, dict) else {k: s[k] for k in "xyz"}, "scale", {k: sc[k] for k in "xyz"})
        except Exception as e:
            pass
w = chars(d)
print({k: (round(o.worldX), round(o.worldZ)) for k, o in w.items() if str(k).startswith("Player")})
print("portals", [(p.name, round(p.worldX), round(p.worldZ), p.get_component_property("Unity.BossRoom.Gameplay.GameplayObjects.Breakable", "IsBroken", "Unity.BossRoom.Gameplay")) for p in d.find_objects(By.COMPONENT, "EnemyPortal")])
d.stop()
