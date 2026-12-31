// "harridan" console command (hooked into xo_devtools' F10 console) - TEST ONLY.
// Spawn = ReinforcementsSystem.SpawnCombatant re-done with our own spawn allotment, so the units land on chosen free
// tiles a few tiles from the selected soldier instead of inside a map spawn zone:
//   CombatantProducer(psyon/default/officer) -> strategy combatant + Name "harridan"
//   -> CreateCombatantBasedOnBodyIdentifierFileTemplate (CombatantTemplateKey species/group/rank/name resolves
//      GC actor/combatant/psyon/default/officer/harridan.json = our "Harridan (XO test)" template, Parent = vanilla officer)
//   -> GroundCombatInitialization.SpawnActorsForPlayer(ALIEN, allotment{region = nearest alien spawn region, options = our tiles})
//   -> TU, AutoEquip, SwitchedItemReport (= vanilla reinforcement steps) -> shown + made visible to the Xenonauts.
using System;
using System.Collections.Generic;
using System.Globalization;
using System.Linq;
using Artitas;
using Artitas.Core.Utils;
using Artitas.Utils;
using Common;
using Common.Boards;
using Common.Boards.System;
using Common.Components;
using Common.Content;
using Common.Content.DataStructures;
using Common.Mechanics.Factions;
using Common.Screens;
using HarmonyLib;
using UnityEngine;
using Xenonauts;
using Xenonauts.Common.Components;
using Xenonauts.Common.Systems;
using Xenonauts.GroundCombat;
using Xenonauts.GroundCombat.Boards.Natures;
using Xenonauts.GroundCombat.Components;
using Xenonauts.GroundCombat.Components.Groups;
using Xenonauts.GroundCombat.Events;
using Xenonauts.GroundCombat.Scripts;
using Xenonauts.GroundCombat.Systems;
using Xenonauts.Strategy.Data;
using CombatRank = Xenonauts.Common.Components.Combatant.Rank;

namespace XoHarridanTest
{
    internal static class HarridanCommands
    {
        private const string HELP =
@"harridan [n=2] [near|far] [passive]   spawn n Harridans (Psyon officer + Harridan model, plasma rifle) as ALIENS on free tiles
                                       near = 3-5 tiles, far = 7-10 tiles from the selected soldier; passive = they skip their
                                       turns and never reaction-fire (watch idle; shoot them for hit/death)
harridan walk        every live Harridan walks/runs to a free tile 3-6 tiles away now (free move, works while passive)
harridan passive on|off   switch passive for all Harridans (off = normal AI: they move, aim, shoot; use 'god on' first)
harridan size <s>    actor scale (default 1.30 = 1.70 m; 1 = Psyon size 1.31 m) - weapons keep vanilla size
harridan list        Harridans in this mission and whether the model swap is active
TEST ONLY - runtime mesh swap on a vanilla Psyon officer. Log lines: [xo_harridan] (python tools/x2.py log)";

        private static void Out(string msg)
        {
            DevConsoleHook.Print(msg);
            HarridanLifecycle.W(msg.Replace("\n", " | "));
        }

        public static void Run(string line)
        {
            HarridanLifecycle.W("> " + line);
            try
            {
                string[] a = line.Split(new[] { ' ' }, StringSplitOptions.RemoveEmptyEntries).Skip(1).Select(x => x.ToLowerInvariant()).ToArray();
                if (a.Length > 0 && (a[0] == "help" || a[0] == "?")) { DevConsoleHook.Print(HELP); return; }
                World w = GcWorld();
                if (w == null) { Out("harridan: works in ground combat only (start or load a tactical mission)"); return; }
                string sub = a.Length > 0 ? a[0] : "";
                switch (sub)
                {
                    case "walk": Walk(w); return;
                    case "list": List(); return;
                    case "size":
                        if (a.Length > 1 && float.TryParse(a[1], NumberStyles.Float, CultureInfo.InvariantCulture, out float s) && s > 0.3f && s < 3f)
                        { HarridanSkin.Scale = s; Out("harridan size: actor scale x" + s + " (height " + (1.31f * s).ToString("0.00", CultureInfo.InvariantCulture) + " m)"); }
                        else Out("harridan size <0.3..3>, current x" + HarridanSkin.Scale);
                        return;
                    case "passive":
                        bool on = a.Length < 2 || a[1] != "off";
                        HarridanState.Passive.Clear();
                        if (on) foreach (Entity e in Live()) HarridanState.Passive.Add(e);
                        Out("harridan passive " + (on ? "ON for " + HarridanState.Passive.Count : "OFF (normal AI next alien turn)"));
                        return;
                }
                int n = a.Length > 0 && int.TryParse(a[0], out int v) ? Mathf.Clamp(v, 1, 8) : 2;
                Spawn(w, n, a.Contains("far"), a.Contains("passive"));
            }
            catch (Exception ex) { Out("harridan failed: " + ex.GetType().Name + ": " + ex.Message); HarridanLifecycle.W(ex.ToString()); }
        }

        private static World GcWorld()
        {
            IGameMain gm = GlobalGameMain.Instance;
            if (gm == null) return null;
            Optional<World> w = gm.CurrentWorld.IfNone(() => gm.LastKnownWorld); // CurrentWorld is unset outside screen updates (lesson)
            if (!w.IsSet || w.Value == null) return null;
            return w.Value.HasSystem<DamageSystem>() ? w.Value : null;
        }

        private static IEnumerable<Entity> Live()
        {
            return HarridanState.Spawned.Where(e => { try { return e.HasLifeStatus() && e.LifeStatus().IsConscious(); } catch { return false; } }).ToList();
        }

        private static void List()
        {
            if (HarridanState.Spawned.Count == 0) { Out("harridan list: none spawned in this mission"); return; }
            foreach (Entity e in HarridanState.Spawned)
            {
                string s;
                try
                {
                    GameObject go = e.HasGameObject() ? e.GameObject().value : null;
                    s = e + " name='" + (e.HasName() ? e.Name().value : "?") + "' alive=" + (e.HasLifeStatus() && e.LifeStatus().IsConscious())
                        + " swapped=" + (go != null && go.GetComponent<HarridanView>() != null) + " passive=" + HarridanState.Passive.Contains(e)
                        + (e.HasAddress() ? " at " + e.Address().value : "");
                }
                catch (Exception ex) { s = e + " (" + ex.Message + ")"; }
                Out("  " + s);
            }
        }

        // ------------------------------------------------------------------ tiles

        private static Board GetBoard(World w)
        {
            ReinforcementsSystem rs = w.GetSystem<ReinforcementsSystem>();
            return rs != null ? AccessTools.FieldRefAccess<ReinforcementsSystem, Board>("_board")(rs) : null;
        }

        private static bool Free(Board b, Address a, HashSet<Address> taken)
        {
            try
            {
                if (a.addressType != AddressType.Centre || taken.Contains(a)) return false;
                if (!GCFallingSystem.IsWalkableFloor(b, a)) return false;
                if (b.IsAnySet(a, Pathing.BlockingIfNotCrushable)) return false;
                foreach (Entity e in b.GetSlot(a).GetEntities()) if (e.IsMemberOfCombatants()) return false;
                return true;
            }
            catch { return false; }
        }

        private static List<Address> PickTiles(Board b, Address at, int n, int rMin, int rMax, HashSet<Address> taken)
        {
            var rng = new System.Random();
            List<Address> cand = at.ConstructTileFilledCircleInt(rMax)
                .Where(a => a.floor == at.floor)
                .Where(a => { float d = a.EuclidTileDistanceTo(at); return d >= rMin && d <= rMax; })
                .Where(a => Free(b, a, taken))
                .OrderBy(a => a.EuclidTileDistanceTo(at) + (float)rng.NextDouble() * 1.5f).ToList();
            var pick = new List<Address>();
            foreach (Address a in cand)
            {
                if (pick.Count >= n) break;
                if (pick.Any(p => p.EuclidTileDistanceTo(a) < 1.9f)) continue; // keep them apart so each model is readable
                pick.Add(a);
            }
            if (pick.Count < n) foreach (Address a in cand) { if (pick.Count >= n) break; if (!pick.Contains(a)) pick.Add(a); }
            return pick;
        }

        private static Entity Anchor(World w)
        {
            Entity xeno = w.GetPlayer(XenonautsConstants.Players.XENONAUT);
            Entity anchor = null;
            try
            {
                Entity active = w.FindTagged<ActivePlayerTag>();
                if (active != null && active.HasSelectedCombatant()) anchor = active.SelectedCombatant();
                if ((anchor == null || !anchor.HasAddress()) && xeno.HasSelectedCombatant()) anchor = xeno.SelectedCombatant();
            }
            catch { }
            if (anchor == null || !anchor.HasAddress())
                anchor = (xeno.Controlling() ?? Enumerable.Empty<Entity>()).FirstOrDefault(e => e.HasAddress() && e.HasLifeStatus() && e.LifeStatus().IsConscious());
            return anchor;
        }

        // ------------------------------------------------------------------ spawn

        private static void Spawn(World w, int n, bool far, bool passive)
        {
            Board board = GetBoard(w) ?? throw new Exception("no board (ReinforcementsSystem._board)");
            Entity anchor = Anchor(w) ?? throw new Exception("no Xenonaut on the map to spawn next to");
            Address at = anchor.Address().value;
            List<Address> tiles = PickTiles(board, at, n, far ? 7 : 3, far ? 10 : 5, new HashSet<Address>());
            if (tiles.Count == 0) { Out("harridan: no free tile " + (far ? "7-10" : "3-5") + " tiles from " + anchor + " - try 'far'/'near' or select another soldier"); return; }

            List<Entity> regions = w.FindGroup<SpawnPointsGroup>().Where(r => r.HasFootprint() && r.HasSpawnPoint()).ToList();
            List<Entity> alien = regions.Where(r => Equals(r.SpawnPoint().Player, XenonautsConstants.Players.ALIEN)).ToList();
            List<Entity> pool = alien.Count > 0 ? alien : regions;
            if (pool.Count == 0) throw new Exception("this map has no spawn regions (needed as the AI patrol origin)");
            Entity region = pool.OrderBy(r => r.Footprint().value.Select(ad => (ad.position - at.position).sqrMagnitude).DefaultIfEmpty(float.MaxValue).Min()).First();

            Entity mission = w.GetMission();
            CampaignLogicSystem cls = w.GetSystem<CampaignLogicSystem>();
            Entity alienPlayer = w.GetPlayer(XenonautsConstants.Players.ALIEN);
            var producer = new CombatantProducer
            {
                species = Species.Find("psyon"),
                group = RoleGroup.Default(),
                ethnicity = Ethnicity.Default(),
                gender = Xenonauts.Common.Components.Gender.Default(),
                rank = CombatRank.Find("officer"),
            };

            Vector3 centre = tiles.Aggregate(Vector3.zero, (s, t) => s + t.position) / tiles.Count;
            Vector3 look = at.position - centre; look.y = 0;
            var allot = new GroundCombatInitialization.SpawnRegionAllotment
            {
                SpawnPoint = new SpawnPointComponent { Number = tiles.Count, Player = XenonautsConstants.Players.ALIEN, Target = SpawnTarget.ANY, Facing = look.sqrMagnitude > 0.01f ? Direction.Construct(look) : Optional<Direction>.None },
                SpawnRegion = region,
                Spawned = 0,
                RemainingOptions = new List<Address>(tiles),
            };

            AssetConfiguration config = AssetReference.ContentManager.GetConfig();
            LoadingRule rule = config.loadingRule;
            var strategy = new List<Entity>();
            List<Entity> spawned;
            try
            {
                config.loadingRule = LoadingRule.Immediate;
                for (int i = 0; i < tiles.Count; i++)
                    foreach (var t in producer.Produce(mission, Constants.RNG))
                    {
                        Entity se = t.Get().Create(w);
                        se.AddName(HarridanState.ACTOR_KEY);
                        strategy.Add(se);
                    }
                List<CombatantConfig> units = strategy.Select(se => StrategyToGCMissionStartParameters.CreateCombatantBasedOnBodyIdentifierFileTemplate(mission, se, cls.Campaign, true)).ToList();
                foreach (CombatantConfig u in units)
                {
                    Template tpl = u.Combatant.Get();
                    string name = tpl.Has<NameComponent>() ? tpl.Get<NameComponent>().value : "?";
                    HarridanLifecycle.W("actor " + (name == HarridanState.DISPLAY_NAME ? "matched" : "NOT matched (template harridan.json missing? the swap still runs)") + ": GC template Name '" + name + "', prototype " + (tpl.Has<PrototypeComponent>() ? tpl.Get<PrototypeComponent>().value.ToString() : "?"));
                }
                spawned = GroundCombatInitialization.SpawnActorsForPlayer(w, alienPlayer, units, board, new List<GroundCombatInitialization.SpawnRegionAllotment> { allot },
                    (p, c, t) => new[] { new SpawnPointComponent() },
                    GroundCombatInitialization.PickRandomAddressInSpawnPointRegion, GroundCombatInitialization.SpawnAICombatant, cls.Campaign);
                foreach (Entity e in spawned)
                {
                    e.TimeUnitsToMaximum();
                    GameObject go = e.GameObject().value;
                    SwitchItemAct.AutoEquip(e, go.GetComponent<AActorDataBehaviour>());
                    w.HandleEvent(new SwitchedItemReport(e, null, null));
                    if (e.HasGUIDReference()) e.RemoveGUIDReference();
                    HarridanState.Spawned.Add(e);
                    if (passive) HarridanState.Passive.Add(e);
                }
            }
            finally
            {
                config.loadingRule = rule;
                foreach (Entity se in strategy) { try { se.Delete(); } catch { } }
            }

            Entity xeno = w.GetPlayer(XenonautsConstants.Players.XENONAUT);
            var vis = new HashSet<Entity>(xeno.HasVisibleCombatants() ? (IEnumerable<Entity>)xeno.VisibleCombatants() : Enumerable.Empty<Entity>());
            int swapped = 0;
            foreach (Entity e in spawned)
            {
                ReinforcementsSystem.ShowActor(e, true);
                vis.Add(e);
                try { if (HarridanSkin.Apply(e, e.GameObject().value)) swapped++; }
                catch (Exception ex) { HarridanLifecycle.W("view swap failed, vanilla Psyon look kept: " + ex); }
            }
            xeno.AddVisibleCombatants(vis);
            xeno.AddVisibleCombatantsAccumulator(vis);
            Out("harridan: " + spawned.Count + "/" + n + " spawned " + (far ? "far" : "near") + " " + anchor + " (" + swapped + " with the Harridan model)"
                + (passive ? ", PASSIVE (no turns, no reaction fire)" : ", normal AI - type 'god on' to keep your squad alive")
                + ". Next: 'harridan walk', shoot one for hitreact/death.");
        }

        // ------------------------------------------------------------------ walk

        private static void Walk(World w)
        {
            Board board = GetBoard(w) ?? throw new Exception("no board");
            var taken = new HashSet<Address>();
            int n = 0;
            foreach (Entity e in Live())
            {
                if (!e.HasAddress()) continue;
                List<Address> t = PickTiles(board, e.Address().value, 1, 3, 6, taken);
                if (t.Count == 0) continue;
                taken.Add(t[0]);
                EntityActCommand cmd = new MoveToActParameters(e, t[0], adjacent: false, ignoreObstaclesInShroud: false, default(Optional<Direction>), default(Optional<float>),
                    limitPathToNewSightings: false, freeMove: true).CreateActCommand(userInitiated: false, allowQueueing: true);
                w.HandleEvent(cmd);
                n++;
            }
            Out("harridan walk: " + n + " Harridan(s) ordered to move (free move, 3-6 tiles)");
        }
    }
}
