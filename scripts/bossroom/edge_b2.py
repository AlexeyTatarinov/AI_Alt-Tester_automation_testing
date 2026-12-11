"""B2: the only living hero (client Mage) starts reviving the fainted Rogue and leaves. By the game's code (ServerBossRoomState
CheckForGameOver) no living hero is left, so the game must end in PostGame on both copies, then Play Again must work."""
import time
from edge import *
from bot import SENDER
from stone import action_id
from net_leave import leave
LOG = r"C:\Games\BossRoom_build\host.log"
host, client = driver("BossHost"), driver("BossClient")
cheat(host, "TogglePortals"); cheat(host, "KillAllEnemies")
mark = len(open(LOG, encoding="utf-8", errors="ignore").read())
rogue = chars(host)["PlayerAvatar0"]
rogue.call_component_method(SC, "ReceiveHP", ASM, parameters=[None, -5000])
time.sleep(2)
print("Rogue life state", chars(host)["PlayerAvatar0"].get_component_property(LIFE[0], LIFE[1], ASM) if isinstance(LIFE, tuple) else "set", flush=True)
mage = chars(client)["PlayerAvatar1"]
mage.call_component_method(SENDER, "RequestAction", ASM, parameters=[{"ID": action_id(client, "ReviveActionPrototype")}, 4, rogue.get_component_property("Unity.Netcode.NetworkObject", "NetworkObjectId", "Unity.Netcode.Runtime")])
time.sleep(0.7)
leave(client)
time.sleep(6)
print("after the client left: host scene", host.get_current_scene(), flush=True)
log = open(LOG, encoding="utf-8", errors="ignore").read()[mark:]
bad = [l for l in log.splitlines() if "Exception" in l or "NullReference" in l]
print("host log errors:", len(bad), bad[:2], flush=True)
