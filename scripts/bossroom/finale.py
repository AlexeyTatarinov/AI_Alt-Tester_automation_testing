"""End of the game, play again, character select. Run after a fresh two_players.py (seats 0 and 7)."""
import time

from alttester import By

from net_leave import *

GS = "Unity.BossRoom.Gameplay.GameState."
UI = "Unity.BossRoom.Gameplay.UI."
host, client = driver("BossHost"), driver("BossClient")


def scenes():
    return "host %s, client %s" % (host.get_current_scene(), client.get_current_scene())


def win_state():
    return "/".join(str(d.find_object(By.COMPONENT, "NetworkPostGame").get_component_property(
        GS + "NetworkPostGame", "WinState.Value", ASM)) for d in (host, client))


def post_ui(d, method):
    d.find_object(By.COMPONENT, "PostGameUI").call_component_method(UI + "PostGameUI", method, ASM, parameters=[])


def select(d, method, *args):
    d.wait_for_object(By.COMPONENT, "ClientCharSelectState", timeout=15).call_component_method(
        GS + "ClientCharSelectState", method, ASM, parameters=list(args))
    time.sleep(2)


def seat(d, number):
    for o in d.find_objects(By.COMPONENT, "UICharSelectPlayerSeat"):
        if o.get_component_property(UI + "UICharSelectPlayerSeat", "m_SeatIndex", ASM) == number:
            return "locked=%s player=%s" % (o.call_component_method(UI + "UICharSelectPlayerSeat", "IsLocked", ASM, parameters=[]),
                                            o.get_component_property(UI + "UICharSelectPlayerSeat", "m_PlayerNumber", ASM))


def faint(o):
    o.call_component_method(SC, "ReceiveHP", ASM, parameters=[None, -5000])


def say(label, text):
    print("%-48s %s" % (label, text), flush=True)


def enter(first, second):
    for d, n in ((host, first), (client, second)):
        select(d, "OnPlayerClickedSeat", str(n))
        select(d, "OnPlayerClickedReady")
    time.sleep(20)
    for d in (host, client):
        if d.get_current_scene() == "BossRoom":
            close_popups(d)


cheat(host, "TogglePortals")
cheat(host, "KillAllEnemies")
time.sleep(2)

faint(other(host))
time.sleep(10)
say("F1 only the client is down, 10 s later", scenes())
other(host).call_component_method(SC, "Revive", ASM, parameters=[None, 5000])
cheat(host, "SpawnBoss")
time.sleep(2)
cheat(host, "KillAllEnemies")
time.sleep(15)
say("F2 boss killed", scenes() + " | win state h/c " + win_state())
host.get_png_screenshot(OUT + "/fin_win_host.png")
client.get_png_screenshot(OUT + "/fin_win_client.png")

post_ui(host, "OnPlayAgainClicked")
time.sleep(8)
say("F3 host presses play again", scenes())
enter(0, 7)
say("F3 both ready again", scenes())
say("   heroes in the second round", "host copy %s | client copy %s" % (avatars(host), avatars(client)))

cheat(host, "TogglePortals")
cheat(host, "KillAllEnemies")
time.sleep(2)
faint(chars(host)["PlayerAvatar0"])
faint(other(host))
time.sleep(15)
say("F4 both heroes down", scenes() + " | win state h/c " + win_state())
client.get_png_screenshot(OUT + "/fin_loss_client.png")

post_ui(client, "OnMainMenuClicked")
time.sleep(8)
say("F5 client goes to main menu", scenes() + " | host ids %s" % nm_property(host, "ConnectedClientsIds"))
post_ui(host, "OnPlayAgainClicked")
time.sleep(8)
mute(client)
tap(client, By.NAME, "IP Start Button")
tap(client, By.PATH, "//IPPopup/Tab Buttons/JoinButton")
tap(client, By.NAME, "Join IP Connection Button")
time.sleep(10)
say("F6 host plays again, client joins again", scenes())

select(host, "OnPlayerClickedSeat", "0")
select(host, "OnPlayerClickedReady")
select(client, "OnPlayerClickedSeat", "0")
select(client, "OnPlayerClickedReady")
time.sleep(5)
say("C1 client asks for the host's locked seat", "%s | seat 0 on host: %s, on client: %s" % (scenes(), seat(host, 0), seat(client, 0)))
client.get_png_screenshot(OUT + "/fin_same_seat.png")

select(host, "OnPlayerClickedReady")
say("C2 host takes Ready back", "seat 0 on host: %s, on client: %s" % (seat(host, 0), seat(client, 0)))
select(host, "OnPlayerClickedReady")
leave(client)
time.sleep(20)
say("C3 host ready, client leaves char select", scenes() + " | ids %s" % nm_property(host, "ConnectedClientsIds"))
if host.get_current_scene() == "BossRoom":
    close_popups(host)
    say("   host heroes", avatars(host))

    say("F7 client joins a game already running", join(client))
    cheat(host, "TogglePortals")
    cheat(host, "KillAllEnemies")
    time.sleep(3)
    say("   heroes", "host copy %s | client copy %s" % (avatars(host), avatars(client)))
    faint(chars(host)["PlayerAvatar0"])
    time.sleep(8)
    say("F8 host down, client alive", scenes())
    leave(client)
    time.sleep(15)
    say("F8 the only standing player leaves (expect loss)", scenes())
    host.get_png_screenshot(OUT + "/fin_last_leaves.png")

host.stop()
client.stop()
