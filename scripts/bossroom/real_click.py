"""Real mouse movement through AltTester. Run after two_players.py. Prints the selected UI object, clears it, clicks."""
import math, time
from alttester import AltDriver, By, AltKeyCode
from bot import chars

ES = ("UnityEngine.EventSystems.EventSystem", "UnityEngine.UI")
d = AltDriver(port=13000, app_name="BossClient", timeout=60)
h = AltDriver(port=13000, app_name="BossHost", timeout=60)
for n in ("CheatsPopupPanel", "HowToPlayPopupPanel", "NetworkSimulatorPopupPanel"):
    d.find_object(By.NAME, n).call_component_method("UnityEngine.GameObject", "SetActive", "UnityEngine.CoreModule", parameters=[False])
es = d.find_object(By.NAME, "EventSystem")

def selected():
    try:
        return es.get_component_property(ES[0], "currentSelectedGameObject.name", ES[1])
    except Exception as e:
        return "none (%s)" % type(e).__name__

def try_click(label, dx, dy, key):
    a = chars(d)["PlayerAvatar1"]
    d.move_mouse({"x": a.x + dx, "y": a.y + dy}, duration=0.2)
    d.key_down(key); time.sleep(1.0); d.key_up(key); time.sleep(2)
    b, hb = chars(d)["PlayerAvatar1"], chars(h)["PlayerAvatar1"]
    walked = math.hypot(b.worldX - a.worldX, b.worldZ - a.worldZ)
    print("%s %s (%d,%d): walked %.2f, copies differ %.2f, selected: %s" % (
        label, key.name, dx, dy, walked, math.hypot(b.worldX - hb.worldX, b.worldZ - hb.worldZ), selected()))

print("selected at start:", selected())
print("client window focused:", d.call_static_method("UnityEngine.Application", "get_isFocused", "UnityEngine.CoreModule"))
try_click("as is", 200, 0, AltKeyCode.Mouse0)
for dx, dy in ((200, 0), (0, 120), (-200, 0)):
    es.call_component_method(ES[0], "SetSelectedGameObject", ES[1], parameters=[None])
    try_click("cleared", dx, dy, AltKeyCode.Mouse0)
d.stop(); h.stop()
