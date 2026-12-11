// Copy to C:\Games\BossRoom\Assets\Editor\. Run:
// Unity.exe -batchmode -quit -projectPath C:/Games/BossRoom -executeMethod BossRoomBuild.Build -altAppName BossHost -outDir C:/Games/BossRoom_build/host
using System;
using System.Linq;
using AltTester.AltTesterSDK.Driver;
using AltTester.AltTesterUnitySDK.Editor;
using UnityEditor;
using UnityEditor.Build.Reporting;
using UnityEngine;

public static class BossRoomBuild
{
    static string Arg(string name)
    {
        var a = Environment.GetCommandLineArgs();
        var i = Array.IndexOf(a, name);
        if (i < 0 || i + 1 >= a.Length) throw new ArgumentException("missing " + name);
        return a[i + 1];
    }

    public static void Build()
    {
        var appName = Arg("-altAppName");
        var outDir = Arg("-outDir");

        // Two copies on one desktop: windowed, and keep running without focus.
        // AltTester keeps the app name in PlayerPrefs, which two copies of one product share.
        PlayerSettings.productName = appName;
        PlayerSettings.runInBackground = true;
        PlayerSettings.fullScreenMode = FullScreenMode.Windowed;
        PlayerSettings.defaultScreenWidth = 1280;
        PlayerSettings.defaultScreenHeight = 720;

        var scenes = EditorBuildSettings.scenes.Where(s => s.enabled).Select(s => s.path).ToArray();
        AltBuilder.CreateJsonFileForInputMappingOfAxis();
        AltBuilder.InsertAltInScene(scenes[0], new AltInstrumentationSettings { AppName = appName, ResetConnectionData = true });

        var report = BuildPipeline.BuildPlayer(new BuildPlayerOptions
        {
            scenes = scenes,
            locationPathName = outDir + "/BossRoom.exe",
            target = BuildTarget.StandaloneWindows64,
            targetGroup = BuildTargetGroup.Standalone,
            options = BuildOptions.Development,
            extraScriptingDefines = new[] { "ALTTESTER" }
        });
        var s2 = report.summary;
        Debug.Log("BRBUILD app=" + appName + " result=" + s2.result + " errors=" + s2.totalErrors + " time=" + s2.totalTime);
        EditorApplication.Exit(s2.result == BuildResult.Succeeded ? 0 : 1);
    }
}
