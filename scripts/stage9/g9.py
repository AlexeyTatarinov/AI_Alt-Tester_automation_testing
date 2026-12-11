# -*- coding: utf-8 -*-
# общие функции stage9 (своя папка вывода; s3blib не используется)
import os, sys, json, time
R9 = "Test_Ai/Reports_2026-11-21/results/modules_stage9_20261129"
os.environ["MOD_OUT"] = R9
sys.path.insert(0, r"Test_Ai\scripts\modules")
sys.path.insert(0, r"Test_Ai\scripts\play_control")
from elib import *
import housekeeping as hk

CORE_ = CORE


def sg(cls, prop, asm=CORE):
    try:
        return d.get_static_property(cls, prop, asm)
    except Exception as e:
        return "ERR %s: %s" % (type(e).__name__, str(e)[:200])


def sm(cls, method, asm=CORE, args=None):
    try:
        return d.call_static_method(cls, method, asm, args or [])
    except Exception as e:
        return "ERR %s: %s" % (type(e).__name__, str(e)[:200])


def hyg(tag=""):
    try:
        if not tag.startswith("tick"):
            print("hygiene", tag, {k: str(v)[:80] for k, v in hk.setup(d).items()}, flush=True)
        else:
            hk.tick(d)
    except Exception as e:
        print("hygiene fail", e, flush=True)


def cheat_click(name):
    for _ in range(3):
        if cheat_open():
            break
        key("C", 0.1); time.sleep(1.2)
    assert cheat_open(), "меню читов не открылось"
    for t in d.find_objects(By.PATH, "//CheatMenu/*/Text", enabled=False):
        if t.get_text().startswith(LABEL[name]):
            b = t.get_parent(); t0 = time.time(); b.click(); return t0
    raise RuntimeError("нет кнопки " + name)


def load_loc(name, timeout=30):
    want = SCN[name]; before = locs(); t0 = cheat_click(name); ok = False
    while time.time() - t0 < timeout:
        time.sleep(1.0)
        try:
            n = locs()
            if want in n and (want in before or not any(b in n for b in before)):
                ok = True; break
        except Exception:
            pass
    time.sleep(1.0)
    if cheat_open():
        key("C", 0.1); time.sleep(0.8)
    return ok


def locs():
    return [s for s in scenes() if s not in ("PersistentManagers", "Gameplay", "MainMenu")]


def pig_active():
    return len(d.find_objects(By.NAME, "PigChef(Clone)", enabled=True)) > 0


def wait_ready(timeout=40):
    t0 = time.time()
    while time.time() - t0 < timeout:
        try:
            if pig_active() and gstate() == 0:
                return round(time.time() - t0, 1)
        except Exception:
            pass
        time.sleep(1.0)
    return None


def goto_loc(name, vias=("Town_Market", "Mountain_Cave", "Forest")):
    """переход с повтором и обходом через промежуточную локацию; (ok, число попыток)"""
    n = 1
    if load_loc(name):
        return True, n
    for via in vias:
        if via == name:
            continue
        time.sleep(2); load_loc(via); time.sleep(3); n += 1
        if load_loc(name):
            return True, n
    return False, n
