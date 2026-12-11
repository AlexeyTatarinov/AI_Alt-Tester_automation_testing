using System.Linq;
using AltTester.AltTesterSDK.Driver;
using AltTester.AltTesterUnitySDK.Editor;
using UnityEditor;
using UnityEditor.AddressableAssets.Settings;
using UnityEditor.Build;
using UnityEditor.Build.Reporting;
using UnityEngine;

public static class ChopChopBuild
{
    public static void Build()
    {
        PlayerSettings.SetScriptingBackend(NamedBuildTarget.Standalone, ScriptingImplementation.Mono2x);
        AddressableAssetSettings.BuildPlayerContent(out var content);
        Debug.Log("CCBUILD addressables error='" + content.Error + "' seconds=" + content.Duration);
        if (!string.IsNullOrEmpty(content.Error)) EditorApplication.Exit(2);

        var scenes = EditorBuildSettings.scenes.Where(s => s.enabled).Select(s => s.path).ToArray();
        AltBuilder.CreateJsonFileForInputMappingOfAxis();
        AltBuilder.InsertAltInScene(scenes[0], new AltInstrumentationSettings());

        var report = BuildPipeline.BuildPlayer(new BuildPlayerOptions
        {
            scenes = scenes,
            locationPathName = "C:/Games/ChopChop_build/ChopChop.exe",
            target = BuildTarget.StandaloneWindows64,
            targetGroup = BuildTargetGroup.Standalone,
            options = BuildOptions.Development,
            extraScriptingDefines = new[] { "ALTTESTER" }
        });
        var s2 = report.summary;
        Debug.Log("CCBUILD result=" + s2.result + " errors=" + s2.totalErrors + " time=" + s2.totalTime + " size=" + s2.totalSize);
        EditorApplication.Exit(s2.result == BuildResult.Succeeded ? 0 : 1);
    }
}
