from g9 import *
import re, sys
F = os.path.join(R9, "l10n.json"); R = {"languages": {}}
def dump(): jdump(F, R)
prestage("l10n"); off = log_mark(); hyg("start")
NT = re.compile(r"(?i)no translation found")
LOC = "UnityEngine.Localization.Settings.LocalizationSettings"
HARE = (-138.81, -3.85, -326.21); POT = (-144.25, -4.39, -324.21)
SH = os.path.join(R9, "shots"); os.makedirs(SH, exist_ok=True)


def code(): return str(sg(LOC, "SelectedLocale.Identifier.Code", "Unity.Localization"))


def set_lang(prefix):
    if not d.find_objects(By.NAME, "Settings_Panel_PR", enabled=True):
        d.find_object(By.NAME, "Button Settings ", enabled=False).click(); time.sleep(1.5)
    d.find_object(By.NAME, "Language_Tab", enabled=False).click(); time.sleep(1.0)
    for btn in ("ButtonNext", "ButtonPrevious"):
        for i in range(6):
            if code().startswith(prefix): break
            d.find_objects(By.NAME, btn, enabled=True)[0].click(); time.sleep(1.2)
    assert code().startswith(prefix), "язык не выбран: " + code()
    d.find_object(By.NAME, "SaveButton", enabled=False).click(); time.sleep(1.5)
    if d.find_objects(By.NAME, "Settings_Panel_PR", enabled=True):
        d.find_object(By.NAME, "Button Close", enabled=True).click(); time.sleep(1.5)
    return code()


def texts():
    out = []
    for o in d.find_objects(By.COMPONENT, "TMPro.TextMeshProUGUI", enabled=True):
        try:
            t = o.get_component_property("TMPro.TextMeshProUGUI", "text", "Unity.TextMeshPro")
        except Exception:
            continue
        if t and t.strip():
            try: p = o.get_parent().name
            except Exception: p = None
            out.append({"parent": p, "name": o.name, "text": t.strip()})
    return out


def capture(lang, label):
    time.sleep(1.0)
    ts = texts(); shot_ = "%s_%s.png" % (lang, label)
    d.get_png_screenshot(os.path.join(SH, shot_))
    r = {"texts": ts, "no_translation": [t for t in ts if NT.search(t["text"])], "shot": shot_, "hint_active": hint_on()}
    R["languages"][lang][label] = r; dump()
    print(lang, label, "hint", r["hint_active"], [(t["parent"], t["name"], t["text"][:80]) for t in ts], flush=True)


def near(tgt):
    for dist in (1.3, 1.1, 1.0, 1.5):
        teleport("T1", tgt[0] - 11, tgt[1] + 0.3, tgt[2]); time.sleep(1.5)
        teleport("T1", tgt[0] - dist, tgt[1] + 0.3, tgt[2]); time.sleep(2.0)
        for i in range(5):
            if hint_on(): return True
            step_towards(tgt, 0.12); time.sleep(0.4)
    return False


langs = sys.argv[1:] or ["fr", "it"]
try:
    for lang in langs:
        R["languages"][lang] = {}
        assert "MainMenu" in scenes()
        R["languages"][lang]["locale"] = set_lang(lang)
        guard.restore_window("l10n new game")
        print(lang, "locale", code(), "new game", new_game(), "ready", wait_ready(45), flush=True); time.sleep(12)
        autosync(True)
        R["languages"][lang]["pot_ok"] = near(POT); capture(lang, "hint_pot")
        R["languages"][lang]["hare_ok"] = near(HARE); capture(lang, "hint_hare")
        autosync(False)
        key("E", 0.1); time.sleep(2.5)
        R["languages"][lang]["dialog_opened"] = dlg()
        capture(lang, "dialog_1")
        key("Space", 0.1); time.sleep(2.0)
        if dlg(): capture(lang, "dialog_2")
        n = 0
        while dlg() and not choices() and n < 40:
            key("Space", 0.1); n += 1; time.sleep(1.0)
        time.sleep(2); R["languages"][lang]["closed"] = not dlg(); R["languages"][lang]["state"] = sname(gstate())
        print("closed", R["languages"][lang]["closed"], R["languages"][lang]["state"], flush=True)
        if cheat_open(): key("C", 0.1); time.sleep(1)
        print("to menu", to_menu(), flush=True); time.sleep(3)
except Exception as e:
    R["error"] = "%s: %s" % (type(e).__name__, str(e)[:300]); print("ERR", R["error"], flush=True)
finally:
    autosync(False)
    try:
        if "MainMenu" not in scenes(): to_menu(); time.sleep(3)
        R["restored_locale"] = set_lang("en")
    except Exception as e:
        R["restore_error"] = str(e)[:200]
    R["exc"] = exc_summary(off); dump()
    print("restored", R.get("restored_locale"), R.get("restore_error"), R["exc"]["by_type"])
