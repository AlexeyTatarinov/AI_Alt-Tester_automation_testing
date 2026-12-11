from alttester import AltDriver, By
d = AltDriver(port=13000, app_name="BossHost", timeout=60)
for o in d.find_objects(By.COMPONENT, "ServerAdditiveSceneLoader"):
    n = o.get_component_property("Unity.Multiplayer.Samples.Utilities.ServerAdditiveSceneLoader", "m_SceneName", "Unity.Multiplayer.Samples.Utilities")
    print("%-35s %-22s (%.1f, %.1f)" % (o.name, n, o.worldX, o.worldZ))
d.stop()
