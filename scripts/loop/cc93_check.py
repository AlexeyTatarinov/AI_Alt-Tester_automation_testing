# -*- coding: utf-8 -*-
"""Проверка CC-93: громкость Master не должна теряться, если перед Save открыть вкладку Language.

Настройки открываются из главного меню, всё делается кликами по кнопкам интерфейса. Два сценария:
 control: понизить Master, Save на вкладке Audio, закрыть, открыть снова;
 bug:     понизить Master ещё раз, открыть Language, сменить язык, Save, закрыть, открыть снова.
В каждом проверяется значение на экране, в работающей игре (SettingsSO) и в save.chop.
В конце настройки в памяти и save.chop / save.chop.bak возвращаются к исходным.
Код выхода: 0 ЗЕЛЁНАЯ; 1 КРАСНАЯ; 2 проверку выполнить не удалось (это не результат).
Lock не берёт (его держит вызывающий). Использование: python cc93_check.py [--out файл.json]"""
import json
import os
import shutil
import sys
import tempfile
import time

from alttester import AltDriver, By

OUT = None
args = sys.argv[1:]
if "--out" in args:
    OUT = args[args.index("--out") + 1]
    del args[args.index("--out"): args.index("--out") + 2]

ASM = "Assembly-CSharp"
STEPS = 3  # сколько раз нажимается «меньше» в каждом сценарии (шаг 0.1)
SAVE_FILES = ["save.chop", "save.chop.bak"]
FIELDS = ["_masterVolume", "_musicVolume", "_sfxVolume", "_resolutionsIndex", "_antiAliasingIndex",
          "_shadowDistance", "_isFullscreen"]


class Infra(Exception):
    pass


def main():
    result = {"issue": "CC-93", "scenarios": {}, "failures": []}
    d = None
    backup_dir = None
    data_dir = None
    existed = {}
    orig_mem = {}
    orig_lang = None
    changed = False

    def objs(path):
        return d.find_objects(By.PATH, path, enabled=True)

    def wait(cond, secs, what):
        t0 = time.time()
        while time.time() - t0 < secs:
            try:
                if cond():
                    return
            except Exception:
                pass
            time.sleep(0.3)
        raise Infra("не дождался: " + what)

    def click(path):
        found = objs(path)
        if len(found) != 1:
            raise Infra("ожидался один объект %s, найдено %d" % (path, len(found)))
        found[0].click()
        time.sleep(0.7)

    def settings_open():
        return len(objs("//Settings_Panel_PR")) > 0

    def open_settings():
        click("//MainMenu_Panel//Button Settings ")
        wait(settings_open, 8, "окно настроек")
        wait(lambda: objs("//Audio_Panel"), 8, "вкладка Audio")

    def close_settings():
        click("//Settings_Panel_PR//Button Close")
        wait(lambda: not settings_open(), 8, "окно настроек закрылось")

    def ctrl(prop):
        c = d.find_object(By.COMPONENT, "UISettingsController", enabled=False)
        return c.get_component_property("UISettingsController", prop, ASM)

    def system():
        return d.find_object(By.COMPONENT, "SettingsSystem", enabled=False)

    def mem(prop):
        return system().get_component_property("SettingsSystem", prop, ASM)

    def master_ui():
        return int(ctrl("_audioComponent._masterVolumeField._currentSelectedOption_Text.text"))

    def lang_ui():
        return str(ctrl("_languageComponent._languageField._currentSelectedOption_Text.text"))

    def row_button(field, button):
        """Кнопка ButtonNext/ButtonPrevious нужной строки: сопоставление по высоте на экране."""
        y = ctrl("%s.%s.transform.position" % (field, "_buttonPrevious" if button == "ButtonPrevious" else "_buttonNext"))["y"]
        found = objs("//Settings_Panel_PR//" + button)
        if not found:
            raise Infra("нет кнопок " + button)
        best = min(found, key=lambda o: abs(o.y - y))
        if abs(best.y - y) > 8:
            raise Infra("не нашёл кнопку %s строки %s (y=%s, ближайшая %s)" % (button, field, y, best.y))
        return best

    def press_row(field, button):
        row_button(field, button).click()
        time.sleep(0.5)

    def lower_master(steps):
        before = master_ui()
        if before < steps:
            raise Infra("Master слишком низкий (%d), понижать некуда" % before)
        for _ in range(steps):
            press_row("_audioComponent._masterVolumeField", "ButtonPrevious")
        after = master_ui()
        if after != before - steps:
            raise Infra("кнопка «меньше» не сработала: было %d, стало %d" % (before, after))
        return after

    def open_tab(tab, panel):
        click("//Settings_Panel_PR//%s" % tab)
        wait(lambda: objs("//" + panel), 8, "вкладка " + panel)

    def change_language(avoid_or_target=None):
        """Без аргумента: переключить на соседний язык. С аргументом: вернуть названный."""
        field = "_languageComponent._languageField"
        start = lang_ui()
        if avoid_or_target is None:
            for button in ("ButtonNext", "ButtonPrevious"):
                press_row(field, button)
                if lang_ui() != start:
                    return lang_ui()
            raise Infra("язык не переключается")
        for button in ("ButtonPrevious", "ButtonNext"):
            for _ in range(20):
                if lang_ui() == avoid_or_target:
                    return avoid_or_target
                prev = lang_ui()
                press_row(field, button)
                if lang_ui() == prev:
                    break
        if lang_ui() != avoid_or_target:
            raise Infra("не удалось вернуть язык " + avoid_or_target)
        return avoid_or_target

    def save_on(panel):
        click("//%s//SaveButton/ButtonToClick" % panel)
        time.sleep(0.8)

    def disk_master():
        with open(os.path.join(data_dir, "save.chop"), encoding="utf-8") as f:
            return float(json.load(f)["_masterVolume"])

    def popup_active():
        return len(d.find_objects(By.COMPONENT, "UIPopup", enabled=True)) > 0

    def verify(name, expected):
        close_settings()
        open_settings()
        got = {"expected": expected / 10.0, "ui_after_reopen": master_ui() / 10.0,
               "running_game": round(float(mem("_currentSettings.MasterVolume")), 3),
               "save_file": round(disk_master(), 3)}
        result["scenarios"][name] = got
        for key in ("ui_after_reopen", "running_game", "save_file"):
            if abs(got[key] - got["expected"]) > 0.01:
                result["failures"].append("%s: %s = %s, ожидалось %s" % (name, key, got[key], got["expected"]))
        print("%-8s ожидается %.1f | экран %.1f, в игре %s, в save.chop %s" % (
            name, got["expected"], got["ui_after_reopen"], got["running_game"], got["save_file"]), flush=True)

    try:
        d = AltDriver(host="127.0.0.1", port=13000, timeout=30, enable_logging=False)
        if "MainMenu" not in d.get_all_loaded_scenes():
            raise Infra("нужно главное меню (перезапустите Play)")
        wait(lambda: objs("//MainMenu_Panel//Button Settings ") or settings_open(), 15, "главное меню")
        if settings_open():
            close_settings()
        data_dir = d.get_static_property("UnityEngine.Application", "persistentDataPath", "UnityEngine.CoreModule")
        backup_dir = tempfile.mkdtemp(prefix="cc93_save_")
        for name in SAVE_FILES:
            src = os.path.join(data_dir, name)
            existed[name] = os.path.exists(src)
            if existed[name]:
                shutil.copy2(src, os.path.join(backup_dir, name))
        result["save_backup"] = backup_dir
        for f in FIELDS:
            orig_mem["_currentSettings." + f] = mem("_currentSettings." + f)

        open_settings()
        if master_ui() < 2 * STEPS:
            # мало места для двух понижений: это не про баг, но проверку честно провести нельзя
            raise Infra("исходный Master %d/10 слишком низкий для проверки" % master_ui())
        result["original_master_ui"] = master_ui() / 10.0
        open_tab("Language_Tab", "Language_Panel")
        orig_lang = lang_ui()
        result["original_language"] = orig_lang
        open_tab("Audio_Tab", "Audio_Panel")

        # control: Save без захода на Language
        changed = True
        expected = lower_master(STEPS)
        save_on("Audio_Panel")
        verify("control", expected)

        # bug: понизить, открыть Language, сменить язык, Save
        expected = lower_master(STEPS)
        open_tab("Language_Tab", "Language_Panel")
        warned = popup_active()
        new_lang = change_language()
        save_on("Language_Panel")
        warned = warned or popup_active()
        if warned:
            raise Infra("появилось всплывающее окно (возможно, предупреждение о потере громкости, тикет это допускает): "
                        "нужна ручная оценка")
        verify("bug", expected)
        open_tab("Language_Tab", "Language_Panel")
        lang_after = lang_ui()
        result["language"] = {"chosen": new_lang, "ui_after_reopen": lang_after}
        if lang_after != new_lang:
            result["failures"].append("bug: язык после Save = %s, выбирали %s" % (lang_after, new_lang))
        print("язык     выбран %s, после повторного открытия %s" % (new_lang.encode("ascii", "backslashreplace").decode(),
              lang_after.encode("ascii", "backslashreplace").decode()), flush=True)
        close_settings()
        result["verdict"] = "RED" if result["failures"] else "GREEN"
        return 1 if result["failures"] else 0
    except Infra as e:
        result["verdict"] = "NOT_RUN"
        result["why"] = str(e)
        print("ПРОВЕРКА НЕ ВЫПОЛНЕНА:", e, flush=True)
        return 2
    except Exception as e:
        result["verdict"] = "NOT_RUN"
        result["why"] = "%s: %s" % (type(e).__name__, str(e)[:200])
        print("ПРОВЕРКА НЕ ВЫПОЛНЕНА:", result["why"].encode("ascii", "backslashreplace").decode(), flush=True)
        return 2
    finally:
        if changed:
            problems = []
            # 1) значения настроек в памяти (SettingsSO)
            for prop, value in orig_mem.items():
                try:
                    system().set_component_property("SettingsSystem", prop, ASM, value)
                except Exception as e:
                    problems.append("%s: %s" % (prop, str(e)[:80]))
            # 2) язык через интерфейс; его Save заодно переносит значения из п.1 в saveData игры
            try:
                if settings_open():
                    close_settings()
                open_settings()
                result["restored_master_ui"] = master_ui() / 10.0
                open_tab("Language_Tab", "Language_Panel")
                if orig_lang and lang_ui() != orig_lang:
                    change_language(orig_lang)
                save_on("Language_Panel")
                close_settings()
                result["restored_save_data_master"] = round(float(mem("_saveSystem.saveData._masterVolume")), 3)
            except Exception as e:
                problems.append("интерфейс: %s" % str(e)[:120])
            # 3) файлы сохранения байт в байт
            for name in SAVE_FILES:
                try:
                    dst = os.path.join(data_dir, name)
                    if existed.get(name):
                        shutil.copyfile(os.path.join(backup_dir, name), dst)
                    elif os.path.exists(dst):
                        os.remove(dst)
                except Exception as e:
                    problems.append("%s: %s" % (name, str(e)[:80]))
            result["restore_problems"] = problems
            if problems:
                print("ВОССТАНОВЛЕНИЕ с замечаниями:", len(problems), "| копия:", backup_dir, flush=True)
        try:
            if d is not None:
                d.stop()
        except Exception:
            pass
        if OUT:
            with open(OUT, "w", encoding="utf-8") as f:
                json.dump(result, f, ensure_ascii=False, indent=1)
        print("ВЕРДИКТ:", result.get("verdict"), "| расхождений:", len(result["failures"]), flush=True)


if __name__ == "__main__":
    sys.exit(main())
