"""Press S in the client and see what of the network stats window can be read. Run after two_players.py."""
import time

from alttester import AltKeyCode, By

from net_leave import *

d = driver("BossClient")
d.press_key(AltKeyCode.S)
time.sleep(5)
d.get_png_screenshot("out/netstats_client.png")
print("texts:", [t.get_text() for t in d.find_objects(By.COMPONENT, "TextMeshProUGUI") if "ms" in t.get_text() or "RTT" in t.get_text()])
mon = d.find_objects(By.COMPONENT, "RuntimeNetStatsMonitor", enabled=False)
print("monitors:", [m.name for m in mon])
for m in mon:
    for prop in ("Visible", "Configuration.DisplayElements.Count", "Configuration.name"):
        try:
            print(prop, m.get_component_property("Unity.Multiplayer.Tools.NetStatsMonitor.RuntimeNetStatsMonitor", prop,
                                                 "Unity.Multiplayer.Tools.NetStatsMonitor.Component"))
        except Exception as e:
            print(prop, type(e).__name__, str(e)[:200])
d.stop()
