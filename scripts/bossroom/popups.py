"""Close the three dev-build windows (cheats, how to play, network simulator) in a copy."""
from alttester import By

NAMES = ("CheatsPopupPanel", "HowToPlayPopupPanel", "NetworkSimulatorPopupPanel")


def mute(d):
    d.call_static_method("UnityEngine.AudioListener", "set_volume", "UnityEngine.AudioModule", parameters=[0.0])


def close_popups(d):
    mute(d)
    closed = []
    for name in NAMES:
        for o in d.find_objects(By.NAME, name):
            o.call_component_method("UnityEngine.GameObject", "SetActive", "UnityEngine.CoreModule", parameters=[False])
            closed.append(name)
    return closed
