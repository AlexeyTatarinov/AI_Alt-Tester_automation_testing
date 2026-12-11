from g9 import *
F = os.path.join(R9, "memory.json")
R = {"note": "редактор Unity; байты", "series": {}}
def dump(): jdump(F, R)
P = "UnityEngine.Profiling.Profiler"; TX = "UnityEngine.Texture"; US = "UnityEditor.UnityStats"; ED = "UnityEditor.CoreModule"
prestage("memory")
off = log_mark(); START = time.time()
hyg("start")


def probe(label, full=False):
    s = {"label": label, "t": now(), "scenes": locs() or scenes()}
    for k, m in (("total_alloc", "GetTotalAllocatedMemoryLong"), ("total_reserved", "GetTotalReservedMemoryLong"), ("mono_used", "GetMonoUsedSizeLong"),
                 ("mono_heap", "GetMonoHeapSizeLong"), ("gfx", "GetAllocatedMemoryForGraphicsDriver"), ("temp_alloc", "GetTempAllocatorSize")):
        s[k] = sm(P, m)
    s["tex_mem"] = sg(TX, "currentTextureMemory"); s["tex_nonstream_n"] = sg(TX, "nonStreamingTextureCount")
    s["rt_n"] = sg(US, "renderTextureCount", ED); s["rt_bytes"] = sg(US, "renderTextureBytes", ED)
    for k, c in (("AudioSource", "AudioSource"), ("SoundEmitter", "SoundEmitter"), ("ParticleSystem", "ParticleSystem"), ("Canvas", "Canvas")):
        s["n_" + k] = len(d.find_objects(By.COMPONENT, c, enabled=False))
    if full:
        s["n_GameObject"] = len(d.get_all_elements(enabled=False))
    s["editor_log"] = os.path.getsize(EDLOG); s["exc"] = exc_summary(off)["total"]
    print(json.dumps({k: (round(v / 1048576, 1) if k in ("total_alloc", "total_reserved", "mono_used", "mono_heap", "gfx", "temp_alloc", "tex_mem", "rt_bytes", "editor_log") and isinstance(v, int) else v) for k, v in s.items()}, ensure_ascii=False), flush=True)
    return s


def cleanup(S):
    S["before_cleanup"] = probe("до очистки", full=True)
    S["gc_call"] = str(sm("System.GC", "Collect", "mscorlib"))[:200]
    S["unload_call"] = str(sm("UnityEngine.Resources", "UnloadUnusedAssets"))[:200]
    time.sleep(15)
    S["after_cleanup"] = probe("после GC+Unload", full=True)
    print("gc:", S["gc_call"], "| unload:", S["unload_call"], flush=True)
    dump()


def travel_series(key_, a, b):
    S = R["series"][key_] = {"cycles": []}
    if a not in locs():
        ok, n = goto_loc(a); assert ok, "не дошли до " + a
    wait_ready(40); time.sleep(3)
    S["base"] = probe(key_ + " база", full=True); dump()
    for i in range(1, 11):
        c = {"cycle": i, "attempts": []}
        for name in (b, a):
            ok, n = goto_loc(name); c["attempts"].append(n); assert ok, "переход не удался " + name
            time.sleep(2)
        wait_ready(40); time.sleep(1)
        c.update(probe("%s цикл %d" % (key_, i))); S["cycles"].append(c); dump()
    cleanup(S)


try:
    R["initial"] = probe("MainMenu до New Game", full=True)
    guard.restore_window("new game")
    print("new game", new_game(), "ready", wait_ready(45), flush=True); time.sleep(3)
    travel_series("beach_hill", "Beach", "Field_Hill"); hyg("tick1")
    travel_series("market_upper", "Town_Market", "Town_Upper"); hyg("tick2")
    S = R["series"]["menu"] = {"cycles": []}
    S["base"] = probe("меню база", full=True)
    for i in range(1, 6):
        if cheat_open():
            key("C", 0.1); time.sleep(1)
        c = {"cycle": i, "to_menu_s": to_menu()}
        time.sleep(2); c["in_menu"] = probe("меню %d: MainMenu" % i)
        guard.restore_window("menu")
        c["new_game_s"] = new_game(); assert c["new_game_s"] is not None, "New Game не загрузился"
        wait_ready(45); time.sleep(2)
        c.update(probe("меню %d: после New Game" % i)); S["cycles"].append(c); dump()
    cleanup(S); hyg("tick3")
    S = R["series"]["idle"] = {"cycles": []}
    time.sleep(10)
    S["base"] = probe("простой 0", full=True); t0 = time.time()
    for i in range(1, 11):
        time.sleep(max(0, t0 + 30 * i - time.time()))
        S["cycles"].append(probe("простой %d c" % (30 * i))); dump()
    cleanup(S)
except Exception as e:
    R["error"] = "%s: %s" % (type(e).__name__, str(e)[:300]); print("ERR", R["error"], flush=True)
R["exceptions"] = exc_summary(off); R["seconds"] = round(time.time() - START); dump()
print("done", R["exceptions"]["by_type"], R["seconds"])
