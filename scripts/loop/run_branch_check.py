# -*- coding: utf-8 -*-
"""Применить ветку к проекту, пересобрать, запустить игру, выполнить проверку CC-84 (несколько сессий Play), вернуть проект на main.
Использование: python run_branch_check.py <ветка> <N на сессию> <префикс результата> [сессий=2] [--regression]
Код выхода: 0 зелёная (и регрессия цела, если просили), 1 красная, 2 прогон недействителен (штамп сборки, связь, git)."""
import json
import os
import subprocess
import sys
import time

BR, N, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
rest = [a for a in sys.argv[4:] if not a.startswith("--")]
SESSIONS = int(rest[0]) if rest else 2
REGRESSION = "--regression" in sys.argv
CHECK = "cc84_check.py"
if "--script" in sys.argv:
    CHECK = sys.argv[sys.argv.index("--script") + 1]
    rest = [a for a in rest if a != CHECK]
REPO = r"C:\Games\ChopChop"
CLI_TRIAL = r"Test_Ai\cli_trial"
PY = sys.executable
LOOP = os.path.dirname(os.path.abspath(__file__))
PLAY = os.path.join(LOOP, "..", "play_control", "build_and_play.py")
DLL = os.path.join(REPO, "UOP1_Project", "Library", "ScriptAssemblies", "Assembly-CSharp.dll")
LOG = os.path.join(os.environ["LOCALAPPDATA"], "Unity", "Editor", "Editor.log")


def git(*a):
    r = subprocess.run(["git", "-C", REPO] + list(a), capture_output=True, text=True, encoding="utf-8")
    return r.returncode, (r.stdout + r.stderr).strip()


def run(cmd, timeout):
    r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=timeout)
    return r.returncode, r.stdout


def stop_play():
    code = ("from alttester import AltDriver\n"
            "try:\n d=AltDriver(timeout=10,enable_logging=False)\n"
            " try: d.set_static_property('UnityEditor.EditorApplication','isPlaying','UnityEditor.CoreModule',False)\n"
            " except Exception: pass\n d.stop()\nexcept Exception: pass\n")
    subprocess.run([PY, "-c", code], capture_output=True, timeout=60)
    time.sleep(10)


def invalid(why):
    with open(OUT + ".json", "w", encoding="utf-8") as f:
        json.dump({"verdict": "INVALID", "why": why, "branch": BR}, f, ensure_ascii=False)
    print("ПРОГОН НЕДЕЙСТВИТЕЛЕН:", why)
    return 2


def main():
    c, out = git("status", "--porcelain", "--untracked-files=no")
    if out.strip():
        return invalid("дерево не чистое: " + out[:120])
    stop_play()
    # Шаг 1: красная проверка на старом коде (main) в этом же круге. Заодно это гарантирует, что следующая сборка
    # из ветки будет настоящей перекомпиляцией (штамп сборки).
    c, out = run([PY, "-X", "utf8", PLAY], 400)
    print("база (main):", out.strip().splitlines()[-1] if out.strip() else "нет вывода сборки", flush=True)
    if c != 0:
        return invalid("сборка main: код %d" % c)
    c, out = run([PY, "-X", "utf8", os.path.join(LOOP, CHECK), str(N), "--out", OUT + "_main.json"], 900)
    print("\n".join(out.strip().splitlines()[-3:]), flush=True)
    if c != 1:
        return invalid("на старом коде проверка не красная (код %d): круг недействителен" % c)
    stop_play()
    c, out = git("checkout", BR)
    if c != 0:
        return invalid("checkout не удался: " + out[:120])
    t_patch = time.time()
    try:
        results = []
        for s in range(1, SESSIONS + 1):
            c, out = run([PY, "-X", "utf8", PLAY], 400)  # полный Stop -> Refresh -> Play между сессиями
            print("сессия %d:" % s, out.strip().splitlines()[-1] if out.strip() else "нет вывода сборки", flush=True)
            if c != 0:
                return invalid("сборка и запуск Play (сессия %d): код %d" % (s, c))
            if not os.path.exists(DLL) or os.path.getmtime(DLL) < t_patch - 1:
                return invalid("штамп сборки: Assembly-CSharp.dll не новее патча")
            tail = open(LOG, "rb").read()[-6000000:].decode("utf-8", "replace")
            if "error CS" in tail:
                return invalid("в логе есть error CS")
            c, out = run([PY, "-X", "utf8", os.path.join(LOOP, CHECK), str(N), "--out", "%s_s%d.json" % (OUT, s)], 900)
            print("\n".join(out.strip().splitlines()[-9:]), flush=True)
            results.append(c)
            if c == 2:
                return invalid("проверка не выполнена в сессии %d" % s)
        verdict = "GREEN" if all(c == 0 for c in results) else "RED"
        reg = None
        if verdict == "GREEN" and REGRESSION:
            rdir = os.path.join(os.path.dirname(OUT), "regression_" + os.path.basename(OUT))
            rc, rout = run([os.path.join(CLI_TRIAL, ".venv-windows", "Scripts", "python.exe"), "-m", "robot", "--outputdir", rdir,
                            os.path.join(CLI_TRIAL, "tests")], 900)
            reg = [l for l in rout.splitlines() if " tests, " in l][-1:] or ["нет итога"]
            print("регрессия:", reg[0], "| код", rc, flush=True)
            if rc != 0:
                verdict = "REGRESSION_FAILED"
        with open(OUT + ".json", "w", encoding="utf-8") as f:
            json.dump({"verdict": verdict, "branch": BR, "sessions": results, "regression": reg}, f, ensure_ascii=False)
        print("ИТОГ КРУГА:", verdict)
        return 0 if verdict == "GREEN" else 1
    finally:
        git("checkout", "main")


if __name__ == "__main__":
    sys.exit(main())
