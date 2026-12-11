"""One AltTester Server, two Boss Room copies: BossHost hosts by IP, BossClient joins; check the host sees it."""
import os
import sys
import time

from alttester import AltDriver, By
from alttester.exceptions import NoAppConnected

from popups import close_popups, mute

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out")
SEAT = "Unity.BossRoom.Gameplay.UI.UICharSelectPlayerSeat"
NM = ("Unity.Netcode.NetworkManager", "Unity.Netcode.Runtime")


def connect(app, wait=60):
    """The copy may still be starting: retry until it reaches the server and shows MainMenu."""
    end = time.time() + wait
    while True:
        try:
            d = AltDriver(host="127.0.0.1", port=13000, app_name=app, timeout=60)
            d.wait_for_current_scene_to_be("MainMenu", timeout=30)
            mute(d)
            return d
        except NoAppConnected:
            if time.time() > end:
                raise
            time.sleep(2)


def tap(d, by, value):
    d.wait_for_object(by, value, timeout=20).tap()
    time.sleep(1)


def nm_property(d, name):
    obj = d.wait_for_object(By.COMPONENT, "NetworkManager", timeout=10)
    return obj.get_component_property(NM[0], name, NM[1])


def main():
    os.makedirs(OUT, exist_ok=True)
    host, client = connect("BossHost"), connect("BossClient")
    try:
        tap(host, By.NAME, "IP Start Button")
        tap(host, By.NAME, "Host IP Connection Button")
        host.wait_for_current_scene_to_be("CharSelect", timeout=30)
        before = nm_property(host, "ConnectedClientsIds")
        print("host in CharSelect, connected ids:", before)

        tap(client, By.NAME, "IP Start Button")
        tap(client, By.PATH, "//IPPopup/Tab Buttons/JoinButton")  # "Join" tab
        tap(client, By.NAME, "Join IP Connection Button")
        client.wait_for_current_scene_to_be("CharSelect", timeout=30)
        time.sleep(3)

        after = nm_property(host, "ConnectedClientsIds")
        client_id = nm_property(client, "LocalClientId")
        print("client in CharSelect, its id:", client_id)
        print("host connected ids:", after)
        host.get_png_screenshot(os.path.join(OUT, "host.png"))
        client.get_png_screenshot(os.path.join(OUT, "client.png"))

        ok = len(before) == 1 and len(after) == 2 and client_id in after and client_id != 0
        print("RESULT join:", "PASS" if ok else "FAIL")

        # Each player picks a different hero seat and presses Ready (same methods the UI buttons end in).
        # Optional args: host class and client class (Tank, Archer, Mage, Rogue). Default: seats 0 and 7.
        seats = [0, 7]
        if len(sys.argv) > 2:
            names = ("Tank", "Archer", "Mage", "Rogue")
            found = {}
            for o in host.find_objects(By.COMPONENT, "UICharSelectPlayerSeat"):
                kind = str(o.get_component_property(SEAT, "m_CharacterClass", "Unity.BossRoom.Gameplay"))
                number = o.get_component_property(SEAT, "m_SeatIndex", "Unity.BossRoom.Gameplay")
                found[number] = names[int(kind)] if kind.isdigit() else kind
            print("seats:", dict(sorted(found.items())))
            seats = [min(n for n, k in found.items() if k == want) for want in sys.argv[1:3]]
        for d, seat in zip((host, client), seats):
            state = d.wait_for_object(By.COMPONENT, "ClientCharSelectState", timeout=10)
            for method, args in (("OnPlayerClickedSeat", [str(seat)]), ("OnPlayerClickedReady", [])):
                state.call_component_method("Unity.BossRoom.Gameplay.GameState.ClientCharSelectState",
                                            method, "Unity.BossRoom.Gameplay", parameters=args)
                time.sleep(2)
        for name, d in (("host", host), ("client", client)):
            d.wait_for_current_scene_to_be("BossRoom", timeout=60)
        time.sleep(15)
        counts = []
        for name, d in (("host", host), ("client", client)):
            avatars = [o for o in d.find_objects(By.COMPONENT, "ServerCharacter") if o.name.startswith("PlayerAvatar")]
            counts.append(len(avatars))
            print(name, "in BossRoom, avatars:", [(round(a.worldX, 1), round(a.worldZ, 1)) for a in avatars])
            print(name, "closed windows:", close_popups(d))
            time.sleep(1)
            d.get_png_screenshot(os.path.join(OUT, name + "_dungeon.png"))
        dungeon = counts == [2, 2]  # each copy sees both heroes
        print("RESULT dungeon:", "PASS" if dungeon else "FAIL")
        ok = ok and dungeon
        sys.exit(0 if ok else 1)
    finally:
        host.stop()
        client.stop()


if __name__ == "__main__":
    main()
