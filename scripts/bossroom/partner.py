"""The host's hero plays as the owner's partner; the owner plays the client window. Run after two_players.py.
Fights nearby enemies, follows the owner, and takes the other floor switch when the owner stands on one."""
import time

from alttester import AltDriver, By
from alttester.exceptions import NotFoundException

from bot import chars, hp, move, flat, SC, SENDER, SWITCH, ASM
from switch import NEAR, FAR, DOOR
from popups import close_popups
from skills import pick

door_z = 12.6  # InteractiveBossDoor; its subscene loads only when a hero comes near


class Partner:
    def __init__(self, host):
        self.host = host
        me = chars(host)["PlayerAvatar0"]
        self.skill = me.get_component_property(SC, "CharacterClass.Skill1.ActionID.ID", ASM)
        kind = str(me.get_component_property(SC, "CharacterClass.CharacterType", ASM))
        self.reach = 7.0 if kind in ("Archer", "Mage", "1", "2") else 1.8
        self.sender = host.find_object(By.NAME, "PlayerAvatar0")
        self.holding = False  # on the far switch, until the owner is through the door

    def step(self):
        """One decision; returns what the hero is doing."""
        host = self.host
        everyone = chars(host)
        me = everyone.pop("PlayerAvatar0")
        owner = everyone.pop("PlayerAvatar1", None)
        if hp(me) <= 0:
            return "fainted"
        on_near = owner is not None and abs(owner.worldX - NEAR[0]) < 1.2 and abs(owner.worldZ - NEAR[2]) < 1.2
        on_far = owner is not None and abs(owner.worldX - FAR[0]) < 1.2 and abs(owner.worldZ - FAR[2]) < 1.2
        if on_near and me.worldZ < door_z + 2:
            self.holding = True
        if self.holding and owner is not None and owner.worldZ > door_z + 2:
            self.holding = False  # the owner is through
        if self.holding:  # first priority: stay on it even when attacked
            if abs(me.worldX - FAR[0]) + abs(me.worldZ - FAR[2]) > 0.7:
                move(host, me, *FAR)
            return "holding the far switch"
        if on_far or (on_near and me.worldZ >= door_z + 2):
            move(host, me, *(NEAR if on_far else FAR))
            return "taking the other switch"
        foes = sorted((o for k, o in everyone.items() if not str(k).startswith("PlayerAvatar") and flat(me, o) < 9),
                      key=lambda o: flat(me, o))
        foe = next((o for o in foes[:4] if hp(o) > 0), None)
        if foe is not None:
            if flat(me, foe) > self.reach:
                move(host, me, foe.worldX, foe.worldY, foe.worldZ)
            else:
                self.sender.call_component_method(SENDER, "RequestAction", ASM,
                                                  parameters=[{"ID": pick(me, "PlayerAvatar0")}, 4, foe.get_component_property(SC, "NetworkObjectId", ASM)])
            return "fighting"
        if owner is not None and flat(me, owner) > 3.5:
            move(host, me, owner.worldX - 1.5, owner.worldY, owner.worldZ)
            return "following"
        return "waiting"


def main():
    host = AltDriver(port=13000, app_name="BossHost", timeout=60)
    client = AltDriver(port=13000, app_name="BossClient", timeout=60)
    for d in (host, client):
        print("closed windows:", close_popups(d))
    client.stop()  # the owner's window is left alone from here
    partner = Partner(host)
    last, end = "", time.time() + 3600
    while time.time() < end:
        try:
            doing = partner.step()
            if doing != last:
                print(time.strftime("%H:%M:%S"), doing, flush=True)
                last = doing
            time.sleep(0.3)
        except NotFoundException:
            continue
        except KeyError:
            time.sleep(2)
    host.stop()


if __name__ == "__main__":
    main()
