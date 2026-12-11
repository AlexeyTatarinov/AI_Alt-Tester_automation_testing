# -*- coding: utf-8 -*-
"""Повтор замера REG-90-a (stage 5): 3 раза пауза -> Back to menu -> New Game, затем первый разговор с BardHare.
Старый код (26 ноября): диалог не закрылся, Seed 20 -> 8, 0 исключений. Здесь читаем те же величины.
Использует библиотеки stage 5 (s3blib). Результат: loop_runs/cc90b/seed_<метка>.json. Только чтение игры и клавиши как в stage 5.
Использование: python cc90_seed_check.py <метка>"""
import os
import sys

sys.path.insert(0, r"Test_Ai\scripts\stage5")
sys.path.insert(0, r"Test_Ai\scripts\modules")
from s3blib import *  # noqa

LABEL = sys.argv[1] if len(sys.argv) > 1 else "run"
OUTF = os.path.join(r"Test_Ai\loop_runs\cc90b", "seed_%s.json" % LABEL)
R = {"loops": [], "label": LABEL}


def dump():
    jdump(OUTF, R)


off = log_mark()
prestage("seed_" + LABEL)
try:
    autosync(True)
    if "MainMenu" in scenes():  # свежий Play: первая новая игра, как в stage 5
        time.sleep(5.0)
        new_game()
        wait_play_ready()
        time.sleep(16)
    for i in (1, 2, 3):
        r = {"i": i}
        guard.risky("loop")
        r["to_menu_s"] = to_menu()
        for _ in range(20):
            time.sleep(1.5)
            if "MainMenu" in scenes() and d.find_objects(By.NAME, "Button New Game", enabled=False):
                break
        time.sleep(5.0)
        guard.restore_window("loop%d" % i)
        r["new_game_s"] = new_game()
        wait_play_ready()
        time.sleep(16)
        r["after"] = full_snap("loop%d после" % i, off)
        R["loops"].append(r)
        print("loop", i, r["after"]["inv"], flush=True)
        dump()
    r = converse(off, "talk1")
    R["talk1"] = r
    R["exc_after_talk1"] = exc_summary(off)
    print("talk", json.dumps(brief(r), ensure_ascii=False, default=str), flush=True)
    print("exc", R["exc_after_talk1"]["total"], R["exc_after_talk1"]["by_type"], flush=True)
finally:
    autosync(False)
    R["exc"] = exc_summary(off)
    dump()
    print("готово:", OUTF, flush=True)
