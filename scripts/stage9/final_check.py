from g9 import *
prestage("final")
print("scenes", scenes())
print("autoSyncTransforms", d.get_static_property("UnityEngine.Physics", "autoSyncTransforms", PHYS))
print("locale", sg("UnityEngine.Localization.Settings.LocalizationSettings", "SelectedLocale.Identifier.Code", "Unity.Localization"))
print("save equals backup", save_hashes() == bk_hashes())
for p, h in save_hashes().items(): print(h, bk_hashes().get(p), p)
