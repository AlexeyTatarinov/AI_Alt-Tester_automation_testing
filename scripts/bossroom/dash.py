"""Dash (Rogue skill 2) at enemies, many times; report when the hero leaves the navigable floor. Run after two_players.py."""
import random
import time

from alttester import AltDriver, By
from alttester.exceptions import NotFoundException

from bot import chars, move, flat, SC, SENDER, ASM
from popups import close_popups

LOG = r"C:\Games\BossRoom_build\host.log"
host = AltDriver(port=13000, app_name="BossHost", timeout=60)
client = AltDriver(port=13000, app_name="BossClient", timeout=60)


def warps():
    return [l.strip() for l in open(LOG, encoding="utf-8", errors="replace") if "NavMeshAgent.Warp(" in l]


def me():
    return chars(host)["PlayerAvatar1"]


def spot(o):
    return "(%.1f, %.1f, %.1f)" % (o.worldX, o.worldY, o.worldZ)


try:
    for d in (host, client):
        close_popups(d)
        d.find_object(By.COMPONENT, "DebugCheatsManager").call_component_method(
            "Unity.BossRoom.DebugCheats.DebugCheatsManager", "ToggleGodMode", "Unity.BossRoom.DebugCheats", parameters=[])
        time.sleep(1)
    skill = me().get_component_property(SC, "CharacterClass.Skill2.ActionID.ID", ASM)
    print("dash action id", skill, "(9 = RogueDashAttack)")
    seen, dashes, found, end = len(warps()), 0, False, time.time() + 420
    while time.time() < end and dashes < 80 and not found:
        try:
            everyone = chars(client)
            hero = everyone.pop("PlayerAvatar1")
            foes = [o for k, o in everyone.items() if not str(k).startswith("PlayerAvatar") and 4 < flat(hero, o) < 22]
            if not foes:
                far = [o for k, o in everyone.items() if not str(k).startswith("PlayerAvatar")]
                f = random.choice(far)
                move(client, hero, f.worldX, 0.0, f.worldZ)
                time.sleep(3)
                continue
            foe = random.choice(foes)
            before = me()
            target = foe.get_component_property(SC, "NetworkObjectId", ASM)
            client.find_object(By.NAME, "PlayerAvatar1").call_component_method(
                SENDER, "RequestAction", ASM, parameters=[{"ID": skill}, 4, target])
            time.sleep(3.5)
            after = me()
            dashes += 1
            jumped = flat(before, after)
            new = warps()[seen:]
            if new or abs(after.worldY) > 0.5:
                found = True
                print("dash %d: from %s toward %s -> %s" % (dashes, spot(before), spot(foe), spot(after)))
                print("log:", new[:3])
                client.get_png_screenshot("out/dash_stuck.png")
                move(client, chars(client)["PlayerAvatar1"], before.worldX, 0.0, before.worldZ)
                time.sleep(8)
                print("after asking to walk back for 8 s:", spot(me()), "client view", spot(chars(client)["PlayerAvatar1"]))
            elif dashes % 10 == 0:
                print("dash %d ok, last jump %.1f, hero %s" % (dashes, jumped, spot(after)), flush=True)
        except NotFoundException:
            continue
    print("RESULT dash: %d dashes, left the floor: %s" % (dashes, found))
finally:
    host.stop()
    client.stop()
