"""On the owner's request: revive the client's hero and switch God Mode on in both copies (dev-build cheats)."""
import time
from alttester import AltDriver, By
from bot import chars, hp
C = "Unity.BossRoom.DebugCheats.DebugCheatsManager"
host = AltDriver(port=13000, app_name="BossHost", timeout=60)
client = AltDriver(port=13000, app_name="BossClient", timeout=60)
def cheat(d, method):
    d.find_object(By.COMPONENT, "DebugCheatsManager").call_component_method(C, method, "Unity.BossRoom.DebugCheats", parameters=[])
    time.sleep(1.5)
def show(label):
    print(label, [(k, hp(o)) for k, o in sorted(((k, o) for k, o in chars(host).items() if str(k).startswith("PlayerAvatar")))])
show("before")
cheat(client, "HealPlayer")
for d in (host, client):
    cheat(d, "ToggleGodMode")
show("after")
host.stop(); client.stop()
