from alttester import AltDriver, By
d = AltDriver(port=13000, app_name="BossClient", timeout=30)
print("scene:", d.get_current_scene())
print([t.get_text() for t in d.find_objects(By.COMPONENT, "TextMeshProUGUI") if t.get_text().strip()][:30])
nm = d.find_object(By.COMPONENT, "NetworkManager")
for p in ("IsConnectedClient", "IsListening", "ShutdownInProgress"):
    print(p, nm.get_component_property("Unity.Netcode.NetworkManager", p, "Unity.Netcode.Runtime"))
d.get_png_screenshot("out/net_host_kill_later.png")
d.stop()
