"""The host's hero obeys orders written to out/order.txt (one order word); keeps one connection the whole game.
Also logs both heroes' positions twice a second or so, to see where a wall escape started. Run after two_players.py."""
import os
import time

from alttester import AltDriver, By
from alttester.exceptions import NotFoundException

from bot import chars, hp, SC, ASM
from break_helpers import breakables, broken
from switch import state
from commander import Hero, ORDERS
from popups import close_popups

ORDER = "out/order.txt"
if os.path.exists(ORDER):
    os.remove(ORDER)
host = AltDriver(port=13000, app_name="BossHost", timeout=60)
client = AltDriver(port=13000, app_name="BossClient", timeout=60)
for d in (host, client):
    close_popups(d)
client.stop()  # the owner's window is left alone from here
hero = Hero(host)
trail = open("out/trail.log", "a", encoding="utf-8")  # append: the walkthrough record
world, checked = None, 0.0


def note(text):
    trail.write(time.strftime("%H:%M:%S") + " " + text + chr(10))
    trail.flush()


def world_state():
    """Door, switches, broken crystals and pots, as far as the loaded parts of the level show them."""
    sw, door = state(host)
    done = sorted("%s(%.0f,%.0f)" % (o.name, o.worldX, o.worldZ) for i, o in breakables(host).items() if broken(host, i) is True)
    return "switches %s door %s broken %s" % (sw, door, done)
last = ""


def say(text):
    print(time.strftime("%H:%M:%S"), text, flush=True)
    note("HOST " + text)


say("ready, order follow")
while True:
    try:
        if os.path.exists(ORDER):
            word = open(ORDER, encoding="utf-8").read().strip()
            os.remove(ORDER)
            if word == "heal":  # dev-build cheat, only on the owner's say: heals or revives the host's own hero
                host.find_object(By.COMPONENT, "DebugCheatsManager").call_component_method(
                    "Unity.BossRoom.DebugCheats.DebugCheatsManager", "HealPlayer", "Unity.BossRoom.DebugCheats", parameters=[])
                say("CHEAT heal")
                time.sleep(1.5)
                hero.set("come")
            if word in [o for o, _, _ in ORDERS]:
                hero.set(word)
                say("order " + word)
        doing = hero.step()
        if doing != last:
            say(doing)
            last = doing
        seen = chars(host)
        trail.write(time.strftime("%H:%M:%S") + " " + " ".join(
            "%s(%.1f,%.1f)hp%s target%s" % (k[-1], o.worldX, o.worldZ, hp(o), o.get_component_property(SC, "TargetId.Value", ASM)) for k, o in sorted(
                (k, o) for k, o in seen.items() if str(k).startswith("PlayerAvatar"))) + "\n")
        trail.flush()
        if time.time() - checked > 3:
            checked = time.time()
            now = world_state()
            if now != world:
                note("WORLD " + now)
                world = now
    except (NotFoundException, KeyError):
        pass
    except Exception as e:
        say("stopped: %s" % type(e).__name__)
        break
    time.sleep(0.3)
