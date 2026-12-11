# -*- coding: utf-8 -*-
"""Запуск готовой проверки на Windows-сборке: игра перезапускается, клавиша чит-меню (C) заменяется вызовом
EditorTeleporter.ToggleCheatMenu, потому что в игре чит-клавиши включены только под UNITY_EDITOR.
Сама проверка не меняется. Использование: python run_on_build.py <проверка.py> [аргументы проверки]"""
import os
import runpy
import subprocess
import sys
import time

from alttester import AltDriver, AltKeyCode, By

GAME = r"C:\Games\ChopChop_build\ChopChop.exe"
subprocess.run(["taskkill", "/IM", "ChopChop.exe", "/F"], capture_output=True)
time.sleep(3)
log = os.path.join(os.path.dirname(GAME), "player.log")
subprocess.Popen([GAME, "-screen-fullscreen", "0", "-screen-width", "1280", "-screen-height", "720", "-logFile", log])
time.sleep(15)

original = AltDriver.press_key


def press_key(self, key, *a, **k):
    if key == AltKeyCode.C:
        self.find_object(By.COMPONENT, "EditorTeleporter").call_component_method(
            "EditorTeleporter", "ToggleCheatMenu", "Assembly-CSharp")
        return None
    return original(self, key, *a, **k)


AltDriver.press_key = press_key
check = os.path.join(os.path.dirname(os.path.abspath(__file__)), sys.argv[1])
sys.argv = [check] + sys.argv[2:]
runpy.run_path(check, run_name="__main__")
