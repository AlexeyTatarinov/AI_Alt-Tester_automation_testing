"""Run after stone.py: put the pot exactly on the switch centre (set on the host), then read the switch."""
import time
from alttester import AltDriver
from stone import pots, info
from switch import NEAR, state

host = AltDriver(port=13000, app_name="BossHost", timeout=60)
client = AltDriver(port=13000, app_name="BossClient", timeout=60)
pot = pots(host)[0]
pot.set_component_property("UnityEngine.Transform", "position", "UnityEngine.CoreModule", {"x": NEAR[0], "y": 0.0, "z": NEAR[2]})
time.sleep(4)
print("pot host:", info(host, pot.id))
print("pot client:", info(client, pots(client)[0].id))
print("switches: host", state(host), "client", state(client))
client.get_png_screenshot("bossroom/out/stone_center.png")
host.stop(); client.stop()
