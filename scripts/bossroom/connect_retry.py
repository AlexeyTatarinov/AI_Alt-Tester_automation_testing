"""Failed join, then: press JOIN again with a host up; close the dialog's way out and join; host after a failed join."""
import subprocess
import time

from alttester import By

from net_leave import *


def restart():
    subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", "restart.ps1"], check=True)
    h, c = driver("BossHost"), driver("BossClient")
    for d in (h, c):
        d.wait_for_current_scene_to_be("MainMenu", timeout=60)
        mute(d)
    return h, c


def failed_join(c):
    tap(c, By.NAME, "IP Start Button")
    tap(c, By.PATH, "//IPPopup/Tab Buttons/JoinButton")
    tap(c, By.NAME, "Join IP Connection Button")
    time.sleep(30)


def start_host(h):
    tap(h, By.NAME, "IP Start Button")
    tap(h, By.NAME, "Host IP Connection Button")
    h.wait_for_current_scene_to_be("CharSelect", timeout=30)


host, client = restart()
failed_join(client)
start_host(host)
for i in (1, 2):
    tap(client, By.NAME, "Join IP Connection Button")
    time.sleep(15)
    print("JOIN again, press %d: client %s | host ids %s" % (i, client.get_current_scene(), nm_property(host, "ConnectedClientsIds")), flush=True)
leave(client)  # what the cancel buttons call
time.sleep(5)
tap(client, By.NAME, "Join IP Connection Button")
time.sleep(15)
print("after a cancel request, then JOIN: client %s | host ids %s" % (client.get_current_scene(), nm_property(host, "ConnectedClientsIds")), flush=True)
client.get_png_screenshot("out/conn_retry.png")
host.stop()
client.stop()

host, client = restart()
failed_join(client)
tap(client, By.PATH, "//IPPopup/Tab Buttons/CreateButton")
tap(client, By.NAME, "Host IP Connection Button")
time.sleep(15)
print("host after a failed join: scene %s" % client.get_current_scene(), flush=True)
client.get_png_screenshot("out/conn_host_after.png")
host.stop()
client.stop()
