from types import SimpleNamespace

from alttester import AltDriver, By

d = AltDriver(port=13000, app_name="BossHost", timeout=30)
seen = set()
for o in d.find_objects(By.PATH, "//AltTesterPrefab") + d.find_objects(By.PATH, "//AltTesterPrefab//*"):
    for c in o.get_all_components():
        name = c["componentName"]
        if "alt" in name.lower() and (name, o.name) not in seen:
            seen.add((name, o.name))
            try:
                methods = [str(m) for m in o.get_all_methods(SimpleNamespace(component_name=name, assembly_name=c["assemblyName"]))]
            except Exception as e:
                methods = [type(e).__name__]
            hits = [m for m in methods if any(w in m.lower() for w in ("stop", "close", "disconnect", "quit", "destroy", "restart", "connect"))]
            if hits:
                print(o.name, "|", name, c["assemblyName"], "|", hits)
d.stop()


d = AltDriver(port=13000, app_name="BossHost", timeout=30)
root = d.find_object(By.COMPONENT, "AltRunner")
kids = d.find_objects(By.PATH, "//AltTesterPrefab//*")
print("root components", root.get_all_components())
for o in kids:
    for c in o.get_all_components():
        if "UnityEngine." not in c["componentName"] and "TMPro" not in c["componentName"]:
            print("child", o.name, c)
for c in root.get_all_components() + [x for o in kids for x in o.get_all_components() if "AltDialog" in x["componentName"]]:
    if "Alt" in c["componentName"]:
        owner = root if c in root.get_all_components() else next(o for o in kids if c in o.get_all_components())
        print(c["componentName"], [str(m) for m in owner.get_all_methods(SimpleNamespace(component_name=c["componentName"], assembly_name=c["assemblyName"]))][:80])
d.stop()
