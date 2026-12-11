from alttester import AltDriver
d=AltDriver(port=13000,app_name='BossP3',timeout=15)
print('BossP3 connected, scene', d.get_current_scene())
d.stop()
