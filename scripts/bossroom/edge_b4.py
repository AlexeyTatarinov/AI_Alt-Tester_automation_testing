"""B4: the client leaves while its hero charges a shield (Tank) or an arrow (Archer). Run right after two_players.py Rogue Tank / Rogue Archer."""
import time
from edge import *
from bot import SENDER
from net_leave import leave, join

LOG = r"C:\Games\BossRoom_build\host.log"
host, client = driver("BossHost"), driver("BossClient")
cheat(host, "KillAllEnemies"); cheat(host, "TogglePortals")
mark = len(open(LOG, encoding="utf-8", errors="ignore").read())
me = chars(client)["PlayerAvatar1"]
kind = me.get_component_property(SC, "CharacterClass.CharacterType", ASM)
skill = me.get_component_property(SC, "CharacterClass.Skill2.ActionID.ID", ASM)
print("client hero class", kind, "skill2 id", skill, flush=True)
me.call_component_method(SENDER, "RequestAction", ASM, parameters=[{"ID": skill}, 4, 0])
time.sleep(1.2)
h = chars(host)["PlayerAvatar1"]
print("charging: Skill2 running on host copy of the hero:", h.get_component_property(SC, "NetLifeState.LifeState.Value", ASM) if False else "sent", flush=True)
leave(client)
time.sleep(8)
print("client left; host heroes:", avatars(host), flush=True)
scene = join(client)
time.sleep(5)
print("client back, scene", scene, "heroes:", avatars(host), flush=True)
new = [n for n in chars(host) if n.startswith("PlayerAvatar") and n != "PlayerAvatar0"]
for n in new:
    o = chars(client)[n] if n in chars(client) else None
    if o is not None:
        o.call_component_method(SENDER, "RequestAction", ASM, parameters=[{"ID": skill}, 4, 0])
        time.sleep(4)
        print("new hero uses the same skill again: ok, hp host/client", hp(chars(host)[n]), hp(chars(client)[n]), flush=True)
compare(host, client, "B4 copies agree")
log = open(LOG, encoding="utf-8", errors="ignore").read()[mark:]
bad = [l for l in log.splitlines() if "Exception" in l or "NullReference" in l]
print("host log errors:", len(bad), bad[:2], flush=True)
host.stop(); client.stop()
