from alttester import AltDriver, By

for app in ("BossHost", "BossClient"):
    d = AltDriver(host="127.0.0.1", port=13000, app_name=app, timeout=60)
    try:
        print("==", app, "scene:", d.get_current_scene())
        for o in d.find_objects_which_contain(By.COMPONENT, "Button"):
            texts = []
            try:
                texts = [c.get_text() for c in o.find_objects_from_object(By.PATH, "//*[@component=TextMeshProUGUI]")]
            except Exception as e:
                texts = [type(e).__name__]
            print("  ", o.name, o.id, o.enabled, texts[:3])
    finally:
        d.stop()
