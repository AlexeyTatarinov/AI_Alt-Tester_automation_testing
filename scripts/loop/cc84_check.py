# -*- coding: utf-8 -*-
"""Проверка CC-84: удар F во время падения в FallCatcher_Lake (Town_Market) не должен давать NullReferenceException.

Только UI-клавиши, телепорт героя (autoSyncTransforms включается на время телепорта) и чтение уведомлений лога.
Код выхода: 0 ЗЕЛЁНАЯ (0 исключений FallCatcher за N попыток); 1 КРАСНАЯ (исключение есть);
            2 проверку выполнить не удалось (нет связи, не загрузилась локация и т.п.): это не результат.
Использование: python cc84_check.py [N попыток с ударом F, по умолчанию 5] [--out файл.json]
Кроме них 2 попытки без F. ЗЕЛЁНАЯ требует: 0 исключений FallCatcher И герой погибает и возрождается во всех попытках.
"""
import json
import sys
import time

from alttester import AltDriver, AltKeyCode, By
from alttester.commands.Notifications.notification_type import NotificationType

N = 5
NO_F = 2
OUT = None
args = sys.argv[1:]
if "--out" in args:
    OUT = args[args.index("--out") + 1]
    del args[args.index("--out"): args.index("--out") + 2]
if args:
    N = int(args[0])

CORE, PHYS = "UnityEngine.CoreModule", "UnityEngine.PhysicsModule"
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
                raw.append({"t": time.time(), "level": str(data.get("level")), "message": data.get("message", ""),
                            "stack": data.get("stackTrace", "")})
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

    def wait_intro_done():
        wait(lambda: found("CutScenePigChef") or ready(), 25, "заставка или управление")
        wait(lambda: not found("CutScenePigChef"), 70, "конец заставки")
        wait(ready, 40, "управление героем")

    result = {"issue": "CC-84", "attempts": []}
    try:
        scenes = d.get_all_loaded_scenes()
        if "MainMenu" in scenes:
            d.find_object(By.NAME, "Button New Game", enabled=False).click()
            for _ in range(10):
                time.sleep(0.4)
                if found("PopupButton - 1"):
                    d.find_object(By.NAME, "PopupButton - 1").click()
                    break
            wait(lambda: "Beach" in d.get_all_loaded_scenes(), 60, "загрузка Beach")
            wait_intro_done()
        if "Town_Market" not in d.get_all_loaded_scenes():
            if not found("CheatMenu"):
                key(AltKeyCode.C)
                wait(lambda: found("CheatMenu"), 8, "меню читов")
            button = None
            for t in d.find_objects(By.PATH, "//CheatMenu/*/Text", enabled=False):
                if t.get_text().startswith("Town_Market"):
                    button = t.get_parent()
            if button is None:
                raise Infra("в меню читов нет кнопки Town_Market")
            button.click()
            wait(lambda: "Town_Market" in d.get_all_loaded_scenes(), 40, "загрузка Town_Market")
            time.sleep(1)
            if found("CheatMenu"):
                key(AltKeyCode.C)
            wait(ready, 40, "управление героем в Town_Market")
        zone = d.find_object(By.NAME, "FallCatcher_Lake", enabled=False)
        zx, zy, zz = zone.worldX, zone.worldY, zone.worldZ
        result["zone"] = [round(zx, 2), round(zy, 2), round(zz, 2)]

        import math
        plan = [("F", n) for n in range(1, N + 1)] + [("noF", n) for n in range(1, NO_F + 1)]
        for kind, n in plan:
            wait(ready, 40, "герой жив и управляем перед попыткой %s %d" % (kind, n))
            time.sleep(1.5)
            raw.clear()
            d.set_static_property("UnityEngine.Physics", "autoSyncTransforms", PHYS, True)
            try:
                player = d.find_object(By.NAME, "PigChef(Clone)", enabled=False)
                player.set_component_property("UnityEngine.Transform", "position", CORE, {"x": zx, "y": zy + 2.0, "z": zz})
            finally:
                d.set_static_property("UnityEngine.Physics", "autoSyncTransforms", PHYS, False)
            if kind == "F":
                for _ in range(3):
                    key(AltKeyCode.F)
                    time.sleep(0.1)
            time.sleep(4.0)
            hits = [r for r in raw if r["level"] == "4" and "NullReferenceException" in r["message"]]
            fall = [r for r in hits if "FallCatcher" in r["stack"]]
            other = len(hits) - len(fall)
            time.sleep(6.0)  # респаун
            wait(ready, 40, "герой возродился после попытки %s %d" % (kind, n))
            pos = d.find_object(By.NAME, "PigChef(Clone)", enabled=False)
            dist = math.hypot(pos.worldX - zx, pos.worldZ - zz)
            respawned = dist > 8.0
            result["attempts"].append({"kind": kind, "n": n, "null_ref_from_FallCatcher": len(fall), "other_null_ref": other,
                                       "respawned": respawned, "distance_from_zone_m": round(dist, 1)})
            print("попытка %s %d: исключений FallCatcher %d, прочих NullReference %d, возрождение %s (%.1f м)" % (kind, n, len(fall), other, "да" if respawned else "НЕТ", dist), flush=True)
        total = sum(a["null_ref_from_FallCatcher"] for a in result["attempts"])
        no_respawn = sum(1 for a in result["attempts"] if not a["respawned"])
        result["verdict"] = "GREEN" if (total == 0 and no_respawn == 0) else "RED"
        result["total_exceptions"] = total
        result["attempts_without_respawn"] = no_respawn
        return 0 if result["verdict"] == "GREEN" else 1
    except Infra as e:
        result["verdict"] = "NOT_RUN"
        result["why"] = str(e)
        print("ПРОВЕРКА НЕ ВЫПОЛНЕНА:", e, flush=True)
        return 2
    except Exception as e:
        result["verdict"] = "NOT_RUN"
        result["why"] = "%s: %s" % (type(e).__name__, str(e)[:200])
        print("ПРОВЕРКА НЕ ВЫПОЛНЕНА:", result["why"], flush=True)
        return 2
    finally:
        try:
            d.remove_notification_listener(NotificationType.LOG)
        except Exception:
            pass
        try:
            d.stop()
        except Exception:
            pass
        if OUT:
            with open(OUT, "w", encoding="utf-8") as f:
                json.dump(result, f, ensure_ascii=False, indent=1)
        print("ВЕРДИКТ:", result.get("verdict"), "| исключений:", result.get("total_exceptions"), flush=True)


if __name__ == "__main__":
    sys.exit(main())
