from g9 import *
import json as _j
from alttester.commands.Notifications.notification_type import NotificationType
F = os.path.join(R9, "log_notif.json"); R = {}
def dump(): jdump(F, R)
RAW = []; PY = []
prestage("log"); off = log_mark(); hyg("start")
h = d._connection._notification_handler
orig = h.handle_notification


def spy(message):
    if message.get("commandName") == "logNotification":
        RAW.append({"t": now(), "envelope_keys": sorted(message.keys()), "commandName": message.get("commandName"), "data": _j.loads(message.get("data"))})
    return orig(message)


h.handle_notification = spy


def cb(r):
    PY.append({"type": r.type, "message": r.message[:400], "stack_trace": (r.stack_trace or "")[:600]})


d.add_notification_listener(NotificationType.LOG, cb)
R["stacktrace_types"] = {k: str(sm("UnityEngine.Application", "GetStackTraceLogType", args=[k])) for k in ("Error", "Warning", "Log", "Exception")}
try:
    guard.restore_window("log new game")
    print("new game", new_game(), "ready", wait_ready(45), flush=True); time.sleep(15)
    R["n_after_newgame"] = len(PY)
    autosync(False)
    print("goto", goto_loc("Town_Market"), flush=True); wait_ready(40); time.sleep(3)
    R["n_before_fall"] = len(PY)
    o = d.find_object(By.NAME, "FallCatcher_Lake", enabled=False); z = (o.worldX, o.worldY, o.worldZ); R["zone"] = z
    lg = log_mark(); guard.risky("fall")
    autosync(True); teleport("T1", z[0], z[1] + 2.0, z[2])
    for _ in range(3):
        try: key("F", 0.1)
        except Exception as e: R.setdefault("key_err", []).append(type(e).__name__)
        time.sleep(0.2)
    autosync(False)
    time.sleep(10)
    R["editor_log_exc"] = exc_summary(lg)
finally:
    autosync(False)
    d.remove_notification_listener(NotificationType.LOG)
    R["total"] = len(PY)
    import collections
    R["count_by_level"] = dict(collections.Counter(str(x["data"].get("level")) for x in RAW))
    first_ = {}
    for i, x in enumerate(RAW):
        lv = str(x["data"].get("level"))
        first_.setdefault(lv, [])
        if len(first_[lv]) < 4 and x["data"].get("message", "")[:80] not in [y["data"].get("message", "")[:80] for y in first_[lv]]:
            first_[lv].append(x)
    R["examples_by_level"] = first_
    R["data_keys"] = sorted({k for x in RAW for k in x["data"].keys()})
    R["non_log"] = [x for x in RAW if str(x["data"].get("level")) not in ("3", "Log")][:60]
    R["exc"] = exc_summary(off); dump()
    print("total", R["total"], "by level", R["count_by_level"], "keys", R["data_keys"], "newgame", R.get("n_after_newgame"), "beforefall", R.get("n_before_fall"))
    print("stacktrace types", R["stacktrace_types"])
    for lv, xs in first_.items():
        for x in xs:
            dd = x["data"]; print("LEVEL", lv, x["envelope_keys"], {k: str(v)[:250] for k, v in dd.items()})
    print("editor log", R.get("editor_log_exc", {}).get("by_type"), R["exc"]["by_type"])
