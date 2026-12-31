using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using Artitas;
using Artitas.Core.Utils;
using Common.Boards;
using Common.Taxonomies;
using Newtonsoft.Json.Linq;
using UnityEngine;
using Xenonauts.Common.Components.Item;
using Xenonauts.Common.Systems;

namespace XoInventory
{
    // One rectangle of usable cells inside a board (vest, pouch, pack).
    internal sealed class Block
    {
        public string Id, Kind, Label;
        public int X, Y, W, H;
    }

    // A layout resolved against one concrete board size: cell index (j*width+i) -> block index or -1 (disabled).
    internal sealed class BoardMask
    {
        public string LayoutId, LayoutLabel, BoardKind, ArmourKey;
        public int Width, Depth, UsedRows, EnabledCells;
        public int[] Cell;
        public Block[] Blocks;
        public int Version;

        public int BlockAt(int i, int j)
        {
            if (i < 0 || j < 0 || i >= Width || j >= Depth) return -1;
            return Cell[j * Width + i];
        }

        public string Describe() =>
            $"layout {LayoutId} on {BoardKind} {Width}x{Depth}: {Blocks.Length} blocks [{string.Join(", ", Blocks.Select(b => $"{b.Id} {b.Kind} {b.W}x{b.H}@{b.X},{b.Y}"))}], {EnabledCells} cells, rows used {UsedRows}/{Depth}";
    }

    internal sealed class LayoutDef
    {
        public string Id, Label;
        public Dictionary<string, List<Block>> Boards = new Dictionary<string, List<Block>>(StringComparer.OrdinalIgnoreCase);
    }

    internal sealed class UiConfig
    {
        public bool FitToScreen = true, HideEmptyTrailingRows = true, ShowLabels = true;
        public float MinScale = 0.55f, ArmorySpacing = -1f, BlockBorderWidth = 2f;
        public Color Disabled = new Color(0.03f, 0.03f, 0.03f, 0.85f), DisabledOutline = new Color(0.2f, 0.2f, 0.2f, 0.25f);
        public Color Label = new Color(1f, 1f, 1f, 0.45f);
        public Dictionary<string, Color> Fill = new Dictionary<string, Color>(StringComparer.OrdinalIgnoreCase);
        public Dictionary<string, Color> Outline = new Dictionary<string, Color>(StringComparer.OrdinalIgnoreCase);
    }

    internal sealed class LayoutConfig
    {
        public Dictionary<string, LayoutDef> Layouts = new Dictionary<string, LayoutDef>(StringComparer.OrdinalIgnoreCase);
        public List<KeyValuePair<string, string>> Rules = new List<KeyValuePair<string, string>>(); // pattern -> layout id, ordered
        public Dictionary<string, string> BoardTitles = new Dictionary<string, string>(StringComparer.OrdinalIgnoreCase);
        public string NoArmour = "", Fallback = "";
        public UiConfig Ui = new UiConfig();
    }

    // Loads kit_layouts.json (next to the DLL), re-reads it when the file changes, resolves masks per slot.
    internal static class Layouts
    {
        public const string KIT = "kit", BACKPACK = "backpack";
        private static readonly object Gate = new object();
        private static string _file;
        private static DateTime _stamp;
        private static int _nextCheckTick;
        private static LayoutConfig _cfg = new LayoutConfig();
        public static int Version { get; private set; }

        private static readonly Dictionary<string, BoardMask> MaskCache = new Dictionary<string, BoardMask>();
        private static readonly Dictionary<IReference<Template>, string> KeyCache = new Dictionary<IReference<Template>, string>();
        private static readonly HashSet<string> SeenKeys = new HashSet<string>();

        public static LayoutConfig Config { get { MaybeReload(); return _cfg; } }

        public static void Init(string modPath)
        {
            _file = Path.Combine(modPath, "assembly", "common", "kit_layouts.json");
            Load();
        }

        private static void MaybeReload()
        {
            if (_file == null) return;
            int now = Environment.TickCount;
            if (now - _nextCheckTick < 0) return;
            _nextCheckTick = now + 2000;
            try
            {
                var t = File.GetLastWriteTimeUtc(_file);
                if (t != _stamp) { Plugin.Log.Warn("[xo] inventory: kit_layouts.json changed, reloading"); Load(); }
            }
            catch (Exception e) { Plugin.WarnOnce("reload", e); }
        }

        private static void Load()
        {
            lock (Gate)
            {
                try
                {
                    _stamp = File.GetLastWriteTimeUtc(_file);
                    var root = JObject.Parse(File.ReadAllText(_file));
                    var cfg = new LayoutConfig();
                    if (root["boards"] is JObject boards)
                        foreach (var p in boards.Properties())
                            cfg.BoardTitles[p.Name] = (string)p.Value["title"] ?? p.Name;
                    if (root["layouts"] is JObject layouts)
                        foreach (var p in layouts.Properties())
                        {
                            var def = new LayoutDef { Id = p.Name, Label = (string)p.Value["label"] ?? p.Name };
                            foreach (var bp in ((JObject)p.Value).Properties())
                            {
                                if (!(bp.Value is JArray arr)) continue;
                                var list = new List<Block>();
                                foreach (var b in arr)
                                    list.Add(new Block
                                    {
                                        Id = (string)b["id"] ?? "block" + list.Count,
                                        Kind = (string)b["kind"] ?? "pouch",
                                        Label = (string)b["label"] ?? "",
                                        X = (int?)b["x"] ?? 0, Y = (int?)b["y"] ?? 0,
                                        W = Math.Max(1, (int?)b["w"] ?? 1), H = Math.Max(1, (int?)b["h"] ?? 1),
                                    });
                                def.Boards[bp.Name] = list;
                            }
                            cfg.Layouts[def.Id] = def;
                        }
                    if (root["armour"] is JArray rules)
                        foreach (var r in rules)
                        {
                            string layout = (string)r["layout"] ?? "";
                            foreach (var m in (r["match"] as JArray) ?? new JArray())
                                cfg.Rules.Add(new KeyValuePair<string, string>(Norm((string)m), layout));
                        }
                    cfg.NoArmour = (string)root["noArmour"] ?? "";
                    cfg.Fallback = (string)root["fallback"] ?? "";
                    if (root["ui"] is JObject ui)
                    {
                        var u = cfg.Ui;
                        u.FitToScreen = (bool?)ui["fitToScreen"] ?? true;
                        u.HideEmptyTrailingRows = (bool?)ui["hideEmptyTrailingRows"] ?? true;
                        u.ShowLabels = (bool?)ui["showLabels"] ?? true;
                        u.MinScale = (float?)ui["minScale"] ?? 0.55f;
                        u.ArmorySpacing = (float?)ui["armorySpacing"] ?? -1f;
                        u.BlockBorderWidth = (float?)ui["blockBorderWidth"] ?? 2f;
                        if (ui["colors"] is JObject c)
                            foreach (var p in c.Properties())
                            {
                                if (!(p.Value is JArray a) || a.Count < 3) continue;
                                var col = new Color((float)a[0], (float)a[1], (float)a[2], a.Count > 3 ? (float)a[3] : 1f);
                                switch (p.Name)
                                {
                                    case "disabled": u.Disabled = col; break;
                                    case "disabledOutline": u.DisabledOutline = col; break;
                                    case "label": u.Label = col; break;
                                    default:
                                        if (p.Name.EndsWith("Outline")) u.Outline[p.Name.Substring(0, p.Name.Length - 7)] = col;
                                        else u.Fill[p.Name] = col;
                                        break;
                                }
                            }
                    }
                    _cfg = cfg;
                    MaskCache.Clear();
                    KeyCache.Clear();
                    Version++;
                    Plugin.Log.Warn($"[xo] inventory: layouts loaded from {_file}: {cfg.Layouts.Count} layouts ({string.Join(", ", cfg.Layouts.Keys)}), {cfg.Rules.Count} armour patterns, noArmour='{cfg.NoArmour}', fallback='{cfg.Fallback}'");
                }
                catch (Exception e)
                {
                    Plugin.Log.Error("[xo] inventory: could not read " + _file + " — masks off (vanilla grids): " + e.Message);
                    _cfg = new LayoutConfig();
                    MaskCache.Clear();
                    Version++;
                }
            }
        }

        public static string Norm(string p)
        {
            if (string.IsNullOrEmpty(p)) return "";
            p = p.Replace('\\', '/').Trim().ToLowerInvariant();
            if (p.EndsWith(".json")) p = p.Substring(0, p.Length - 5);
            int t = p.IndexOf("template/", StringComparison.Ordinal);
            if (t >= 0) p = p.Substring(t + 9);
            if (p.StartsWith("groundcombat/")) p = p.Substring(13);
            else if (p.StartsWith("strategy/")) p = p.Substring(9);
            int sc = p.IndexOf("-::-", StringComparison.Ordinal);
            if (sc >= 0) p = p.Substring(sc + 4);
            return p;
        }

        public static string BoardKind(Entity slot)
        {
            if (slot == null || !slot.HasInventorySlotType()) return null;
            var t = slot.InventorySlotType();
            if (t.Is(CombatantSlots.Belt())) return KIT;
            if (t.Is(CombatantSlots.Backpack())) return BACKPACK;
            return null;
        }

        public static Entity OwnerOf(Entity slot)
        {
            if (slot == null || !slot.HasInventorySlotOwner()) return null;
            Entity owner = slot.InventorySlotOwner();
            return owner;
        }

        public static Entity ArmourOf(Entity owner)
        {
            if (owner == null) return null;
            return owner.GetInventoryOfSlot(CombatantSlots.Armour()).FirstOrDefault();
        }

        public static string ArmourKey(Entity armour)
        {
            if (armour == null) return null;
            var r = ItemRequestSystem.Util.GetItemReference(armour);
            if (r == null) return "";
            lock (Gate)
            {
                if (KeyCache.TryGetValue(r, out var k)) return k;
                string raw = null;
                try { raw = r.GetAssetDescriptor()?.GetRelativePath(); } catch (Exception e) { Plugin.WarnOnce("armourkey", e); }
                k = Norm(raw ?? "");
                KeyCache[r] = k;
                if (SeenKeys.Add(k)) Plugin.Log.Warn($"[xo] inventory: armour seen: '{raw}' -> key '{k}' -> layout '{ResolveLayoutId(k)}'");
                return k;
            }
        }

        public static string ResolveLayoutId(string key)
        {
            var cfg = _cfg;
            if (key == null) return cfg.NoArmour;
            foreach (var r in cfg.Rules)
            {
                string p = r.Key;
                if (p.Length == 0) continue;
                if (key == p || key.EndsWith("/" + p) || (p.EndsWith("/") && (key.StartsWith(p) || key.Contains("/" + p))))
                    return r.Value;
            }
            return cfg.Fallback;
        }

        // Main entry: the mask that applies to this Belt/Backpack slot right now, or null (= vanilla board).
        public static BoardMask GetMask(Entity slot)
        {
            string kind = BoardKind(slot);
            if (kind == null || !slot.HasBoard()) return null;
            var cfg = Config;
            Entity armour = ArmourOf(OwnerOf(slot));
            string key = ArmourKey(armour);
            string layoutId = armour == null ? cfg.NoArmour : ResolveLayoutId(key);
            if (string.IsNullOrEmpty(layoutId) || !cfg.Layouts.TryGetValue(layoutId, out var def)) return null;
            if (!def.Boards.TryGetValue(kind, out var blocks)) return null; // layout leaves this board vanilla
            var bp = slot.Board().value.BoardParam;
            string ck = layoutId + "|" + kind + "|" + bp.width + "x" + bp.depth;
            lock (Gate)
            {
                if (MaskCache.TryGetValue(ck, out var m)) { m.ArmourKey = key; return m; }
                m = Build(def, kind, blocks, bp.width, bp.depth);
                m.ArmourKey = key;
                MaskCache[ck] = m;
                return m;
            }
        }

        private static BoardMask Build(LayoutDef def, string kind, List<Block> blocks, int w, int d)
        {
            var m = new BoardMask { LayoutId = def.Id, LayoutLabel = def.Label, BoardKind = kind, Width = w, Depth = d, Cell = new int[w * d], Version = Version };
            for (int c = 0; c < m.Cell.Length; c++) m.Cell[c] = -1;
            var kept = new List<Block>();
            foreach (var b in blocks)
            {
                int idx = kept.Count;
                bool any = false;
                for (int j = b.Y; j < b.Y + b.H; j++)
                    for (int i = b.X; i < b.X + b.W; i++)
                    {
                        if (i < 0 || j < 0 || i >= w || j >= d) { Plugin.WarnOnceMsg($"clip:{def.Id}:{kind}:{b.Id}", $"[xo] inventory: layout {def.Id}/{kind}: block {b.Id} sticks out of the {w}x{d} board — clipped"); continue; }
                        if (m.Cell[j * w + i] >= 0) { Plugin.WarnOnceMsg($"ovl:{def.Id}:{kind}:{b.Id}", $"[xo] inventory: layout {def.Id}/{kind}: block {b.Id} overlaps another block — first one wins"); continue; }
                        m.Cell[j * w + i] = idx;
                        any = true;
                        m.EnabledCells++;
                        m.UsedRows = Math.Max(m.UsedRows, j + 1);
                    }
                if (any) kept.Add(b);
            }
            m.Blocks = kept.ToArray();
            return m;
        }

        // 0 = fits one block, 1 = touches a disabled cell / off board, 2 = spans two blocks.
        public static int Check(BoardMask m, IEnumerable<Address> footprint)
        {
            int block = int.MinValue;
            foreach (var a in footprint)
            {
                if (a.floor != 0) return 1;
                int b = m.BlockAt(a.i, a.j);
                if (b < 0) return 1;
                if (block == int.MinValue) block = b;
                else if (b != block) return 2;
            }
            return 0;
        }
    }
}
