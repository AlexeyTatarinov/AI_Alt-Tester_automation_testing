from edge import *
from bot import SWITCH, DOOR
import sys
for app in ("BossHost","BossClient"):
    d=driver(app)
    print(app, d.get_all_loaded_scenes(), "doors", len(d.find_objects(By.COMPONENT,DOOR)), "switches", len(d.find_objects(By.COMPONENT,SWITCH)), "breakables", len(d.find_objects(By.COMPONENT,BRK)))
    d.stop()
