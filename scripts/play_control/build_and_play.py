# -*- coding: utf-8 -*-
"""Остановить Play (если идёт), обновить проект (Assets > Refresh через WM_COMMAND), дождаться компиляции, запустить Play.

Нужен потому, что компиляция во время Play обрывает связь AltTester с игрой (домен перезагружается).
Порядок: Stop -> правки файлов -> этот скрипт. Не использует мышь и фокус окна.
Выход: 0 игра ответила AltTester после запуска; 2 предусловия; 3 неясное состояние (дальше не трогать).
"""
import ctypes, os, sys, time, json
sys.argv = [sys.argv[0]]  # не принимать флаги restart_play
sys.path.insert(0, os.path.dirname(__file__))
import restart_play as rp

DLL = r"C:\Games\ChopChop\UOP1_Project\Library\ScriptAssemblies\Assembly-CSharp.dll"
u32 = rp.u32


def menu_command(h, top_title, item_title):
    u32.GetMenu.restype = ctypes.c_void_p; u32.GetSubMenu.restype = ctypes.c_void_p
    u32.GetMenu.argtypes = [ctypes.c_void_p]; u32.GetSubMenu.argtypes = [ctypes.c_void_p, ctypes.c_int]
    u32.GetMenuItemCount.argtypes = [ctypes.c_void_p]; u32.GetMenuItemID.argtypes = [ctypes.c_void_p, ctypes.c_int]
    u32.GetMenuStringW.argtypes = [ctypes.c_void_p, ctypes.c_uint, ctypes.c_wchar_p, ctypes.c_int, ctypes.c_uint]

    def nm(menu, i):
        b = ctypes.create_unicode_buffer(256); u32.GetMenuStringW(menu, i, b, 256, 0x400)
        return b.value.replace("&", "").split("\t")[0].strip()

    def find(menu, title):
        for i in range(u32.GetMenuItemCount(menu)):
            if nm(menu, i) == title:
                return i
        return -1

    top = u32.GetMenu(h)
    it = find(top, top_title)
    if it < 0:
        return None
    sub = u32.GetSubMenu(top, it)
    ii = find(sub, item_title)
    if ii < 0:
        return None
    cid = u32.GetMenuItemID(sub, ii)
    u32.PostMessageW(h, 0x0111, cid, 0)
    return cid


def play_item(h):
    """Состояние пункта Edit > Play Mode > Play: checked (редактор в Play), enabled (редактор готов принять команду)."""
    try:
        u32.GetMenu.restype = ctypes.c_void_p; u32.GetSubMenu.restype = ctypes.c_void_p
        u32.GetMenu.argtypes = [ctypes.c_void_p]; u32.GetSubMenu.argtypes = [ctypes.c_void_p, ctypes.c_int]
        u32.GetMenuItemCount.argtypes = [ctypes.c_void_p]; u32.GetMenuItemID.argtypes = [ctypes.c_void_p, ctypes.c_int]
        u32.GetMenuState.argtypes = [ctypes.c_void_p, ctypes.c_uint, ctypes.c_uint]
        u32.GetMenuStringW.argtypes = [ctypes.c_void_p, ctypes.c_uint, ctypes.c_wchar_p, ctypes.c_int, ctypes.c_uint]

        def nm(menu, i):
            b = ctypes.create_unicode_buffer(256); u32.GetMenuStringW(menu, i, b, 256, 0x400)
            return b.value.replace("&", "").split("	")[0].strip()

        def find(menu, title):
            for i in range(u32.GetMenuItemCount(menu)):
                if nm(menu, i) == title:
                    return i
            return -1
        top = u32.GetMenu(h)
        edit = u32.GetSubMenu(top, find(top, "Edit"))
        pm = u32.GetSubMenu(edit, find(edit, "Play Mode"))
        ipl = find(pm, "Play")
        state = u32.GetMenuState(pm, ipl, 0x400)  # MF_BYPOSITION
        return {"checked": bool(state & 0x8), "enabled": not (state & 0x3)}  # MF_CHECKED, MF_GRAYED|MF_DISABLED
    except Exception:
        return None


def play_is_on(h):
    s = play_item(h)
    return None if s is None else s["checked"]


def wait_play_enabled(h, timeout=90):
    """Ждёт, пока пункт Play станет доступным 3 с подряд (после компиляции и импорта он на время серый)."""
    t0 = time.time(); ok_since = None
    while time.time() - t0 < timeout:
        s = play_item(h)
        if s and s["enabled"]:
            ok_since = ok_since or time.time()
            if time.time() - ok_since >= 3:
                return round(time.time() - t0, 1)
        else:
            ok_since = None
        time.sleep(1)
    return None


def main():
    t_start = time.time()
    wins = rp.unity_windows(); rp.step("окна Unity", wins=wins)
    if len(wins) != 1 or wins[0][1] in ("", "0"):
        rp.done(2, "нужен ровно один Unity.exe с главным окном (найдено %d). Ничего не менялось." % len(wins))
    h = int(wins[0][1])
    before = {"frameCount": 10 ** 9, "consoleFlags": None, "scenes": []}
    if rp.port_open() and rp.game_alive(4):
        d = rp.driver()
        before = rp.snapshot(d); rp.step("до", **before)
        try:
            d.set_static_property("UnityEditor.EditorApplication", "isPlaying", "UnityEditor.CoreModule", False)
        except Exception as e:
            rp.step("ответ на isPlaying=False не пришёл (ожидаемо)", err=type(e).__name__)
        try: d.stop()
        except Exception: pass
        t0 = time.time()
        while time.time() - t0 < 40 and rp.game_alive(4): time.sleep(1.0)
        if rp.game_alive(4):
            rp.done(3, "Play не остановился. Дальше не иду.")
        rp.step("Play остановлен", sec=round(time.time() - t0, 1))
        time.sleep(3)
    else:
        on = play_is_on(h)
        rp.step("игра AltTester не отвечает", play_menu_checked=on)
        if on is None:
            rp.done(3, "не смог прочитать состояние Play из меню: дальше не иду.")
        if on:
            cid = menu_command(h, "Edit", "Play Mode")  # проверка существования; сам Stop делаем отдельным пунктом ниже
            sub_cid = rp.menu_play(h)  # Play-пункт работает как переключатель: при включённом Play он его выключает
            time.sleep(6)
            if play_is_on(h):
                rp.done(3, "Play всё ещё включён после команды Stop. Дальше не иду.")
            rp.step("Play без AltTester остановлен через меню")
    m0 = os.path.getmtime(DLL) if os.path.exists(DLL) else 0
    cid = menu_command(h, "Assets", "Refresh")
    if cid is None:
        rp.done(2, "в меню Assets нет пункта Refresh. Play не запускался.")
    rp.step("WM_COMMAND Assets>Refresh отправлен", cmd_id=cid)
    t0 = time.time(); compiled = False
    while time.time() - t0 < 120:
        time.sleep(2)
        if os.path.exists(DLL) and os.path.getmtime(DLL) > m0:
            compiled = True; time.sleep(8); break  # даём завершиться перезагрузке домена
        if time.time() - t0 > 20 and not compiled:
            break  # файл сборки не менялся: компилировать было нечего
    rp.step("после Refresh", compiled=compiled, sec=round(time.time() - t0, 1))
    w = wait_play_enabled(h)
    rp.step("пункт Play доступен" if w is not None else "пункт Play так и не стал доступным за 90 с", sec=w)
    rp.start_phase(wins, before)


if __name__ == "__main__":
    try:
        main()
    except SystemExit:
        raise
    except Exception as e:
        rp.done(3, "необработанная ошибка %s: %s" % (type(e).__name__, str(e)[:200]))
