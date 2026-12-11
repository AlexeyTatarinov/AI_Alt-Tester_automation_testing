"""Numbers behind the network stats window (S key), read from the game's memory: last 30 one-second samples.
They are collected even while the window is hidden.  python net_stats.py   (two copies already running)"""
from alttester import By

from net_leave import driver


def net_stats(d):
    """{metric name: [samples, oldest first]}"""
    mon = d.find_object(By.COMPONENT, "RuntimeNetStatsMonitor", enabled=False)
    data = mon.get_component_property("Unity.Multiplayer.Tools.NetStatsMonitor.RuntimeNetStatsMonitor",
                                      "Implementation.m_MultiStatHistory.m_Data",
                                      "Unity.Multiplayer.Tools.NetStatsMonitor.Component", max_depth=6)
    return {name: next((b["Value"] for b in h["SampleBuffers"] if b["Value"]), []) for name, h in data.items()}


if __name__ == "__main__":
    for app in ("BossHost", "BossClient"):
        d = driver(app)
        print("==", app)
        for name, v in net_stats(d).items():
            if v:
                print("   %-22s samples %2d  last %10.4f  min %10.4f  avg %10.4f  max %10.4f" % (
                    name, len(v), v[-1], min(v), sum(v) / len(v), max(v)))
            else:
                print("   %-22s no data" % name)
        d.stop()
