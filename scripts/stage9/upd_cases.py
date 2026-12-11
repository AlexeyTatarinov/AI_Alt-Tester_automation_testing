# -*- coding: utf-8 -*-
import json, shutil, os
B = r"Test_Ai\Reports_2026-11-21\results\opus_review_20261124"
F = B + r"\cases_state.json"
BEFORE = B + r"\cases_state.before_stage9.json"
if not os.path.exists(BEFORE):
    shutil.copy2(F, BEFORE)
raw = open(F, "rb").read(); bom = raw.startswith(b"\xef\xbb\xbf"); crlf = b"\r\n" in raw
data = json.loads(raw.decode("utf-8-sig"))
SRC = "Reports_2026-11-21/results/modules_stage9_20261129/report.md"


def put(cid, verdict, module, level, clean, method, notes, until, jira=None):
    rec = {"id": cid, "verdict": verdict, "date": "2026-11-29", "run": "modules_stage9", "source": SRC, "method": method, "needs_clean_play": clean,
           "depends_on": [], "do_not_repeat_until": until, "jira": jira, "notes": notes, "module": module, "level": level}
    old = [x for x in data["cases"] if x["id"] == cid]
    if old:
        if old[0].get("notes"):
            rec["notes"] += " | ранее (%s, %s): %s" % (old[0].get("verdict"), old[0].get("date"), old[0]["notes"])
        rec["jira"] = jira or old[0].get("jira"); old[0].update(rec)
    else:
        data["cases"].append(rec)
    print(cid, verdict, "updated" if old else "added")


put("CAM-04n", "PASS", "M14", "L2", True, "назначения из .inputactions; I/J/K/L по 1 с и 0,2 с; move_mouse с Mouse1 и без; InputSystem.devices", "Редактор. Камера управляется I/J/K/L без мыши. Эмулированная мышь называется AltMouse, поэтому проверка device.name == 'Mouse' (InputReader.cs:169) не требует правой кнопки: поворот без неё 3 из 3. Настоящей мышью не проверялось.", "изменения InputReader/CameraManager")
put("LOG-01", "PASS", "M18", "L2", False, "add_notification_listener(LOG), сырые сообщения; FallCatcher_Lake + 3 F", "1 запуск. data: message, stackTrace, level. Исключение level 4, предупреждение level 3; LogError и исключение оба level 4. Python SDK 2.4.1 читает stack_trace вместо stackTrace.", "обновление AltTester SDK")
put("L10N-95", "FAIL", "M17", "L2", True, "fr и it: New Game, разговор с BardHare, скриншоты", "fr 1 из 1, it 1 из 1: имя говорящего и 2 реплики = 'No translation found'.", "изменения таблиц локализации", jira="CC-95")
put("L10N-97", "PASS", "M17", "L2", True, "fr и it: подсказки у BardHare и котла, скриншоты, чтение UIInteraction.cs", "На экране только значок и клавиша E, 'No translation found' нет: InteractionSO.InteractionName нигде не читается. CC-97 на экране не воспроизводится, тикет пересмотреть. Значки - заглушки 'Talking Icon'/'Cooking Icon'.", "код начнет показывать текст подсказки", jira="CC-97")
put("CC98-RT-PlantCritter", "FAIL", "M09", "L2", True, "T1 + удары F с паузой 2 с, чтение здоровья/GetHit/IsDead", "InitialHealth 0, здоровье 0 (6 врагов). Смерть с 1-го засчитанного удара: 1 из 1 полный образец; 2-й образец косвенный (объект исчез после 1-го засчитанного); 3-й не засчитан.", "исправление конфигов здоровья", jira="CC-98")
put("CC98-RT-Klipper", "FAIL", "M09", "L2", True, "то же", "InitialHealth 0. Klipper 2 из 2 и Klipper_TerraRequest 1 из 1 умерли на 1-м засчитанном ударе. Groen в пройденных локациях не найден, Gluecose пропущен.", "исправление конфигов здоровья", jira="CC-98")
put("REG-483", "FAIL", "M06", "L1", True, "диалог BardHare: 5 нажатий E, затем Space", "Upstream #483: повторился 3 из 3 (E не листает, Space листает).", "изменения ввода диалогов", jira="CC-48")
put("REG-262", "FAIL", "M07", "L1", True, "первое смещение после появления PigChef: New Game и загрузка через меню читов", "Upstream #262, порог 1 с: после New Game 14,48/15,08/14,52 с (3 из 3, совпадает с интро-заглушкой CC-85); после загрузки Town_Market 0,93/0,86/0,82 с (0 из 3).", "изменения загрузки/интро", jira="CC-50")
put("REG-416", "FAIL", "M07", "L1", True, "BeachPalm: подход с 3 м, шаг назад, W/A/S/D", "Upstream #416: залипание в Sliding 1 из 3 (в 2,43 м от центра пальмы, все клавиши 0,00 м; помог телепорт). Дополнительно 3 захода 0 из 3; на чем залип, не прочитано.", "изменения Sliding/коллайдеров", jira="CC-49")
s = json.dumps(data, ensure_ascii=False, indent=1)
if crlf:
    s = s.replace("\n", "\r\n")
open(F, "wb").write((b"\xef\xbb\xbf" if bom else b"") + s.encode("utf-8"))
chk = json.loads(open(F, "rb").read().decode("utf-8-sig"))
ids = [c["id"] for c in chk["cases"]]
print("JSON ok, cases", len(ids), "dup", len(ids) - len(set(ids)))
