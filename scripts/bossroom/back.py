import time
from alttester import AltDriver
from bot import chars, move
d = AltDriver(port=13000, app_name="BossClient", timeout=30)
me = lambda: chars(d)["PlayerAvatar1"]
for target in ((26.0, 0.0, 33.0), (28.0, 0.0, 28.0)):
    a = me(); move(d, a, *target); time.sleep(8); b = me()
    print("asked", target, "from (%.1f, %.1f) now (%.1f, %.1f)" % (a.worldX, a.worldZ, b.worldX, b.worldZ))
d.get_png_screenshot("out/dash_back.png")
d.stop()
