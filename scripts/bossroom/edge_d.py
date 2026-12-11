"""D: connection edge cases from the main menu. Run after restart.ps1 (both copies in the main menu), not after two_players.py.
D1 client cancels while connecting, then joins normally; D2 second player with the same player id; D3 host and client swap roles."""
import time

from alttester import By

from edge import *
from two_players import connect, tap, nm_property

host, client = connect("BossHost"), connect("BossClient")


def texts(d):
    return [t.get_text() for t in d.find_objects(By.COMPONENT, "TextMeshProUGUI") if t.get_text().strip()][:14]


def ids(d):
    try:
        return nm_property(d, "ConnectedClientsIds")
    except Exception as e:
        return "n/a (%s)" % type(e).__name__


def start_host(d):
    tap(d, By.NAME, "IP Start Button")
    tap(d, By.NAME, "Host IP Connection Button")
    d.wait_for_current_scene_to_be("CharSelect", timeout=30)


def start_join(d):
    tap(d, By.NAME, "IP Start Button")
    tap(d, By.PATH, "//IPPopup/Tab Buttons/JoinButton")
    tap(d, By.NAME, "Join IP Connection Button")


start_host(host)
print("host in CharSelect, ids", ids(host), flush=True)

# D1 cancel while connecting
start_join(client)
time.sleep(0.3)
leave(client)
time.sleep(6)
print("D1 client cancelled while connecting: client scene %s, host ids %s" % (client.get_current_scene(), ids(host)), flush=True)
print("   texts on the client:", texts(client), flush=True)
scene = None
try:
    start_join(client)
    client.wait_for_current_scene_to_be("CharSelect", timeout=30)
    scene = client.get_current_scene()
except Exception as e:
    scene = "FAILED " + type(e).__name__
print("D1 then joins normally: client scene %s, host ids %s" % (scene, ids(host)), flush=True)
time.sleep(2)

# D2 a second copy tries to join with the host's player id
leave(client)
time.sleep(6)
guid = host.call_static_method("UnityEngine.PlayerPrefs", "GetString", "UnityEngine.CoreModule", parameters=["client_guid", ""])
print("D2 host player id present: %s (not printed)" % bool(guid), flush=True)
client.call_static_method("UnityEngine.PlayerPrefs", "SetString", "UnityEngine.CoreModule", parameters=["client_guid", guid])
start_join(client)
time.sleep(10)
print("D2 client joins with the host's player id: client scene %s, host ids %s" % (client.get_current_scene(), ids(host)), flush=True)
print("   texts on the client:", texts(client), flush=True)
client.get_png_screenshot("out/edge_d2_client.png")
# restore: a new random id for the client
client.call_static_method("UnityEngine.PlayerPrefs", "DeleteKey", "UnityEngine.CoreModule", parameters=["client_guid"])
if client.get_current_scene() != "MainMenu":
    leave(client)
    time.sleep(6)
print("   scenes now: host %s, client %s" % (host.get_current_scene(), client.get_current_scene()), flush=True)

# D3 swap roles: the host leaves, the former client hosts, the former host joins
start_join(client)
client.wait_for_current_scene_to_be("CharSelect", timeout=30)
print("D3 client back in CharSelect, host ids", ids(host), flush=True)
leave(host)
time.sleep(8)
print("   host quit: host scene %s, client scene %s" % (host.get_current_scene(), client.get_current_scene()), flush=True)
if client.get_current_scene() == "MainMenu":
    start_host(client)
    start_join(host)
    host.wait_for_current_scene_to_be("CharSelect", timeout=30)
    time.sleep(3)
    print("D3 roles swapped: BossClient hosts (ids %s), BossHost joined: scene %s" % (ids(client), host.get_current_scene()), flush=True)
host.get_png_screenshot("out/edge_d3_host.png")
host.stop()
client.stop()
