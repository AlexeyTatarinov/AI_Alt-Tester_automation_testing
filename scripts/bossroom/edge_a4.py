"""A4: late join. The host starts the dungeon alone, things happen, then the client joins the running game and the copies are compared.
Run after restart.ps1 (both copies in the main menu), NOT after two_players.py."""
import time

from alttester import By

from edge import *
from two_players import connect, tap, nm_property
from popups import close_popups

GS = "Unity.BossRoom.Gameplay.GameState."
host, client = connect("BossHost"), connect("BossClient")
tap(host, By.NAME, "IP Start Button")
tap(host, By.NAME, "Host IP Connection Button")
host.wait_for_current_scene_to_be("CharSelect", timeout=30)
st = host.wait_for_object(By.COMPONENT, "ClientCharSelectState", timeout=15)
for m, a in (("OnPlayerClickedSeat", ["0"]), ("OnPlayerClickedReady", [])):
    st.call_component_method(GS + "ClientCharSelectState", m, "Unity.BossRoom.Gameplay", parameters=a)
    time.sleep(2)
host.wait_for_current_scene_to_be("BossRoom", timeout=60)
time.sleep(15)
close_popups(host)
cheat(host, "TogglePortals")
cheat(host, "KillAllEnemies")
print("host alone in the dungeon: ids %s" % nm_property(host, "ConnectedClientsIds"), flush=True)

n = break_all(host, ("Crystal", "Pot", "Pillar", "Vase"))
cheat(host, "ToggleDoor")
cheat(host, "ToggleGodMode")
chars(host)["PlayerAvatar0"].set_component_property(HP, "HitPoints.Value", ASM, 321)
cheat(host, "SpawnBoss")
time.sleep(2)
for k, o in chars(host).items():
    if "Boss" in o.name:
        o.set_component_property(HP, "HitPoints.Value", ASM, 200)
time.sleep(2)
print("A4 setup: %d breakables broken, door toggled, Rogue 321 HP, boss 200 HP" % n, flush=True)

scene = join(client)
print("A4 client joins the running game, scene:", scene, "| ids", nm_property(host, "ConnectedClientsIds"), flush=True)
if scene == "BossRoom":
    time.sleep(5)
    compare(host, client, "A4 late join, host vs client")
    client.get_png_screenshot("out/edge_a4_client.png")
    host.get_png_screenshot("out/edge_a4_host.png")
host.stop()
client.stop()
