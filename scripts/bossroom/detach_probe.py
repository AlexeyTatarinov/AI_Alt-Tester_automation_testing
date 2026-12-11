"""Start host, P3 and P4; detach P3 from AltTester and see whether P4 can then connect."""
import time

from alttester import AltDriver, By

from net_leave import driver, kill, ps, BUILD


def start(which):
    ps(r"Start-Process '%s\%s\BossRoom.exe' -ArgumentList '-screen-fullscreen','0','-screen-width','640',"
       r"'-screen-height','360','-logFile','%s\%s.log'" % (BUILD, which, BUILD, which))
    time.sleep(15)


ps("Get-Process BossRoom -ErrorAction SilentlyContinue | Stop-Process -Force; exit 0")
time.sleep(3)
start("host")
start("p3")
p3 = driver("BossP3")
dlg = p3.find_object(By.COMPONENT, "AltDialog", enabled=False)
for name in ("stopClient", "stopCommunicationClient", "stopLiveUpdateClient"):
    try:
        dlg.call_component_method("AltTester.AltTesterUnitySDK.UI.AltDialog", name, "AltTesterUIModule", parameters=[])
        print(name, "called")
    except Exception as e:
        print(name, "->", type(e).__name__, str(e)[:300], flush=True)
try:
    p3.stop()
except Exception:
    pass
time.sleep(5)
start("p4")
try:
    d = AltDriver(port=13000, app_name="BossP4", timeout=20)
    print("P4 connected after P3 was detached:", d.get_current_scene())
    d.stop()
except Exception as e:
    print("P4 not connected:", type(e).__name__)
ps("Get-Process BossRoom | Select-Object Id, Responding, Path | Format-Table -Auto | Out-String -Width 200")
