from alttester import AltDriver
from bot import chars, hp
for app in ("BossHost", "BossClient"):
    d = AltDriver(port=13000, app_name=app, timeout=30)
    print(app, d.get_current_scene(), {k: (round(o.worldX, 2), round(o.worldY, 2), round(o.worldZ, 2), hp(o)) for k, o in chars(d).items() if str(k).startswith("Player")})
    d.get_png_screenshot("out/pos_%s.png" % app)
    d.stop()
