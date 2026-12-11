# -*- coding: utf-8 -*-
"""Проверка (часть CC-90): после выхода в меню и новой игры у каналов RewardItemEvent и GiveItemEvent не остаётся
устаревших подписчиков (уничтоженный InventoryManager), а в игре ровно один живой обработчик.

Читает через AltTester статический метод ChopChopTests.ChopChopProbe (тестовая папка в проекте, только чтение).
Сценарий: New Game; читаем; N раз: Esc, BackToMenu, подтвердить, главное меню (читаем: устаревших быть не должно), 5 с, New Game, читаем.
ЗЕЛЁНАЯ: устаревших 0 везде; число обработчиков после каждой новой игры равно числу в первой игре свежей сессии (законные подписчики не считаются).
Коды выхода: 0 зелёная, 1 красная, 2 проверку выполнить не удалось.
Использование: python cc90_listeners_check.py [N циклов, по умолчанию 3] [--out файл.json]"""
import json
import sys
import time

from alttester import AltDriver, AltKeyCode, By

N = 3
OUT = None
args = sys.argv[1:]
if "--out" in args:
    OUT = args[args.index("--out") + 1]
    del args[args.index("--out"): args.index("--out") + 2]
if args:
    N = int(args[0])
CHANNELS = ("InteractEvent", "AdvanceDialogueEvent", "MoveSelectionEvent", "InventoryActionButtonEvent", "OpenInventoryEvent", "CloseInventoryEvent", "MenuPauseEvent", "MenuUnpauseEvent", "MenuCloseEvent", "JumpEvent", "AttackEvent", "SaveActionButtonEvent")


class Infra(Exception):
    pass


def main():
    d = AltDriver(host="127.0.0.1", port=13000, timeout=60, enable_logging=False)

    def found(name, enabled=True):
        return len(d.find_objects(By.NAME, name, enabled=enabled)) > 0

    def wait(cond, secs, what):
        t0 = time.time()
        while time.time() - t0 < secs:
            try:
                if cond():
                    return
            except Exception:
                pass
            time.sleep(0.4)
        raise Infra("не дождался: " + what)

    def state():
        ui = d.find_object(By.COMPONENT, "UIManager", enabled=False)
        return ui.get_component_property("UIManager", "_gameStateManager._currentGameState", "Assembly-CSharp")

    def ready():
        return found("PigChef(Clone)") and state() == 0

    def read():
        out = {}
        for ch in CHANNELS:
            tot = d.call_static_method("ChopChopTests.ChopChopProbe", "FieldHandlers", "Assembly-CSharp-Editor", ["InputReader", ch], ["System.String", "System.String"])
            stale = d.call_static_method("ChopChopTests.ChopChopProbe", "FieldStale", "Assembly-CSharp-Editor", ["InputReader", ch], ["System.String", "System.String"])
            out[ch] = {"handlers": int(tot), "stale": int(stale)}
        return out

    def new_game():
        d.find_object(By.NAME, "Button New Game", enabled=False).click()
        for _ in range(10):
            time.sleep(0.4)
            if found("PopupButton - 1"):
                d.find_object(By.NAME, "PopupButton - 1").click()
                break
        wait(lambda: "Beach" in d.get_all_loaded_scenes(), 60, "загрузка Beach")
        wait(lambda: found("CutScenePigChef") or ready(), 25, "заставка или управление")
        wait(lambda: not found("CutScenePigChef"), 70, "конец заставки")
        wait(ready, 40, "управление героем")
        time.sleep(1.0)

    def to_menu():
        d.press_key(AltKeyCode.Escape, power=1, duration=0.1, wait=True)
        wait(lambda: found("BackToMenuButton"), 10, "пауза открылась")
        time.sleep(1.0)
        d.find_object(By.NAME, "BackToMenuButton", enabled=False).click()
        wait(lambda: found("PopupButton - 1"), 10, "окно подтверждения")
        d.find_object(By.NAME, "PopupButton - 1").click()
        wait(lambda: "MainMenu" in d.get_all_loaded_scenes() and found("Button New Game"), 40, "главное меню")
        time.sleep(5.0)  # первый клик New Game сразу после появления меню игнорируется

    result = {"issue": "CC-90 (подписки CutsceneManager и DialogueManager)", "readings": []}
    try:
        if "MainMenu" not in d.get_all_loaded_scenes():
            to_menu()
        new_game()
        result["readings"].append({"step": "new game 1", **read()})
        for n in range(1, N + 1):
            to_menu()
            result["readings"].append({"step": "menu %d" % n, **read()})
            new_game()
            result["readings"].append({"step": "new game %d" % (n + 1), **read()})
        bad = []
        for r in result["readings"]:
            for ch in CHANNELS:
                v = r[ch]
                if v["stale"] != 0:
                    bad.append("%s: %s устаревших %d" % (r["step"], ch, v["stale"]))
                base = result["readings"][0][ch]["handlers"]  # первая новая игра в свежей сессии: законные подписчики
                if r["step"].startswith("new game") and v["handlers"] != base:
                    bad.append("%s: %s обработчиков %d (ожидалось %d как в первой игре)" % (r["step"], ch, v["handlers"], base))
        for r in result["readings"]:
            print("%-12s " % r["step"] + " | ".join("%s %d/%d" % (c[:10], r[c]["handlers"], r[c]["stale"]) for c in CHANNELS), flush=True)
        result["problems"] = bad
        result["verdict"] = "GREEN" if not bad else "RED"
        return 0 if not bad else 1
    except Infra as e:
        result["verdict"] = "NOT_RUN"; result["why"] = str(e)
        print("ПРОВЕРКА НЕ ВЫПОЛНЕНА:", e, flush=True)
        return 2
    except Exception as e:
        result["verdict"] = "NOT_RUN"; result["why"] = "%s: %s" % (type(e).__name__, str(e)[:200])
        print("ПРОВЕРКА НЕ ВЫПОЛНЕНА:", result["why"], flush=True)
        return 2
    finally:
        try: d.stop()
        except Exception: pass
        if OUT:
            with open(OUT, "w", encoding="utf-8") as f:
                json.dump(result, f, ensure_ascii=False, indent=1)
        print("ВЕРДИКТ:", result.get("verdict"), "| нарушений:", len(result.get("problems", [])), flush=True)


if __name__ == "__main__":
    sys.exit(main())
