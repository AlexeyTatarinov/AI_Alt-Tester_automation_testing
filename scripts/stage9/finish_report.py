# -*- coding: utf-8 -*-
p = r"Test_Ai\Reports_2026-11-21\results\modules_stage9_20261129\report.md"
s = open(p, encoding="utf-8").read()
summ = """Отчёт писался по ходу. Старт 11:52.

**Итог: все блоки 1–6 выполнены** (Groen не найден, Gluecose и #518 пропущены).

| ID | Вердикт | Образцы / суть |
|---|---|---|
| память | без вердикта | прирост за переходы в основном graphics memory, освобождается после GC + UnloadUnusedAssets; в простое роста нет |
| CAM-04n | PASS | камера управляется I/J/K/L; эмулированная мышь называется `AltMouse` |
| LOG-01 | PASS | предупреждение level 3, ошибка и исключение level 4 |
| L10N-95 | FAIL | fr и it: «No translation found» в диалоге |
| L10N-97 | PASS | в подсказках текста нет; CC-97 на экране не виден |
| CC98-RT (PlantCritter, Klipper) | FAIL | здоровье 0, смерть с 1-го засчитанного удара |
| #483 / #262 / #416 | повторились | 3 из 3 / 3 из 3 после New Game (0 из 3 после читов) / 1 из 3 |
"""
s = s.replace("Отчёт пишется по ходу. Старт 11:52.\n", summ)
s += open(r"Test_Ai\scripts\stage9\tail.md", encoding="utf-8").read()
open(p, "w", encoding="utf-8").write(s)
print([l for l in s.splitlines() if l.startswith("## ")])
