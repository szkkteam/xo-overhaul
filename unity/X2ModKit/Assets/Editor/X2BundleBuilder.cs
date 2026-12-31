// Builds one AssetBundle per mod for Xenonauts 2 (Unity 2022.3.62f2, StandaloneWindows64).
//
// In-bundle asset paths MUST be "Assets/Assets/xenonauts/<type>/<screen>/..." for every mod [V code, 7.29]:
//   AssetDescriptorResolver.InternalResolve builds bundleAssetPath = Combine(GetRelativeContentPackDirectory(
//   CoreContentPackPath), "<type>/<screen>/<rest>") = "Assets/Assets/xenonauts/..." for ALL packs, and
//   ContentPackState.IndexLoadedBundle indexes bundle.GetAllAssetNames() (full lowercase project paths) of every
//   file in <mod>/assetbundle/windows/ (any bundle name; FindBundleForAsset finds it). So keep -x2PackRoot xenonauts.
//   Template ref GC-::-item/weapon/human_x.prefab → assets/assets/xenonauts/prefab/groundcombat/item/weapon/human_x.prefab.
//
// Content layout inside this project: Assets/Assets/xenonauts/<type>/<screen>/... (mirrors the game).
// Several mods can live there at once: pass -x2Include <regex> (matched against the asset path, case-insensitive)
// to pick this mod's explicit assets; dependencies (materials, textures, meshes) are pulled in automatically.
//
// Batchmode (from repo root):
//   "<Unity 2022.3.62f2>/Editor/Unity.exe" -batchmode -nographics -quit -projectPath unity/X2ModKit \
//       -executeMethod X2BundleBuilder.Build -x2Mod <mod> [-x2Include <regex>] [-x2Out <dir>] \
//       -logFile unity/X2ModKit/Logs/build_<mod>.log
//   → mods/<mod>/assetbundle/windows/<mod>_assets  (+ .manifest sidecar: skipped by the game, read by x2.py validate)
// Menu: X2 → Build bundle for mod… (reads ProjectSettings/x2mod.txt).
using System;
using System.IO;
using System.Linq;
using System.Text.RegularExpressions;
using UnityEditor;
using UnityEngine;

public static class X2BundleBuilder
{
    static string Arg(string name, string fallback)
    {
        var args = Environment.GetCommandLineArgs();
        var i = Array.IndexOf(args, name);
        return i >= 0 && i + 1 < args.Length ? args[i + 1] : fallback;
    }

    public static void Build()
    {
        var mod = Arg("-x2Mod", null) ?? throw new ArgumentException("-x2Mod <mod> required");
        var packRoot = Arg("-x2PackRoot", "xenonauts");
        var outDir = Path.GetFullPath(Arg("-x2Out", Path.Combine("..", "..", "mods", mod, "assetbundle", "windows")));
        BuildFor(mod, packRoot, outDir, Arg("-x2Include", null));
    }

    [MenuItem("X2/Build bundle for mod (reads ProjectSettings/x2mod.txt)")]
    public static void BuildMenu()
    {
        var cfg = Path.Combine("ProjectSettings", "x2mod.txt");
        var mod = File.Exists(cfg) ? File.ReadAllText(cfg).Trim() : "scratch";
        BuildFor(mod, "xenonauts", Path.GetFullPath(Path.Combine("..", "..", "mods", mod, "assetbundle", "windows")));
    }

    static void BuildFor(string mod, string packRoot, string outDir, string include = null)
    {
        var root = $"Assets/Assets/{packRoot}";
        if (!AssetDatabase.IsValidFolder(root)) throw new Exception($"{root} does not exist");
        var assets = AssetDatabase.FindAssets("", new[] { root })
            .Select(AssetDatabase.GUIDToAssetPath)
            .Where(p => !AssetDatabase.IsValidFolder(p) && !p.EndsWith(".cs"))
            .Where(p => include == null || Regex.IsMatch(p, include, RegexOptions.IgnoreCase))
            .Distinct().OrderBy(p => p).ToArray();
        if (assets.Length == 0) throw new Exception($"no assets under {root} (include={include})");

        var tmp = Path.Combine("Build", mod);
        Directory.CreateDirectory(tmp);
        var build = new AssetBundleBuild { assetBundleName = $"{mod}_assets", assetNames = assets };
        var manifest = BuildPipeline.BuildAssetBundles(tmp, new[] { build },
            BuildAssetBundleOptions.ChunkBasedCompression | BuildAssetBundleOptions.StrictMode,
            BuildTarget.StandaloneWindows64);
        if (manifest == null) throw new Exception("BuildAssetBundles failed");

        Directory.CreateDirectory(outDir);
        File.Copy(Path.Combine(tmp, build.assetBundleName), Path.Combine(outDir, build.assetBundleName), true);
        // Unity's .manifest sidecar ("Assets:" list) — the game's scanner skips *.manifest; x2.py validate reads it
        // to resolve template refs against this mod's bundle (same format as the core bundles' sidecars).
        File.Copy(Path.Combine(tmp, build.assetBundleName + ".manifest"), Path.Combine(outDir, build.assetBundleName + ".manifest"), true);
        Debug.Log($"[X2BundleBuilder] {mod}: {assets.Length} assets → {Path.Combine(outDir, build.assetBundleName)}\n  " +
                  string.Join("\n  ", assets));
    }
}
