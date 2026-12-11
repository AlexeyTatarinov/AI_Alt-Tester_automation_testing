"""The unexplained pot miss on 3G: ten more attempts. Run after two_players.py (Tank host, Rogue client)."""
import time

from alttester import By

from bot import SC, SENDER
from break_helpers import breakables, BR
from net_leave import *

NETHP = "Unity.BossRoom.Gameplay.GameplayObjects.NetworkHealthState"
NO = ("Unity.Netcode.NetworkObject", "NetworkObjectId", "Unity.Netcode.Runtime")
host, client = driver("BossHost"), driver("BossClient")
cheat(host, "TogglePortals")
cheat(host, "KillAllEnemies")
names = client.find_object(By.NAME, "PresetDropdown", enabled=False).get_component_property(
    "TMPro.TMP_Dropdown", "options", "Unity.TextMeshPro", max_depth=3)
index = next(i for i, o in enumerate(names) if "3G [" in o["text"])
client.find_object(By.COMPONENT, "NetworkSimulatorUIMediator", enabled=False).call_component_method(
    "Unity.BossRoom.Utils.NetworkSimulatorUIMediator", "OnPresetChanged", "Unity.BossRoom.Utils", parameters=[index])
put(host, other(host), 42.4, -17.4)
time.sleep(8)
cheat(host, "KillAllEnemies")
pot = min((o for o in breakables(host).values() if "pot" in o.name.lower()),
          key=lambda o: abs(o.worldX - 46.7) + abs(o.worldZ + 17.4))
skill = other(client).get_component_property(SC, "CharacterClass.Skill1.ActionID.ID", ASM)
results = []
for i in range(10):
    pot.call_component_method(BR, "Unbreak", ASM, parameters=[])
    put(host, other(host), pot.worldX - 1.5, pot.worldZ)
    time.sleep(5)
    hero = other(client)
    client.find_object(By.NAME, hero.name).call_component_method(
        SENDER, "RequestAction", ASM, parameters=[{"ID": skill}, 4, breakables(client)[pot.id].get_component_property(*NO)])
    time.sleep(5)
    results.append(breakables(host)[pot.id].get_component_property(NETHP, "HitPoints.Value", ASM) == 0)
    print(i + 1, "broken" if results[-1] else "NOT broken, rogue at host %s client %s" % (where(other(host)), where(other(client))), flush=True)
print("3G pot: %d of 10 broken" % sum(results))
host.stop()
client.stop()
