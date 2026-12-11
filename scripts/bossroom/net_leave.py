"""Players leaving the game. Run after two_players.py.

  python net_leave.py client   client quits / is killed, then comes back (also while on a switch, while fainted)
  python net_leave.py quit     host quits to menu: what does the client see
  python net_leave.py kill     host process is killed: what does the client see
"""
import subprocess
import sys
import time

from alttester import AltDriver, By

from arena import cheat, put, npcs, where, SC
from bot import chars, hp, ASM, HP, move
from popups import close_popups, mute
from switch import NEAR, state
from two_players import connect, tap, nm_property

LIFE = "Unity.BossRoom.Gameplay.GameplayObjects.NetworkLifeState"
CM = ("Unity.BossRoom.ConnectionManagement.ConnectionManager", "RequestShutdown", "Unity.BossRoom.ConnectionManagement")
BUILD = r"C:\Games\BossRoom_build"
OUT = "out"


def driver(app):
    return AltDriver(port=13000, app_name=app, timeout=60)


def avatars(d):
    out = {}
    for k, o in chars(d).items():
        if str(k).startswith("PlayerAvatar"):
            out[k] = "%s hp %s life %s" % (where(o), hp(o), o.get_component_property(LIFE, "LifeState.Value", ASM))
    return out


def other(d):
    """The client's hero; its name changes after a rejoin (PlayerAvatar1, 2, ...)."""
    return next(o for k, o in chars(d).items() if str(k).startswith("PlayerAvatar") and k != "PlayerAvatar0")


def ps(command):
    subprocess.run(["powershell", "-NoProfile", "-Command", command], check=True)


def kill(which):
    ps("Get-Process BossRoom | Where-Object Path -like '*\\%s\\*' | Stop-Process -Force" % which)


def launch(which):
    ps("Start-Process '%s\\%s\\BossRoom.exe' -ArgumentList '-screen-fullscreen','0','-screen-width','960',"
       "'-screen-height','540','-logFile','%s\\%s.log'" % (BUILD, which, BUILD, which))
    time.sleep(12)


def leave(d):
    d.find_object(By.COMPONENT, "ConnectionManager").call_component_method(*CM, parameters=[])


def join(client):
    mute(client)
    tap(client, By.NAME, "IP Start Button")
    tap(client, By.PATH, "//IPPopup/Tab Buttons/JoinButton")
    tap(client, By.NAME, "Join IP Connection Button")
    time.sleep(15)
    scene = client.get_current_scene()
    if scene == "BossRoom":
        close_popups(client)
    return scene


def host_view(host):
    return "host sees ids %s, avatars %s" % (nm_property(host, "ConnectedClientsIds"), sorted(map(str, avatars(host))))


def host_can_walk(host):
    me = chars(host)["PlayerAvatar0"]
    x = me.worldX
    move(host, me, x + 3, 0.0, me.worldZ)
    time.sleep(3)
    return abs(chars(host)["PlayerAvatar0"].worldX - x)


def compare(host, client):
    print("   host copy:  ", avatars(host))
    print("   client copy:", avatars(client), flush=True)


def client_tests():
    host, client = driver("BossHost"), driver("BossClient")
    cheat(host, "TogglePortals")
    cheat(host, "KillAllEnemies")

    def prepare(health):
        mine = other(host)
        put(host, mine, 8.0, 2.0)
        mine.set_component_property(HP, "HitPoints.Value", ASM, health)
        time.sleep(2)

    if "resume" not in sys.argv:
        first_part(host, client, prepare)
    rest_part(host, client, prepare)


def first_part(host, client, prepare):
    print("L1 client quits to menu")
    prepare(321)
    compare(host, client)
    leave(client)
    time.sleep(8)
    print("   client scene:", client.get_current_scene(), "|", host_view(host), "| host walked %.1f" % host_can_walk(host))
    print("L2 client joins again (expect same place and hp 321)")
    print("   client scene:", join(client))
    print("  ", host_view(host))
    compare(host, client)

    client.stop()


def rest_part(host, client, prepare):
    if "resume" not in sys.argv:
        client = driver("BossClient")
    print("L3 client is killed while standing on the floor switch")
    put(host, other(host), NEAR[0], NEAR[2])
    time.sleep(6)
    print("   before: switches/door", state(host))
    client.stop()
    kill("client")
    start = time.time()
    while time.time() - start < 60 and len(avatars(host)) > 1:
        time.sleep(1)
    time.sleep(3)
    print("   gone after %.0f s: %s | switches/door %s" % (time.time() - start, host_view(host), state(host)))
    print("L4 killed client is started again and joins")
    launch("client")
    client = connect("BossClient")
    print("   client scene:", join(client))
    print("  ", host_view(host))
    compare(host, client)
    client.get_png_screenshot(OUT + "/net_rejoin.png")
    print("   switches/door host", state(host), "client", state(client))

    print("L5 client quits while fainted (expect still fainted after return)")
    prepare(500)
    other(host).call_component_method(SC, "ReceiveHP", ASM, parameters=[None, -5000])
    time.sleep(2)
    compare(host, client)
    leave(client)
    time.sleep(8)
    print("   host scene:", host.get_current_scene())
    print("   client scene:", join(client))
    print("   host scene:", host.get_current_scene(), "|", host_view(host) if host.get_current_scene() == "BossRoom" else "")
    if host.get_current_scene() == "BossRoom" and client.get_current_scene() == "BossRoom":
        compare(host, client)
    host.stop()
    client.stop()


def host_gone(how):
    host, client = driver("BossHost"), driver("BossClient")
    cheat(host, "TogglePortals")
    cheat(host, "KillAllEnemies")
    start = time.time()
    if how == "quit":
        leave(host)
    else:
        host.stop()
        kill("host")
    seen = None
    for _ in range(60):
        scene = client.get_current_scene()
        if scene != seen:
            print("   %3.0f s: client scene %s" % (time.time() - start, scene), flush=True)
            seen = scene
        if scene == "MainMenu":
            break
        time.sleep(2)
    time.sleep(2)
    client.get_png_screenshot(OUT + "/net_host_%s.png" % how)
    texts = [t.get_text() for t in client.find_objects(By.COMPONENT, "TextMeshProUGUI")]
    print("   texts on screen:", [t for t in texts if t.strip()][:20])
    client.stop()
    if how == "quit":
        host.stop()


if __name__ == "__main__":
    if sys.argv[1] == "client":
        client_tests()
    else:
        host_gone(sys.argv[1])
