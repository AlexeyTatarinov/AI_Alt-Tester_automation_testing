"""Second reproduction: kill the host, watch the client, then try the way out the player has."""
import subprocess, time
from alttester import AltDriver, By
c = AltDriver(port=13000, app_name="BossClient", timeout=30)
subprocess.run(["powershell", "-NoProfile", "-Command", "Get-Process BossRoom | Where-Object Path -like '*\host\*' | Stop-Process -Force"], check=True)
for t in (15, 45, 90):
    time.sleep(t - (0 if t == 15 else (15 if t == 45 else 45)))
    print("%d s after kill: scene %s" % (t, c.get_current_scene()), flush=True)
c.get_png_screenshot("out/net_host_kill_2.png")
c.find_object(By.COMPONENT, "ConnectionManager").call_component_method("Unity.BossRoom.ConnectionManagement.ConnectionManager", "RequestShutdown", "Unity.BossRoom.ConnectionManagement", parameters=[])
time.sleep(8)
print("after the quit request: scene", c.get_current_scene())
c.get_png_screenshot("out/net_host_kill_quit.png")
c.stop()
