"""Why does AltTester mouse input not move the hero? Run after two_players.py."""
import math, time
from alttester import AltDriver, By, AltKeyCode
from bot import chars

d = AltDriver(port=13000, app_name="BossClient", timeout=60)
for n in ("CheatsPopupPanel", "HowToPlayPopupPanel", "NetworkSimulatorPopupPanel"):
    d.find_object(By.NAME, n).call_component_method("UnityEngine.GameObject", "SetActive", "UnityEngine.CoreModule", parameters=[False])
time.sleep(1)
me = chars(d)["PlayerAvatar1"]
p = {"x": me.x + 200, "y": me.y}
d.move_mouse(p, duration=0.3)
time.sleep(0.5)

def static(comp, prop, asm):
    try:
        return d.find_object(By.NAME, "EventSystem").get_component_property(comp, prop, asm)
    except Exception as e:
        return type(e).__name__ + ": " + str(e)[:150]

def call(comp, method, asm, params=()):
    try:
        return d.call_static_method(comp, method, asm, parameters=list(params))
    except Exception as e:
        return type(e).__name__ + ": " + str(e)[:150]

IS = "Unity.InputSystem"
print("hero screen", me.x, me.y, "target", p)
try:
    o = d.find_object_at_coordinates(p); print("UI at target:", o.name if o else None)
except Exception as e:
    print("UI at target:", type(e).__name__)
print("pointer over UI:", d.find_object(By.NAME, "EventSystem").call_component_method("UnityEngine.EventSystems.EventSystem", "IsPointerOverGameObject", "UnityEngine.UI", parameters=[]))
print("Mouse.current name:", call("UnityEngine.InputSystem.Mouse", "current.get_name", IS))
print("Mouse position:", call("UnityEngine.InputSystem.Mouse", "current.position.ReadValue", IS))
d.key_down(AltKeyCode.Mouse0); time.sleep(0.3)
print("held: leftButton", call("UnityEngine.InputSystem.Mouse", "current.leftButton.ReadValue", IS), "mouse", call("UnityEngine.InputSystem.Mouse", "current.get_name", IS))
d.key_up(AltKeyCode.Mouse0)
d.stop()
