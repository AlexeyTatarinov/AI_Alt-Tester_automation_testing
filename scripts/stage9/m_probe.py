from g9 import *
prestage("m_probe")
P = "UnityEngine.Profiling.Profiler"
for m in ("GetTotalAllocatedMemoryLong", "GetTotalReservedMemoryLong", "GetTotalUnusedReservedMemoryLong", "GetMonoUsedSizeLong", "GetMonoHeapSizeLong", "GetAllocatedMemoryForGraphicsDriver", "GetTempAllocatorSize"):
    print(m, sm(P, m))
for c, p, a in (("UnityEngine.Texture", "currentTextureMemory", CORE), ("UnityEngine.Texture", "totalTextureMemory", CORE), ("UnityEngine.Texture", "nonStreamingTextureCount", CORE),
                ("UnityEngine.Texture", "nonStreamingTextureMemory", CORE),
                ("UnityEditor.UnityStats", "renderTextureCount", "UnityEditor.CoreModule"), ("UnityEditor.UnityStats", "renderTextureBytes", "UnityEditor.CoreModule"),
                ("UnityEditor.UnityStats", "usedTextureMemorySize", "UnityEditor.CoreModule"), ("UnityEditor.UnityStats", "usedTextureCount", "UnityEditor.CoreModule"),
                (P, "usedHeapSizeLong", CORE)):
    print(c, p, sg(c, p, a))
for comp in ("UnityEngine.AudioSource", "AudioSource", "SoundEmitter", "UnityEngine.ParticleSystem", "ParticleSystem", "UnityEngine.Canvas", "Canvas"):
    t = time.time()
    try:
        print(comp, len(d.find_objects(By.COMPONENT, comp, enabled=False)), round(time.time() - t, 2))
    except Exception as e:
        print(comp, "ERR", e)
t = time.time(); n = len(d.get_all_elements(enabled=False)); print("all_elements", n, round(time.time() - t, 2))
print(scenes())
