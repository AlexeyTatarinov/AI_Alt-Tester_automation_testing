from alttester import AltDriver, By
c = AltDriver(port=13000, app_name="BossClient", timeout=60)
m = c.find_objects(By.COMPONENT, "NetworkSimulatorUIMediator", enabled=False)
print("mediators", [o.name for o in m])
for d in c.find_objects(By.COMPONENT, "TMP_Dropdown", enabled=False):
    try:
        print(d.name, str(d.get_component_property("TMPro.TMP_Dropdown", "options", "Unity.TextMeshPro", max_depth=3))[:700])
    except Exception as e:
        print(d.name, type(e).__name__, str(e)[:200])
c.stop()
