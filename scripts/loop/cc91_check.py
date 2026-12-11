# -*- coding: utf-8 -*-
"""Проверка CC-91: Q (кнопка действия) в открытом инвентаре не должна давать NullReferenceException в UIActionButton.ClickActionButton.

Шаги на попытку: Tab (инвентарь, состояние 2), Q, ожидание 2,5 с, чтение уведомлений лога, Tab (закрыть, состояние 0).
ЗЕЛЁНАЯ: 0 исключений из UIActionButton И инвентарь после Q всё ещё открыт И Tab его закрывает (игра не зависла).
Коды выхода: 0 зелёная; 1 красная; 2 проверку выполнить не удалось (это не результат).
Использование: python cc91_check.py [N попыток, по умолчанию 3] [--out файл.json]"""
import json
import sys
import time

from alttester import AltDriver, AltKeyCode, By
from alttester.commands.Notifications.notification_type import NotificationType

N = 3
OUT = None
args = sys.argv[1:]
if "--out" in args:
    OUT = args[args.index("--out") + 1]
    del args[args.index("--out"): args.index("--out") + 2]
if args:
    N = int(args[0])
raw = []


class Infra(Exception):
    pass


def main():
    d = AltDriver(host="127.0.0.1", port=13000, timeout=60, enable_logging=False)
    handler = d._connection._notification_handler
    orig = handler.handle_notification

    def spy(message):
        if message.get("commandName") == "logNotification":
            try:
                data = json.loads(message["data"])
                raw.append({"level": str(data.get("level")), "message": data.get("message", ""), "stack": data.get("stackTrace", "")})
            except Exception:
                pass
        return orig(message)

    handler.handle_notification = spy
    d.add_notification_listener(NotificationType.LOG, lambda r: None)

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

    def key(k):
        d.press_key(k, power=1, duration=0.1, wait=True)

    def ready():
        return found("PigChef(Clone)") and state() == 0

    result = {"issue": "CC-91", "attempts": []}
    try:
        if "MainMenu" in d.get_all_loaded_scenes():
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
        for n in range(1, N + 1):
            wait(ready, 30, "управление перед попыткой %d" % n)
            time.sleep(1.0)
            raw.clear()
            key(AltKeyCode.Tab)
            wait(lambda: state() == 2, 10, "инвентарь открылся (попытка %d)" % n)
            time.sleep(1.0)
            key(AltKeyCode.Q)
            time.sleep(2.5)
            hits = [r for r in raw if r["level"] == "4" and "NullReferenceException" in r["message"]]
            from_button = [r for r in hits if "UIActionButton.ClickActionButton" in r["stack"]]
            still_open = state() == 2
            key(AltKeyCode.Tab)
            closed = False
            try:
                wait(lambda: state() == 0, 8, "инвентарь закрылся")
                closed = True
            except Infra:
                pass
            result["attempts"].append({"n": n, "null_ref_from_UIActionButton": len(from_button), "other_null_ref": len(hits) - len(from_button),
                                       "inventory_still_open_after_Q": still_open, "closes_with_Tab": closed})
            print("попытка %d: исключений UIActionButton %d, прочих %d, инвентарь открыт после Q: %s, закрывается Tab: %s" % (
                n, len(from_button), len(hits) - len(from_button), "да" if still_open else "НЕТ", "да" if closed else "НЕТ"), flush=True)
            if not closed:
                raise Infra("после попытки %d инвентарь не закрылся: прогон недействителен" % n)
        bad = sum(a["null_ref_from_UIActionButton"] for a in result["attempts"])
        notopen = sum(1 for a in result["attempts"] if not a["inventory_still_open_after_Q"])
        result["total_exceptions"] = bad
        result["verdict"] = "GREEN" if (bad == 0 and notopen == 0) else "RED"
        return 0 if result["verdict"] == "GREEN" else 1
    except Infra as e:
        result["verdict"] = "NOT_RUN"; result["why"] = str(e)
        print("ПРОВЕРКА НЕ ВЫПОЛНЕНА:", e, flush=True)
        return 2
    except Exception as e:
        result["verdict"] = "NOT_RUN"; result["why"] = "%s: %s" % (type(e).__name__, str(e)[:200])
        print("ПРОВЕРКА НЕ ВЫПОЛНЕНА:", result["why"], flush=True)
        return 2
    finally:
        try: d.remove_notification_listener(NotificationType.LOG)
        except Exception: pass
        try: d.stop()
        except Exception: pass
        if OUT:
            with open(OUT, "w", encoding="utf-8") as f:
                json.dump(result, f, ensure_ascii=False, indent=1)
        print("ВЕРДИКТ:", result.get("verdict"), "| исключений:", result.get("total_exceptions"), flush=True)


if __name__ == "__main__":
    sys.exit(main())
