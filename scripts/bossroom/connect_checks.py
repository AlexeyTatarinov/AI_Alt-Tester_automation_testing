"""Join when nobody hosts, then host after it. Run after restart.ps1 (both copies in the main menu)."""
import subprocess
import time

from alttester import By

from net_leave import *

host, client = driver("BossHost"), driver("BossClient")
for d in (host, client):
    d.wait_for_current_scene_to_be("MainMenu", timeout=60)
    mute(d)


def texts(d):
    return [t.get_text().replace("\n", " ") for t in d.find_objects(By.COMPONENT, "TextMeshProUGUI") if t.get_text().strip()]


tap(client, By.NAME, "IP Start Button")
tap(client, By.PATH, "//IPPopup/Tab Buttons/JoinButton")
tap(client, By.NAME, "Join IP Connection Button")
start = time.time()
for t in (5, 20, 40):
    time.sleep(max(0, t - (time.time() - start)))
    print("%2d s after join with no host: scene %s | %s" % (t, client.get_current_scene(), texts(client)[-6:]), flush=True)
client.get_png_screenshot("out/conn_no_host.png")

# the player stays in the dialog: first the host appears, then the same JOIN button is pressed again
tap(host, By.NAME, "IP Start Button")
tap(host, By.NAME, "Host IP Connection Button")
host.wait_for_current_scene_to_be("CharSelect", timeout=30)
tap(client, By.NAME, "Join IP Connection Button")
time.sleep(12)
print("join again once a host exists: scene %s | host ids %s" % (client.get_current_scene(), nm_property(host, "ConnectedClientsIds")), flush=True)

# the other way: the copy that failed to join hosts itself (upstream issue 493, closed)
leave(client)
leave(host)
time.sleep(10)
print("back in menus: host %s, client %s" % (host.get_current_scene(), client.get_current_scene()))
host.stop()
client.stop()
subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", "restart.ps1"], check=True)
host, client = driver("BossHost"), driver("BossClient")
client.wait_for_current_scene_to_be("MainMenu", timeout=60)
mute(client)
mute(host)
tap(client, By.NAME, "IP Start Button")
tap(client, By.PATH, "//IPPopup/Tab Buttons/JoinButton")
tap(client, By.NAME, "Join IP Connection Button")
time.sleep(30)
tabs = client.find_objects(By.PATH, "//IPPopup/Tab Buttons/*")
print("tabs:", [t.name for t in tabs])
next(t for t in tabs if "Host" in t.name).tap()
time.sleep(1)
tap(client, By.NAME, "Host IP Connection Button")
time.sleep(10)
print("hosting after a failed join: scene %s" % client.get_current_scene())
client.get_png_screenshot("out/conn_host_after.png")
host.stop()
client.stop()
