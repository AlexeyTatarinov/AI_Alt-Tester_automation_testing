"""D3: host and client swap roles between sessions. Run after restart.ps1 (both copies in the main menu)."""
import time

from edge import *
from popups import close_popups
from two_players import connect, tap, nm_property

host, client = connect("BossHost"), connect("BossClient")
TABS = "//IPPopup/Tab Buttons/"


def ids(d):
    try:
        return nm_property(d, "ConnectedClientsIds")
    except Exception as e:
        return "n/a (%s)" % type(e).__name__


def dismiss(d):
    """Close the "Disconnected from host" message with its OK button, if it is there."""
    for o in d.find_objects(By.NAME, "Confirm Button"):
        if o.enabled:
            o.tap()
            time.sleep(1)


def start_host(d):
    close_popups(d)
    dismiss(d)          # the "Disconnected from host" message blocks the menu until OK is pressed
    tap(d, By.NAME, "IP Start Button")
    tap(d, By.PATH, TABS + "CreateButton")      # the "Host with IP" tab (the popup may remember the Join tab)
    tap(d, By.NAME, "Host IP Connection Button")
    d.wait_for_current_scene_to_be("CharSelect", timeout=30)


def start_join(d):
    close_popups(d)
    dismiss(d)
    tap(d, By.NAME, "IP Start Button")
    tap(d, By.PATH, TABS + "JoinButton")
    tap(d, By.NAME, "Join IP Connection Button")
    d.wait_for_current_scene_to_be("CharSelect", timeout=30)


start_host(host)
start_join(client)
time.sleep(3)
print("session 1: host ids %s, client scene %s" % (ids(host), client.get_current_scene()), flush=True)
leave(host)
time.sleep(8)
print("host quit: host scene %s, client scene %s" % (host.get_current_scene(), client.get_current_scene()), flush=True)
start_host(client)
start_join(host)
time.sleep(4)
print("D3 roles swapped: BossClient hosts (ids %s), BossHost joined, scene %s" % (ids(client), host.get_current_scene()), flush=True)
# start the game in the swapped roles to see that it plays
for d, seat in ((client, "0"), (host, "7")):
    st = d.wait_for_object(By.COMPONENT, "ClientCharSelectState", timeout=15)
    for m, a in (("OnPlayerClickedSeat", [seat]), ("OnPlayerClickedReady", [])):
        st.call_component_method("Unity.BossRoom.Gameplay.GameState.ClientCharSelectState", m, "Unity.BossRoom.Gameplay", parameters=a)
        time.sleep(2)
for d in (host, client):
    d.wait_for_current_scene_to_be("BossRoom", timeout=60)
time.sleep(10)
print("D3 both in the dungeon: heroes on the new host %s | on the new client %s" % (avatars(client), avatars(host)), flush=True)
host.stop()
client.stop()
