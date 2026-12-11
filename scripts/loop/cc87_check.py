# -*- coding: utf-8 -*-
"""Проверка CC-87: Space в "мёртвой" фазе диалога с BardHare не должен давать ArgumentOutOfRangeException из DialogueManager.

Сценарий: (грязная сессия) полный разговор с BardHare -> Back to menu -> New Game; затем подход к BardHare, E,
Space (тап 0.05 с, пауза 0.3 с) до закрытия диалога или лимита нажатий; Yes/No выбирается кликом по кнопке.
Исключения берутся из потока уведомлений лога AltTester (level 4 = Exception).
Код выхода: 0 ЗЕЛЁНАЯ (0 ArgumentOutOfRangeException из DialogueManager за весь диалог);
            1 КРАСНАЯ (исключение есть);
            2 проверку выполнить не удалось (нет связи, диалог не открылся, мало нажатий): это не результат.
ЗЕЛЁНАЯ НЕ требует закрытия диалога (это CC-90).
Использование: python cc87_check.py [--clean] [--cycles N] [--keep-session] [--lock] [--out файл.json]
  Всегда начинает с перезапуска Play (build_and_play.py, ~45 с): результат зависит от истории сессии (сколько разговоров уже было).
  по умолчанию: грязная сессия: N=2 предварительных разговора с BardHare (каждый: Back to menu -> New Game), проверяемый диалог третий.
  --clean: без предварительных разговоров (проверяемый диалог первый в сессии). --keep-session: не перезапускать Play.
  --lock: взять эксклюзивный лок loop_runs\\unity.lock на время работы.
Работает из MainMenu и из игры (из игры идёт Back to menu -> New Game).
"""
import json
import math
import os
import sys
import time

from alttester import AltDriver, AltKeyCode, By
from alttester.commands.Notifications.notification_type import NotificationType

LOCK = r"Test_Ai\loop_runs\unity.lock"
HARE = (-138.81, -3.85, -326.21)
MAX_PRESSES = 90          # лимит нажатий Space в проверяемом диалоге
MIN_PRESSES = 20          # меньше -> проверка не выполнена (не доказано)
DIALOGUE_TIMEOUT = 150
CORE, PHYS = "UnityEngine.CoreModule", "UnityEngine.PhysicsModule"

args = sys.argv[1:]
OUT = None
if "--out" in args:
    OUT = args[args.index("--out") + 1]
    del args[args.index("--out"): args.index("--out") + 2]
CLEAN = "--clean" in args
USE_LOCK = "--lock" in args
CYCLES = 2
if "--cycles" in args:
    CYCLES = int(args[args.index("--cycles") + 1])
    del args[args.index("--cycles"): args.index("--cycles") + 2]

raw = []


WEDGED = []


class Infra(Exception):
    pass


class Wedge(Infra):
    """сессия Play застряла (диалог не закрывается, пауза недоступна): лечится только перезапуском Play"""


def take_lock():
    t0 = time.time()
    while True:
        try:
            fd = os.open(LOCK, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            os.write(fd, ("cc87_check pid %d\n" % os.getpid()).encode())
            os.close(fd)
            return
        except FileExistsError:
            if time.time() - t0 > 40 * 60:
                raise Infra("лок unity.lock не освободился за 40 минут")
            time.sleep(20)


def free_lock():
    try:
        os.remove(LOCK)
    except OSError:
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

    def comp_active(c):
        return len(d.find_objects(By.COMPONENT, c, enabled=True)) > 0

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

    def key(k, dur=0.1):
        d.press_key(k, power=1, duration=dur, wait=True)

    def scenes():
        return list(d.get_all_loaded_scenes())

    def ready():
        return found("PigChef(Clone)") and state() == 0

    def dlg():
        return comp_active("UIDialogueManager")

    def choices():
        return comp_active("UIDialogueChoicesManager")

    def hint():
        return comp_active("UIInteraction")

    def line():
        try:
            o = d.find_object(By.NAME, "DialogueLine", enabled=True)
            return o.get_component_property("TMPro.TextMeshProUGUI", "text", "Unity.TextMeshPro")
        except Exception:
            return None

    def pig():
        return d.find_object(By.NAME, "PigChef(Clone)", enabled=False)

    def ppos():
        for _ in range(6):
            try:
                o = pig()
                o.update_object()
                return (o.worldX, o.worldY, o.worldZ)
            except Exception:
                time.sleep(0.25)
        raise Infra("нет PigChef")

    def teleport(x, y, z):
        d.set_static_property("UnityEngine.Physics", "autoSyncTransforms", PHYS, True)
        try:
            pig().set_component_property("UnityEngine.Transform", "position", CORE, {"x": x, "y": y, "z": z})
        finally:
            d.set_static_property("UnityEngine.Physics", "autoSyncTransforms", PHYS, False)

    def to_menu():
        for _ in range(4):
            if any(True for _ in d.find_objects(By.NAME, "Pause_Screen", enabled=True)):
                break
            key(AltKeyCode.Escape)
            time.sleep(1.5)
        else:
            raise Wedge("пауза не открылась (диалог=%s, состояние=%s, сцены=%s)" % (dlg(), state(), scenes()))
        d.find_object(By.NAME, "BackToMenuButton", enabled=False).click()
        time.sleep(1.5)
        d.find_object(By.NAME, "PopupButton - 1", enabled=False).click()
        wait(lambda: "MainMenu" in scenes(), 40, "возврат в MainMenu")
        wait(lambda: len(d.find_objects(By.NAME, "Button New Game", enabled=False)) > 0, 30, "кнопка New Game")
        time.sleep(5.0)

    def new_game():
        d.find_object(By.NAME, "Button New Game", enabled=False).click()
        for _ in range(15):
            time.sleep(0.4)
            try:
                d.find_object(By.NAME, "PopupButton - 1", enabled=False).click()
                break
            except Exception:
                pass
        wait(lambda: "Beach" in scenes(), 60, "загрузка Beach")
        wait_intro_done()

    def wait_intro_done():
        wait(lambda: found("CutScenePigChef") or ready(), 25, "заставка или управление")
        wait(lambda: not found("CutScenePigChef"), 70, "конец заставки")
        wait(ready, 40, "управление героем")
        time.sleep(3)

    def to_hare():
        """подсказка E у BardHare: уйти на 10 м, телепорт на дистанцию, при необходимости подшагнуть"""
        for dist in (1.3, 1.1, 1.0, 1.5):
            teleport(HARE[0] - 10.0, HARE[1] + 0.3, HARE[2])
            time.sleep(1.5)
            teleport(HARE[0] - dist, HARE[1] + 0.3, HARE[2])
            time.sleep(2.0)
            for _ in range(3):
                if hint():
                    return True
                time.sleep(0.4)
        return False

    def open_dialogue():
        if not to_hare():
            try:
                pp = ppos()
                diag = "герой %s, расстояние до зайца %.2f, состояние %s, сцены %s, подсказка %s, диалог %s" % (
                    tuple(round(v, 1) for v in pp), math.hypot(pp[0] - HARE[0], pp[2] - HARE[2]), state(), scenes(), hint(), dlg())
            except Exception as e:
                diag = "диагностика недоступна: %s" % e
            raise Infra("нет подсказки E у BardHare (%s)" % diag)
        key(AltKeyCode.E)
        t0 = time.time()
        while time.time() - t0 < 3 and not dlg():
            time.sleep(0.1)
        if not dlg():
            raise Infra("диалог с BardHare не открылся")

    def click_yes():
        texts = [o.get_text() for o in d.find_objects(By.NAME, "TextChoice", enabled=True)]
        yi = [i for i, t in enumerate(texts) if t.strip().lower() == "yes"]
        if yi:
            d.find_object(By.NAME, "ButtonChoice%d" % (yi[0] + 1), enabled=True).click()
            return True
        return False

    def run_dialogue(max_presses, tap=0.05, pause=0.3):
        """Space (тап tap, пауза pause) до закрытия или лимита. Возвращает словарь с числами."""
        presses = 0
        closed_polls = 0
        replies = []
        t0 = time.time()
        while time.time() - t0 < DIALOGUE_TIMEOUT:
            l = line()
            if l and (not replies or replies[-1] != l):
                replies.append(l)
            if choices():
                if click_yes():
                    time.sleep(2.0)
                    continue
            if dlg():
                closed_polls = 0
                if presses >= max_presses:
                    break
                key(AltKeyCode.Space, tap)
                presses += 1
                time.sleep(pause)
            else:
                closed_polls += 1
                if closed_polls >= 4:
                    break
                time.sleep(0.5)
        closed = not dlg() and closed_polls >= 4
        return {"presses": presses, "replies": len(replies), "closed": closed, "secs": round(time.time() - t0, 1)}

    def aoor_hits():
        return [r for r in raw if r["level"] == "4" and "ArgumentOutOfRangeException" in r["message"]]

    def by_type():
        c = {}
        for r in raw:
            if r["level"] == "4":
                n = r["message"].split(":")[0].split(" ")[0][:80]
                c[n] = c.get(n, 0) + 1
        return c

    result = {"issue": "CC-87", "mode": "clean" if CLEAN else "dirty"}
    try:
        # --- подготовка сессии
        if "MainMenu" in scenes():
            new_game()
            result["start"] = "MainMenu -> New Game"
        else:
            result["start"] = "in game"
            wait(lambda: found("PigChef(Clone)"), 20, "герой в игре")
            if "--keep-session" not in sys.argv:
                # история сессии (сколько разговоров уже было) определяет результат: начинаем с чистого Play
                raise Wedge("старт из игры: перезапуск Play для воспроизводимой истории сессии")
            if dlg() or state() != 0:
                t0 = time.time()
                while time.time() - t0 < 10 and not ready():
                    time.sleep(0.5)
                if not ready():
                    raise Wedge("в игре застрявший диалог/состояние %s" % state())
        if not CLEAN:
            # предусловие тикета: полный разговор -> Back to menu -> New Game
            if result["start"] == "in game":
                to_menu()  # свежая игра: состояние квеста после прошлых разговоров непредсказуемо
                new_game()
            result["precondition"] = []
            for cyc in range(CYCLES):
                raw.clear()
                open_dialogue()
                pre = run_dialogue(60)
                pre["exceptions_by_type"] = by_type()
                result["precondition"].append(pre)
                print("предусловие %d/%d (полный разговор): %s" % (cyc + 1, CYCLES, pre), flush=True)
                time.sleep(2.0)
                to_menu()
                new_game()
        elif result["start"] == "in game":
            # чистую сессию из игры не получить; перезапуск Play делает вызывающий. Просто New Game.
            to_menu()
            new_game()
            result["note"] = "clean mode from in-game state: not a first-conversation session"
        # --- проверяемый диалог
        time.sleep(1.5)
        raw.clear()
        open_dialogue()
        r = run_dialogue(MAX_PRESSES)
        time.sleep(3.0)
        hits = aoor_hits()
        dm = [h for h in hits if "DialogueManager" in h["stack"] or "DialogueManager" in h["message"]]
        result["dialogue"] = r
        result["aoor_total"] = len(hits)
        result["aoor_from_DialogueManager"] = len(dm)
        result["exceptions_by_type"] = by_type()
        result["sample_stack"] = (dm[0]["stack"][:400] if dm else None)
        print("диалог: %s | ArgumentOutOfRange(DialogueManager) %d из %d нажатий; все исключения: %s"
              % (r, len(dm), r["presses"], result["exceptions_by_type"]), flush=True)
        if r["presses"] < MIN_PRESSES and not dm and not r["closed"]:
            raise Infra("слишком мало нажатий Space (%d < %d): отсутствие исключений не доказано" % (r["presses"], MIN_PRESSES))
        result["verdict"] = "GREEN" if not dm else "RED"
        return 0 if not dm else 1
    except Infra as e:
        if isinstance(e, Wedge):
            WEDGED.append(1)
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
        print("ВЕРДИКТ:", result.get("verdict"), "| ArgumentOutOfRange из DialogueManager:", result.get("aoor_from_DialogueManager"), flush=True)


def restart_play():
    """перезапуск Play штатным скриптом (по правилам прогона); ~41 с"""
    import subprocess
    print("перезапуск Play (build_and_play.py)", flush=True)
    subprocess.run([sys.executable, r"Test_Ai\scripts\play_control\build_and_play.py"], check=False)
    time.sleep(5)


if __name__ == "__main__":
    if USE_LOCK:
        try:
            take_lock()
        except Infra as e:
            print("ПРОВЕРКА НЕ ВЫПОЛНЕНА:", e)
            sys.exit(2)
    try:
        if "--keep-session" not in sys.argv:
            # результат зависит от истории Play-сессии (сколько разговоров уже было): всегда начинаем с чистого Play
            restart_play()
        rc = main()
        if rc == 2 and WEDGED:
            restart_play()
            raw.clear()
            WEDGED.clear()
            rc = main()
    finally:
        if USE_LOCK:
            free_lock()
    sys.exit(rc)
