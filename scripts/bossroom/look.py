from alttester import AltDriver, By
from bot import chars, hp
for app in ("BossHost", "BossClient"):
    d = AltDriver(port=13000, app_name=app, timeout=60)
    names = sorted({o.name for o in d.get_all_elements() if any(w in o.name for w in ("Popup", "Panel"))})
    print(app, "popups/panels enabled:", names)
    d.get_png_screenshot("bossroom/out/look_%s.png" % app)
    if app == "BossHost":
        for t in ("SwitchedDoor", "FloorSwitch", "EnemyPortal", "Breakable"):
            print(t, [(o.name, round(o.worldX, 1), round(o.worldZ, 1)) for o in d.find_objects(By.COMPONENT, t)])
        print("chars", [(str(k), o.name, round(o.worldX), round(o.worldZ), hp(o)) for k, o in chars(d).items()])
    d.stop()
