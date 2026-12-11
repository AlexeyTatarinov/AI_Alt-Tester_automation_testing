from alttester import AltDriver, By
d = AltDriver(port=13000, app_name="BossClient", timeout=30)
print([o.name for o in d.find_objects(By.PATH, "//IPPopup/Tab Buttons/*")], d.get_current_scene())
d.stop()
