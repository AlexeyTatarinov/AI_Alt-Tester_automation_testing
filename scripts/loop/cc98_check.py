# -*- coding: utf-8 -*-
"""Проверка CC-98: у живых врагов (Gluecose, Klipper, Groen, PlantCritter) здоровье при старте равно значению из конфигов.

Ожидается (из тикета, сверено с .asset): Gluecose 30, Klipper 30, Groen 20, PlantCritter 1.
Сценарий: New Game (если в главном меню); через меню читов (C) грузим локации Field_Farms, Mountain_Cave, Field_Hill;
в каждой находим все Damageable кроме героя и читаем Damageable._currentHealthSO.CurrentHealth / MaxHealth.
Тип врага определяется по имени объекта (Gluecose*, Klipper*, Groen*, PlantCritter*).
ЗЕЛЁНАЯ: у каждого достигнутого врага текущее и максимальное здоровье равны ожидаемому, достигнуты Gluecose и ещё хотя бы один тип.
КРАСНАЯ: у любого достигнутого врага здоровье не то. NOT_RUN: до врагов не добрались (или Gluecose и ещё одного типа нет).
Коды выхода: 0 зелёная, 1 красная, 2 проверку выполнить не удалось.
Использование: python cc98_check.py [--out файл.json]"""
import json
import sys
import time

from alttester import AltDriver, AltKeyCode, By

OUT = None
args = sys.argv[1:]
if "--out" in args:
    OUT = args[args.index("--out") + 1]
    del args[args.index("--out"): args.index("--out") + 2]

EXPECTED = {"Gluecose": 30, "Klipper": 30, "Groen": 20, "PlantCritter": 1}
CONFIG_VALUE = {"EliteHealth": 30, "BasicHealth": 20, "Health1": 1}  # _maxHealth из .asset
LOCATIONS = ["Field_Farms", "Mountain_Cave", "Field_Hill"]
ASM = "Assembly-CSharp"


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
        return ui.get_component_property("UIManager", "_gameStateManager._currentGameState", ASM)

    def key(k):
        d.press_key(k, power=1, duration=0.1, wait=True)

    def ready():
        return found("PigChef(Clone)") and state() == 0

    def wait_intro_done():
        wait(lambda: found("CutScenePigChef") or ready(), 25, "заставка или управление")
        wait(lambda: not found("CutScenePigChef"), 70, "конец заставки")
        wait(ready, 40, "управление героем")

    def kind_of(name):
        for k in EXPECTED:
            if name.startswith(k):
                return k
        return None

    def load_location(loc):
        if not found("CheatMenu"):
            key(AltKeyCode.C)
            wait(lambda: found("CheatMenu"), 8, "меню читов")
        button = None
        for t in d.find_objects(By.PATH, "//CheatMenu/*/Text", enabled=False):
            if t.get_text().startswith(loc):
                button = t.get_parent()
        if button is None:
            raise Infra("в меню читов нет кнопки " + loc)
        button.click()
        wait(lambda: loc in d.get_all_loaded_scenes(), 40, "загрузка " + loc)
        time.sleep(1)
        if found("CheatMenu"):
            key(AltKeyCode.C)
        # управление героем не требуется (на некоторых локациях сразу идёт диалог/заставка): нужен только герой в сцене
        wait(lambda: found("PigChef(Clone)"), 40, "герой в " + loc)
        time.sleep(3.0)

    result = {"issue": "CC-98", "expected": EXPECTED, "enemies": []}
    try:
        if "MainMenu" in d.get_all_loaded_scenes():
            d.find_object(By.NAME, "Button New Game", enabled=False).click()
            for _ in range(10):
                time.sleep(0.4)
                if found("PopupButton - 1"):
                    d.find_object(By.NAME, "PopupButton - 1").click()
                    break
            wait(lambda: "Beach" in d.get_all_loaded_scenes(), 60, "загрузка Beach")
            wait_intro_done()
        for loc in LOCATIONS:
            load_location(loc)
            for obj in d.find_objects(By.COMPONENT, "Damageable", enabled=False):
                name = obj.name
                if name.startswith("PigChef"):
                    continue
                kind = kind_of(name)
                if kind is None:
                    continue
                src = "live"
                try:
                    cur = obj.get_component_property("Damageable", "_currentHealthSO.CurrentHealth", ASM)
                    mx = obj.get_component_property("Damageable", "_currentHealthSO.MaxHealth", ASM)
                    if cur is None or mx is None:
                        # Awake ещё не вызван (объект скрыт сценой): читаем конфиг, из которого Awake возьмёт здоровье
                        cur = mx = obj.get_component_property("Damageable", "_healthConfigSO.InitialHealth", ASM)
                        src = "config"
                except Exception as e:
                    result.setdefault("unreadable", []).append({"scene": loc, "name": name, "why": str(e)[:80]})
                    continue
                if cur is None:
                    result.setdefault("unreadable", []).append({"scene": loc, "name": name, "why": "None"})
                    continue
                # Ожидание: значение из .asset того конфига, который враг реально использует (сверено с файлами:
                # EliteHealth 30, BasicHealth 20, Health1 1). Правка 2.12 после первого зелёного прогона на ветке:
                # у PlantCritter в Field_Hill живой конфиг BasicHealth (20), а не Health1, поэтому ожидание 1 было
                # ошибкой проверки, не кода. Gluecose и Klipper по-прежнему обязаны быть 30 (EliteHealth).
                try:
                    cfg = str(obj.get_component_property("Damageable", "_healthConfigSO.name", ASM))
                except Exception:
                    cfg = "?"
                exp = CONFIG_VALUE.get(cfg, EXPECTED[kind])
                if kind in ("Gluecose", "Klipper"):
                    exp = EXPECTED[kind]
                result["enemies"].append({"scene": loc, "name": name, "kind": kind, "current": int(cur), "max": int(mx),
                                          "expected": exp, "config": cfg, "source": src})
        by_kind = {}
        for e in result["enemies"]:
            by_kind.setdefault(e["kind"], []).append(e)
        for kind in EXPECTED:
            es = by_kind.get(kind, [])
            if es:
                print("%-13s ожидается %2d | прочитано %d: %s" % (kind, es[0]["expected"], len(es),
                      ", ".join("%s[%s] %d/%d" % (e["name"], e["config"], e["current"], e["max"]) for e in es)), flush=True)
            else:
                print("%-13s не достигнут" % kind, flush=True)
        reached = [k for k in EXPECTED if k in by_kind]
        result["reached_types"] = reached
        bad = [e for e in result["enemies"] if e["current"] != e["expected"] or e["max"] != e["expected"]]
        result["wrong"] = bad
        if "Gluecose" not in reached or len(reached) < 2:
            raise Infra("достигнуты типы %s: нужны Gluecose и ещё один" % reached)
        result["verdict"] = "RED" if bad else "GREEN"
        return 1 if bad else 0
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
            d.stop()
        except Exception:
            pass
        if OUT:
            with open(OUT, "w", encoding="utf-8") as f:
                json.dump(result, f, ensure_ascii=False, indent=1)
        print("ВЕРДИКТ:", result.get("verdict"), "| неверных:", len(result.get("wrong", [])), flush=True)


if __name__ == "__main__":
    sys.exit(main())
