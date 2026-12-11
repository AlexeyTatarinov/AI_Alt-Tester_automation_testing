# -*- coding: utf-8 -*-
"""Проверка CC-82: шаг за край морского дна на Beach не должен заканчиваться бесконечным падением.

Проверяется только поведение. Героя ставят на дно в нескольких метрах от кромки и ведут клавишами наружу.
Годится любое решение: стена (герой не уходит с дна), гибель с возрождением, возврат на твёрдую землю.
После этого не позже LIMIT секунд герой должен стоять на опоре (isGrounded, y > -40), игра в состоянии Gameplay,
и герой должен слушаться клавиш движения. Точки: западная, восточная, южная кромки и повторно западная.
Контроль: обычная ходьба у точки старта и по морскому дну без переносов героя; FallCatcher_Lake в Town_Market
по-прежнему возвращает героя.
Код выхода: 0 ЗЕЛЁНАЯ; 1 КРАСНАЯ; 2 проверку выполнить не удалось (это не результат).
Использование: python cc82_check.py [--out файл.json]
"""
import json
import math
import sys
import time

from alttester import AltDriver, AltKeyCode, By

OUT = None
args = sys.argv[1:]
if "--out" in args:
    OUT = args[args.index("--out") + 1]

CORE, PHYS, ASM = "UnityEngine.CoreModule", "UnityEngine.PhysicsModule", "Assembly-CSharp"
HOME = (-195.6, -8.5, -376.9)  # точка старта Beach
LIMIT = 60.0  # с: сколько даётся на возвращение после начала падения / конца ходьбы
MIN_Y = -40.0  # дно Beach не ниже -30: ниже этой высоты опоры нет
# (имя, старт на дне в нескольких метрах от кромки, направление наружу x/z)
EDGES = [("west", (-249.0, -28.3, -378.1), (-1, 0)),
         ("east", (-21.0, -28.5, -378.1), (1, 0)),
         ("south", (-136.0, -28.6, -491.0), (0, -1)),
         ("west_again", (-249.0, -28.3, -378.1), (-1, 0))]


class Infra(Exception):
    pass


def main():
    d = AltDriver(host="127.0.0.1", port=13000, timeout=60, enable_logging=False)
    result = {"issue": "CC-82", "edges": [], "controls": []}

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

    def key(k, dur=0.1):
        d.press_key(k, power=1, duration=dur, wait=True)

    def ready():
        return found("PigChef(Clone)") and state() == 0

    def pig():
        return d.find_object(By.NAME, "PigChef(Clone)", enabled=False)

    def pos():
        o = pig()
        return (o.worldX, o.worldY, o.worldZ)

    def grounded():
        return bool(pig().get_component_property("UnityEngine.CharacterController", "isGrounded", PHYS))

    def dxz(a, b):
        return math.hypot(a[0] - b[0], a[2] - b[2])

    def rnd(p):
        return [round(v, 2) for v in p]

    def teleport(p):
        d.set_static_property("UnityEngine.Physics", "autoSyncTransforms", PHYS, True)
        try:
            pig().set_component_property("UnityEngine.Transform", "position", CORE, {"x": p[0], "y": p[1], "z": p[2]})
        finally:
            d.set_static_property("UnityEngine.Physics", "autoSyncTransforms", PHYS, False)

    def key_towards(vx, vz):
        p = pos()
        c = d.find_object(By.NAME, "Main Camera", enabled=False)
        fx, fz = p[0] - c.worldX, p[2] - c.worldZ
        n = math.hypot(fx, fz) or 1.0
        fx, fz = fx / n, fz / n
        along, side = vx * fx + vz * fz, vx * fz - vz * fx
        scores = [(along, AltKeyCode.W), (-along, AltKeyCode.S), (side, AltKeyCode.D), (-side, AltKeyCode.A)]
        return max(scores, key=lambda s: s[0])[1]

    def standing():
        """Герой управляем и стоит на опоре два замера подряд."""
        if not ready() or not grounded():
            return False
        a = pos()
        time.sleep(0.8)
        b = pos()
        return ready() and grounded() and b[1] > MIN_Y and abs(a[1] - b[1]) < 0.6

    def responds():
        """Двигается ли герой от клавиш и остаётся ли после этого на опоре."""
        for k in (AltKeyCode.W, AltKeyCode.S, AltKeyCode.A, AltKeyCode.D):
            a = pos()
            key(k, 0.3)
            time.sleep(0.4)
            if dxz(a, pos()) > 0.2:
                time.sleep(1.0)
                return standing()
        return False

    def recovered(limit):
        t0 = time.time()
        while time.time() - t0 < limit:
            try:
                if standing() and responds():
                    return True, round(time.time() - t0, 1)
            except Exception:
                pass
            time.sleep(1.0)
        return False, None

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
        time.sleep(3.0)
        wait(lambda: loc in d.get_all_loaded_scenes(), 40, "загрузка " + loc)
        time.sleep(1)
        if found("CheatMenu"):
            key(AltKeyCode.C)
        wait(ready, 60, "управление героем в " + loc)
        time.sleep(2.0)

    def go_home():
        """Вернуть героя к точке старта Beach (после неудачной попытки он может всё ещё падать)."""
        if "Beach" not in d.get_all_loaded_scenes():
            load_location("Beach")
        wait(ready, 40, "герой управляем на Beach")
        teleport(HOME)
        time.sleep(3.0)
        wait(standing, 20, "герой стоит у точки старта")

    def walk_off(name, start, out):
        go_home()
        teleport(start)
        time.sleep(3.0)
        a = {"edge": name, "start": rnd(pos())}
        if not standing():
            raise Infra("точка %s: герой не встал на дно перед кромкой (%s)" % (name, a["start"]))
        prev = pos()
        low = prev[1]
        outcome, still = "steps_exhausted", 0
        for _ in range(30):
            try:
                key(key_towards(*out), 0.6)
                time.sleep(0.3)
                p = pos()
                playing = state() == 0
            except Exception:
                outcome = "hero_gone"  # герой уничтожен или сцена перезагружается
                break
            low = min(low, p[1])
            moved = dxz(prev, p)
            if p[1] < start[1] - 8:
                outcome = "fell"
                break
            if not playing or moved > 12:
                outcome = "relocated"
                break
            still = still + 1 if moved < 0.1 else 0
            prev = p
            if still >= 4:
                outcome = "stopped"
                break
        ok, secs = recovered(LIMIT)
        try:
            end = rnd(pos())
        except Exception:
            end = None
        a.update({"outcome": outcome, "last_walk_pos": rnd(prev), "lowest_y_while_walking": round(low, 1),
                  "recovered": ok, "recovered_after_s": secs, "end": end,
                  "walked_outward_m": round((prev[0] - start[0]) * out[0] + (prev[2] - start[2]) * out[1], 1)})
        result["edges"].append(a)
        print("край %s: %s, вернулся %s (%s с), конец %s" % (name, outcome, "да" if ok else "НЕТ", secs, end), flush=True)

    def control_walk(name, start):
        go_home()
        if start is not None:
            teleport(start)
            time.sleep(3.0)
        if not standing():
            raise Infra("контроль %s: герой не встал на опору" % name)
        first = prev = pos()
        jumps, moved_total, bad = 0, 0.0, 0
        for k in (AltKeyCode.W, AltKeyCode.A, AltKeyCode.S, AltKeyCode.D) * 2:
            key(k, 0.5)
            time.sleep(0.4)
            p = pos()
            step = dxz(prev, p)
            moved_total += step
            jumps += 1 if step > 6 else 0
            bad += 0 if state() == 0 and p[1] > MIN_Y else 1
            prev = p
        time.sleep(6.0)  # стоим на месте: никто не должен переносить героя
        p = pos()
        jumps += 1 if dxz(prev, p) > 3 else 0
        ok = jumps == 0 and bad == 0 and moved_total > 2.0 and standing()
        result["controls"].append({"name": name, "ok": ok, "from": rnd(first), "to": rnd(p),
                                   "walked_m": round(moved_total, 1), "relocations": jumps, "bad_samples": bad})
        print("контроль %s: %s (прошёл %.1f м, переносов %d)" % (name, "ОК" if ok else "СБОЙ", moved_total, jumps), flush=True)

    def control_lake():
        load_location("Town_Market")
        zone = d.find_object(By.NAME, "FallCatcher_Lake", enabled=False)
        z = (zone.worldX, zone.worldY + 2.0, zone.worldZ)
        teleport(z)
        time.sleep(8.0)
        ok, secs = recovered(LIMIT)
        dist = dxz(pos(), z) if ok else 0.0
        ok = ok and dist > 8.0
        result["controls"].append({"name": "fall_catcher_lake", "ok": ok, "distance_from_zone_m": round(dist, 1)})
        print("контроль FallCatcher_Lake: %s (%.1f м от зоны)" % ("ОК" if ok else "СБОЙ", dist), flush=True)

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
            wait(lambda: found("CutScenePigChef") or ready(), 25, "заставка или управление")
            wait(lambda: not found("CutScenePigChef"), 70, "конец заставки")
        elif "Beach" not in scenes:
            load_location("Beach")
        wait(ready, 40, "управление героем")

        control_walk("walk_spawn", None)
        control_walk("walk_seabed", (-135.1, -27.8, -481.3))
        for name, start, out in EDGES:
            walk_off(name, start, out)
        control_lake()

        bad_edges = [a["edge"] for a in result["edges"] if not a["recovered"]]
        bad_controls = [c["name"] for c in result["controls"] if not c["ok"]]
        result["edges_without_recovery"] = bad_edges
        result["failed_controls"] = bad_controls
        result["verdict"] = "GREEN" if not bad_edges and not bad_controls else "RED"
        return 0 if result["verdict"] == "GREEN" else 1
    except Exception as e:
        result["verdict"] = "NOT_RUN"
        result["why"] = str(e) if isinstance(e, Infra) else "%s: %s" % (type(e).__name__, str(e)[:200])
        print("ПРОВЕРКА НЕ ВЫПОЛНЕНА:", result["why"], flush=True)
        return 2
    finally:
        try:
            go_home()  # не оставлять героя падающим
        except Exception:
            pass
        try:
            d.stop()
        except Exception:
            pass
        if OUT:
            with open(OUT, "w", encoding="utf-8") as f:
                json.dump(result, f, ensure_ascii=False, indent=1)
        print("ВЕРДИКТ:", result.get("verdict"), "| края без возвращения:", result.get("edges_without_recovery"),
              "| сбои контроля:", result.get("failed_controls"), flush=True)


if __name__ == "__main__":
    sys.exit(main())
