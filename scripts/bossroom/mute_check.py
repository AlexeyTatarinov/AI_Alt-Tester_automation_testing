from alttester import AltDriver
from popups import mute
for app in ("BossHost", "BossClient"):
    d = AltDriver(port=13000, app_name=app, timeout=30)
    mute(d)
    print(app, "volume:", d.call_static_method("UnityEngine.AudioListener", "get_volume", "UnityEngine.AudioModule"))
    d.stop()
