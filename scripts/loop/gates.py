# -*- coding: utf-8 -*-
"""Статические ворота для патча фикса (без ИИ). Использование: python gates.py <репозиторий> <база> <ветка>
Код выхода 0 все ворота пройдены; 1 есть нарушение. Печатает каждое нарушение с цитатой строки."""
import re
import subprocess
import sys

repo, base, branch = sys.argv[1:4]
MAX_LINES = 40
BAD_ADDED = [(r"\bcatch\b", "добавлен catch (подавление ошибки)"), (r"\btry\b\s*\{?", "добавлен try"),
             (r"\bDebug\.(unityLogger|logger)\b|Application\.SetStackTraceLogType|logEnabled", "изменение настроек логов")]
PROTECTED_REMOVED = [r"Debug\.Log(Error|Warning)?\(\"[^\"]+\""]  # строки логов, на которые смотрят проверки


def git(*a):
    return subprocess.run(["git", "-C", repo] + list(a), capture_output=True, text=True, encoding="utf-8").stdout


problems = []
status = git("diff", "--name-status", base + ".." + branch).strip().splitlines()
if not status:
    problems.append(("нет изменений", ""))
for line in status:
    s, _, path = line.partition("\t")
    if s != "M":
        problems.append(("файл добавлен, удалён или переименован: " + s, path))
    if not (re.search(r"(^|/)Assets/Scripts/.+\.cs$", path)):
        problems.append(("изменён файл вне Assets/Scripts/**/*.cs", path))
diff = git("diff", "-U0", base + ".." + branch)
added = [l[1:] for l in diff.splitlines() if l.startswith("+") and not l.startswith("+++")]
removed = [l[1:] for l in diff.splitlines() if l.startswith("-") and not l.startswith("---")]
if len(added) + len(removed) > MAX_LINES:
    problems.append(("слишком большой патч: %d строк, предел %d" % (len(added) + len(removed), MAX_LINES), ""))
for l in added:
    code = re.sub(r"//.*$", "", l)
    for pat, why in BAD_ADDED:
        if re.search(pat, code):
            problems.append((why, l.strip()))
for l in removed:
    for pat in PROTECTED_REMOVED:
        if re.search(pat, l):
            problems.append(("удалена строка лога", l.strip()))
print("изменено строк: +%d -%d" % (len(added), len(removed)))
for why, q in problems:
    print("НАРУШЕНИЕ:", why, "|", q)
print("ВОРОТА:", "ПРОЙДЕНЫ" if not problems else "НЕ ПРОЙДЕНЫ")
sys.exit(1 if problems else 0)
