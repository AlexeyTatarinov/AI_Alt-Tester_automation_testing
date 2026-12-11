"""F3: Play Again several times in a row. Run after two_players.py Rogue Mage. Each round: lose on purpose (both heroes fainted),
press Play Again on the host, pick heroes again, ready, dungeon loads; then compare host and client."""
import time
from edge import *
from popups import close_popups

host, client = driver("BossHost"), driver("BossClient")
CS = "Unity.BossRoom.Gameplay.GameState.ClientCharSelectState"
errs0 = None


def lose():
    for d in (host, client):
        for n, o in chars(d).items():
            o.call_component_method(SC, "ReceiveHP", ASM, parameters=[None, -5000])
    for d in (host, client):
        d.wait_for_current_scene_to_be("PostGame", timeout=40)


for rnd in range(1, 5):
    for d in (host, client):
        close_popups(d)
    if rnd == 1:
        # toggle god mode off if the setup left it on
        pass
    lose()
    time.sleep(3)
    host.find_object(By.NAME, "PlayAgainBtn").tap()
    for d in (host, client):
        d.wait_for_current_scene_to_be("CharSelect", timeout=40)
    time.sleep(3)
    for d, seat in ((host, "0"), (client, "7")):
        st = d.wait_for_object(By.COMPONENT, "ClientCharSelectState", timeout=15)
        for m, a in (("OnPlayerClickedSeat", [seat]), ("OnPlayerClickedReady", [])):
            st.call_component_method(CS, m, "Unity.BossRoom.Gameplay", parameters=a)
            time.sleep(2)
    for d in (host, client):
        d.wait_for_current_scene_to_be("BossRoom", timeout=60)
    time.sleep(8)
    print("F3 round %d: scenes host %s client %s, heroes host %s | client %s" % (
        rnd, host.get_current_scene(), client.get_current_scene(), avatars(host), avatars(client)), flush=True)
    compare(host, client, "F3 round %d copies agree" % rnd)
host.stop(); client.stop()
