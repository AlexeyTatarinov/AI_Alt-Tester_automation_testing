"""Does the frozen imp still take a hit? Run after arena.py on the same game."""
import time
from alttester import AltDriver, By
from bot import chars, hp, SC, SENDER, ASM
from arena import npcs, put, where
host = AltDriver(port=13000, app_name="BossHost", timeout=60)
client = AltDriver(port=13000, app_name="BossClient", timeout=60)
try:
    t = time.time()
    key, imp = next(iter(npcs(host).items()))
    put(host, chars(host)["PlayerAvatar1"], imp.worldX, imp.worldZ - 1.5)
    time.sleep(1.5)
    me = chars(client)["PlayerAvatar1"]
    skill = me.get_component_property(SC, "CharacterClass.Skill1.ActionID.ID", ASM)
    target = npcs(client)
    target = next(iter(target.values())).get_component_property("Unity.Netcode.NetworkObject", "NetworkObjectId", "Unity.Netcode.Runtime")
    print("before: imp hp", hp(imp), "at", where(imp), "| hero at", where(me), "skill", skill)
    client.find_object(By.NAME, "PlayerAvatar1").call_component_method(SENDER, "RequestAction", ASM, parameters=[{"ID": skill}, 4, target])
    time.sleep(2)
    print("after: host enemies", [(hp(o), where(o)) for o in npcs(host).values()], "client enemies", len(npcs(client)), "in %.0f s" % (time.time() - t))
    left = [(o.name, hp(o)) for k, o in chars(host).items() if k == key]
    print("target object:", left or "gone")
finally:
    host.stop()
    client.stop()
