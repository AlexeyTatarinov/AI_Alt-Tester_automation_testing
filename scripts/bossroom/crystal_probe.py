from alttester import AltDriver, By
d = AltDriver(port=13000, app_name="BossHost", timeout=60)
HP = "Unity.BossRoom.Gameplay.GameplayObjects.NetworkHealthState"
for o in d.find_objects(By.COMPONENT, "Breakable"):
    if "Crystal" in o.name or "Spawner" in o.name:
        try:
            h = o.get_component_property(HP, "HitPoints.Value", "Unity.BossRoom.Gameplay")
        except Exception as e:
            h = type(e).__name__
        print("%-22s (%.0f,%.0f) id %s hp %s" % (o.name, o.worldX, o.worldZ, o.id, h))
d.stop()
