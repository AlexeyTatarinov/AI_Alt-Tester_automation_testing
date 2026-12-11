"""L5, clean: the client quits while fainted and comes back. Run after a fresh two_players.py."""
from net_leave import *

host, client = driver("BossHost"), driver("BossClient")
cheat(host, "TogglePortals")
cheat(host, "KillAllEnemies")
time.sleep(2)
print("enemies:", len(npcs(host)))
put(host, other(host), 8.0, 2.0)
time.sleep(1)
other(host).call_component_method(SC, "ReceiveHP", ASM, parameters=[None, -5000])
time.sleep(2)
print("before leave:", avatars(host))
leave(client)
time.sleep(8)
print("host scene after leave:", host.get_current_scene(), "|", host_view(host) if host.get_current_scene() == "BossRoom" else "")
print("client scene after rejoin:", join(client))
time.sleep(5)
print("host scene:", host.get_current_scene(), "client scene:", client.get_current_scene())
for name, d in (("host", host), ("client", client)):
    if d.get_current_scene() == "BossRoom":
        print("  ", name, "copy:", avatars(d))
client.get_png_screenshot("out/net_faint.png")
host.get_png_screenshot("out/net_faint_host.png")
host.stop()
client.stop()
