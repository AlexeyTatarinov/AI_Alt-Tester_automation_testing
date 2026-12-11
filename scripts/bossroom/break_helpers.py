from alttester import By

ASM = "Unity.BossRoom.Gameplay"
BR = "Unity.BossRoom.Gameplay.GameplayObjects.Breakable"


def breakables(d):
    return {o.id: o for o in d.find_objects(By.COMPONENT, "Breakable")}


def broken(d, i):
    o = breakables(d).get(i)
    return "gone" if o is None else o.get_component_property(BR, "IsBroken", ASM)
