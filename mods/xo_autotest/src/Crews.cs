using System;
using System.Collections.Generic;
using System.Globalization;
using System.Linq;
using System.Text.RegularExpressions;
using Artitas;
using Artitas.Components;
using Artitas.Core.Utils;
using Artitas.Utils;
using Common.Boards;
using Common.Components;
using Common.Content;
using Common.RPG;
using Common.Util;
using UnityEngine;
using Xenonauts;
using Xenonauts.Common.Components.Combatant;
using Xenonauts.Common.Components.Item;
using Xenonauts.Common.Systems;
using Xenonauts.GroundCombat;
using Xenonauts.GroundCombat.Abilities;
using Xenonauts.GroundCombat.Boards.Natures;
using Xenonauts.GroundCombat.Components;
using Xenonauts.GroundCombat.Components.Groups;
using Xenonauts.GroundCombat.Events;
using Xenonauts.GroundCombat.Systems;
using Xenonauts.GroundCombat.Utils;
using Xenonauts.Strategy;
using Xenonauts.Strategy.Data;
using Xenonauts.Strategy.Data.Missions;
using Xenonauts.Strategy.Factories;
using static XoAutoTest.Commands;

namespace XoAutoTest
{
    /// <summary>What units are and do: crews, places, acts of the last endturn, mind control, gear before and after.</summary>
    internal static class Crews
    {
        internal static void Reset() { Ways.Reset(); _notes.Clear(); _home.Clear(); Deeds.Clear(); _seen.Clear(); TurnSeconds = -1; _phases.Clear(); Missions.CrewPick = null; Missions.Landscape = null; Missions.Daylight = null; HomeCrew.Fixed = false; }

        internal static void Register()
        {
            HomeCrew.Register(); Ways.Register();
            RegisterCheck("crew?", "<side> \"species.rank=n,...\" [\"...\"] the units ever placed for that side (dead ones too) are exactly one of these lists", (w, a) => Crew(w, a));
            RegisterCheck("total?", "<side> <op> <n> units ever placed for that side, dead ones too", (w, a) => Compare(Placed(w, Arg(a, 0)).Count, a, 1));
            RegisterCheck("named?", "<regex> <op> <n> living units whose name matches", (w, a) => { NeedTactical(w); var re = Rx(Arg(a, 0)); return Compare(w.FindGroup<CombatantsGroup>().Count(e => Tac.Alive(e) && re.IsMatch(Tac.UnitName(e))), a, 1); });
            RegisterCheck("placed?", "<side> every living unit stands on the board, on a valid tile with floor, and shares no tile", (w, a) => AllPlaced(w, Arg(a, 0)));
            RegisterCheck("did?", "UNIT <attack|move> <op> <n> attacks at enemies, or tiles moved, in the last endturn step", (w, a) =>
            {
                Deeds.TryGetValue(Tac.Unit(w, Arg(a, 0)), out var d); string k = Arg(a, 1);
                if (k != "attack" && k != "move") throw new UsageException("did? UNIT <attack|move> <op> <n>");
                return Compare(d == null ? 0 : k == "attack" ? d.Attacks : d.Moves, a, 2);
            });
            RegisterCheck("corpse?", "UNIT <regex> the dead unit's body item lies on the ground and its template path matches", (w, a) => Corpse(Tac.Unit(w, Arg(a, 0)), Rx(Arg(a, 1))));
            RegisterCheck("turnwait?", "alien|local_forces|*  <op> <n> seconds the player really waited for this side in the last endturn step: on screen, plus a third of the hidden ones (fast turns play them at x3)", (w, a) =>
            {
                if (TurnSeconds < 0) throw new UsageException("no finished endturn step before this");
                float s = TurnWatch.Wait(Arg(a, 0), out string how); L.Info("CHECK", how); Commands.Reason = how; return Compare(s, a, 1);
            });
            RegisterCheck("turntime?", "<op> <n> seconds at normal speed from the end of our turn until we could act again, last endturn step", (w, a) => Compare(TurnSeconds >= 0 ? TurnSeconds : throw new UsageException("no finished endturn step before this"), a, 0));
            RegisterCheck("cancontrol?", "CASTER TARGET the game would let him choose this target for mind control", (w, a) => CanControl(Tac.Unit(w, Arg(a, 0)), Tac.Unit(w, Arg(a, 1))));
            RegisterCheck("kept?", "UNIT same weapon, armour and modules as at `note`, no value lower (also after loading); on the geoscape the values of `note soldiers` count", (w, a) => Kept(w, Arg(a, 0)));

            Commands.Register("mindcontrol", "CASTER TARGET take him without the roll; nothing checks the target", (w, a) =>
            {
                Entity c = Tac.Unit(w, Arg(a, 0)), t = Tac.Unit(w, Arg(a, 1));
                w.QueueEvent(new AbilityEvent(GroundCombatConstants.NAME_ABILITY_MIND_CONTROL, c, t, new RoundCommand { Round = w.GetMission().Rounds().Value.Round() }));
                L.Info("TACTICAL", Tac.Describe(c) + " takes control of " + Tac.Describe(t));
            });
            Commands.Register("pin", "UNIT [off|n] suppression to the maximum, to 0 or to n; from his bravery on he is pinned", (w, a) =>
            {
                Entity u = Tac.Unit(w, Arg(a, 0));
                string how = Arg(a, 1, "on");
                if (how == "off") u.SuppressionToMinimum();
                else if (!u.HasSuppression() || u.Suppression().Maximum <= 0) throw new UsageException(Tac.Describe(u) + " cannot be suppressed");
                else if (how == "on") u.SuppressionToMaximum();
                else u.DeltaSuppression(Num(a, 1) - u.Suppression().Value);
                L.Info("TACTICAL", Tac.Describe(u) + " suppression " + u.Suppression().Value + ", bravery " + (u.HasBravery() ? u.Bravery().Value : 0));
            });
            Commands.Register("wear", "UNIT <armour> put on a new armour, the old one is gone; its modifiers count a moment later (wait 1); the body keeps its looks", (w, a) =>
            {
                Entity u = Tac.Unit(w, Arg(a, 0)); var r = Gear.ItemTemplate(Arg(a, 1), "armour");
                Entity slot = Gear.Slot(u, CombatantSlots.Armour());
                if (!Tac.Alive(u)) throw new UsageException(Tac.Describe(u) + " is dead");
                // A unit without armour crashes the HUD (GCActorDisplayFragment asks for the First() one) and hangs the turn: if the new one does not go on, the old one is back.
                Entity n = Gear.Make(w, r); Gear.Swap(w, slot, n, x => u.LinkToWearing(x));   // Wearing = armour value and resistances; the modifiers follow the slot (InventoryModifierSystem) a frame later
                w.QueueEvent(new Xenonauts.GroundCombat.UI.GCPlayerControlElement.GCPlayerControlElementRefreshActorEvent());
                L.Info("TACTICAL", Tac.Describe(u) + " wears " + Tac.ItemText(n) + ", armour " + Tac.Armour(u));
            });
            Commands.Register("note", "UNIT remember gear and values for kept? | soldiers (on the geoscape, before the mission) the values of all at home", (w, a) =>
            {
                string who = Arg(a, 0);
                if (Game.IsTactical(w)) { var n = Note.Of(Tac.Unit(w, who), false); _notes[who] = n; L.Info("NOTE", who + " = " + n); return; }
                if (who != "soldiers") throw new UsageException("on the geoscape only `cmd note soldiers`");
                _home.Clear();
                foreach (var e in HomeCrew.All(w)) _home[e.Guid().value] = Note.Of(e, true);
                if (_home.Count == 0) throw new UsageException("no soldier at home");
                L.Info("NOTE", _home.Count + " soldiers and machines at home: " + string.Join(", ", _home.Values.Select(n => n.Name)));
            });
            Commands.Register("endmission", "won|lost end the mission at once and kill nobody", (w, a) =>
            {
                NeedTactical(w); string how = Arg(a, 0); if (how != "won" && how != "lost") throw new UsageException("endmission won|lost");
                Hold.Set(false, "endmission");
                var stats = GroundCombatOutcome.CalcGCStats(w);
                // same order as the game's objectives: extraction first (our mind-control hooks run there), then the report
                GCToStrategyMissionReturnParameters.HandleAutoExtract(Game.Player(w), ObjectiveConfig.RecoveryRule.Everywhere);
                w.QueueEvent(new MissionEndReport(how == "won" ? GroundCombatOutcome.XenonautVictory(stats) : GroundCombatOutcome.AlienVictory(stats), ObjectiveConfig.RecoveryRule.Everywhere));
                L.Info("TACTICAL", "mission ended as " + how);
            });
            Commands.Register("daylight", "day|night for the next `mission`; without it the hour at its place decides", (w, a) =>
                Missions.Daylight = Arg(a, 0) == "day" ? Xenonauts.Common.Components.TimeOfDay.Day() : Arg(a, 0) == "night" ? Xenonauts.Common.Components.TimeOfDay.Night() : throw new UsageException("daylight day|night"));
            Commands.Register("landscape", "arid|boreal|desert|dockyard|farm|polar|temperate|tropical for the next `mission` (abduction, ambush, raid; not terror and crash sites); without it its place decides", (w, a) => { Missions.Landscape = Arg(a, 0).ToLowerInvariant(); });
            Commands.Register("crewpick", "<regex> for the next `mission`: only crews whose file name matches", (w, a) => { Missions.CrewPick = Arg(a, 0); });
        }

        // ---- crews
        /// <summary>By owner: a unit under mind control still belongs to its own side. The dead stay in the world until the mission ends.</summary>
        internal static List<Entity> Placed(World w, string side)
        {
            NeedTactical(w); Entity p = Tac.Side(w, side) ?? throw new UsageException("no side " + side + " in this mission");
            return w.FindGroup<CombatantsGroup>().Where(e => e.HasOwner() && e.Owner().Value == p).ToList();
        }
        private static string Kind(Entity e) => (e.HasBodyIdentifier() ? e.BodyIdentifier().species?.value ?? "?" : "?") + "." + (e.HasRank() ? e.Rank().value : "?");

        private static bool Crew(World w, string[] a)
        {
            var have = Placed(w, Arg(a, 0)).GroupBy(Kind).ToDictionary(g => g.Key, g => g.Count(), StringComparer.OrdinalIgnoreCase);
            Arg(a, 1);
            string best = null; int least = int.MaxValue;
            foreach (string list in a.Skip(1))
            {
                var want = new Dictionary<string, int>(StringComparer.OrdinalIgnoreCase);
                foreach (var s in list.Split(new[] { ',' }, StringSplitOptions.RemoveEmptyEntries))
                {
                    var kv = s.Split('='); if (kv.Length != 2 || !int.TryParse(kv[1], out int n)) throw new UsageException("not species.rank=n: " + s);
                    want[kv[0].Trim()] = n;
                }
                var diff = want.Keys.Union(have.Keys, StringComparer.OrdinalIgnoreCase).Select(k => (k, h: have.TryGetValue(k, out int x) ? x : 0, n: want.TryGetValue(k, out int y) ? y : 0)).Where(d => d.h != d.n).ToList();
                int off = diff.Sum(d => Math.Abs(d.h - d.n));
                if (off < least) { least = off; best = string.Join(", ", diff.Select(d => d.k + " " + d.h + " instead of " + d.n)); }
            }
            L.Info("CREW", have.Values.Sum() + " units: " + string.Join(",", have.OrderBy(k => k.Key).Select(k => k.Key + "=" + k.Value)));
            if (least > 0) L.Info("CREW", "nearest list differs in " + least + ": " + best);
            return least == 0;
        }

        private static bool AllPlaced(World w, string side)
        {
            NeedTactical(w); var units = Tac.UnitsOf(Tac.Side(w, side)).Where(Tac.Alive).ToList(); int bad = 0;
            Board b = Tac.Board(w);
            foreach (var u in units)
            {
                string why = null;
                if (!u.IsMemberOfOnBoard()) why = "is not on the board";
                else if (!u.HasAddress() || !u.Address().value.isValid) why = "has no valid tile";
                else
                {
                    Address at = u.Address().value;
                    if (!b.IsAnySet(at, Pathing.Walkable) && !(u.HasGCCombatantMeta() && u.GCCombatantMeta().CanFly(u))) why = "has no floor under it";
                    var fp = Tac.Footprint(w, u); if (fp.Count == 0) fp.Add(at);
                    var other = fp.SelectMany(t => Tac.UnitsIn(w, t)).FirstOrDefault(o => o != u && Tac.Alive(o));
                    if (other != null) why = "shares a tile with " + Tac.Describe(other);
                }
                if (why == null) continue;
                bad++; L.Info("PLACE", Tac.Describe(u) + " at " + (u.HasAddress() ? Tac.Str(u.Address().value) : "no tile") + " " + why);
            }
            L.Info("PLACE", units.Count + " living " + side + " unit(s), " + bad + " badly placed");
            return units.Count > 0 && bad == 0;
        }

        private static bool Corpse(Entity u, Regex re)
        {
            if (Tac.Alive(u)) throw new UsageException(Tac.Describe(u) + " is alive");
            Entity body = u.HasBodyItem() ? u.BodyItem().Value : null;
            if (body == null) { L.Info("CORPSE", Tac.Describe(u) + " left no body"); return false; }
            Entity owner = body.HasCarrier() && body.Carrier().Value.HasInventorySlotOwner() ? body.Carrier().Value.InventorySlotOwner().Value : null;
            bool ground = body.HasAddress() && body.IsMemberOfOnBoard() || owner != null && !Tac.IsUnit(owner) && owner.HasAddress();
            string path = Gear.PathOf(body) ?? "?";
            L.Info("CORPSE", Tac.Describe(u) + " -> " + path + (ground ? ", on the ground" : ", NOT on the ground"));
            return ground && re.IsMatch(path);
        }

        // ---- the last endturn
        internal sealed class Deed { public int Attacks, Moves; }
        internal static readonly Dictionary<Entity, Deed> Deeds = new Dictionary<Entity, Deed>();
        private static readonly HashSet<object> _seen = new HashSet<object>();
        internal static float TurnSeconds = -1;
        private static readonly List<(string side, float at)> _phases = new List<(string, float)>();
        private static Deed Of(Entity e) { if (!Deeds.TryGetValue(e, out var d)) Deeds[e] = d = new Deed(); return d; }

        /// <summary>did? counts over the whole step, turntime? the last turn of it.</summary>
        internal static void TurnStarts(bool step) { if (step) { Deeds.Clear(); _seen.Clear(); } _phases.Clear(); TurnSeconds = -1; }
        internal static void Phase(string side) => _phases.Add((side, Time.realtimeSinceStartup));
        internal static void TurnEnds(float seconds, float speed)
        {
            TurnSeconds = seconds * speed; float end = Time.realtimeSinceStartup;
            L.Info("GAME", "turn time " + TurnSeconds.ToString("0") + "s at normal speed: " + string.Join(", ", _phases.Select((p, i) => p.side + " " + (((i + 1 < _phases.Count ? _phases[i + 1].at : end) - p.at) * speed).ToString("0") + "s")));
        }
        /// <summary>One attack per conflict: a burst has many projectiles.</summary>
        internal static void Attack(Entity who, object conflict) { if (who != null && _seen.Add(conflict)) Of(who).Attacks++; }
        internal static void Moved(Entity who, Address a, Address b) { if (who != null && !Tac.SameTile(a, b)) Of(who).Moves++; }

        // ---- mind control
        private static bool CanControl(Entity caster, Entity target)
        {
            string found = null;
            foreach (Entity src in new[] { caster }.Concat(Gear.Items(caster)).Where(e => e.HasAbilities()))
                foreach (var kv in src.Abilities().value)
                {
                    if (kv.Value.Definition.ID != GroundCombatConstants.NAME_ABILITY_MIND_CONTROL_ATTACK) continue;
                    var conflict = PsionicConflict.Generate(caster, target, src, kv.Key);
                    bool cast = kv.Value.CanCast(caster, ((object)conflict).AsOptional()), aim = kv.Value.CanTarget(caster, target, ((object)conflict).AsOptional());
                    found = kv.Key + ": can cast " + cast + ", can target " + aim;
                    L.Info("MIND", Tac.Describe(caster) + " -> " + Tac.Describe(target) + ", " + found + ", " + caster.TimeUnits().Value + " TU");
                    if (cast && aim) return true;
                }
            if (found == null) throw new UsageException(Tac.Describe(caster) + " has no mind control ability");
            return false;
        }

        // ---- gear and values, before and after
        private sealed class Note
        {
            public string Name; public Guid Id; public float Hp; public List<string> Gear; public Dictionary<string, float> Values = new Dictionary<string, float>();
            public static Note Of(Entity u, bool home)
            {
                var n = new Note { Name = Tac.UnitName(u), Gear = XoAutoTest.Gear.Kit(u), Hp = u.HasHitPoints() ? u.HitPoints().Value : 0, Id = home ? u.Guid().value : u.HasGUIDReference() ? u.GUIDReference().value : Guid.Empty };
                void V(string k, bool has, Func<float> f) { if (has) n.Values[k] = f(); }
                V("accuracy", u.HasAccuracy(), () => u.Accuracy().Value); V("strength", u.HasStrength(), () => u.Strength().Value);
                V("reflexes", u.HasReflexes(), () => u.Reflexes().Value); V("bravery", u.HasBravery(), () => u.Bravery().Value);
                // a wounded soldier at home has his lowest health of the mission as maximum and heals from there (GroundCombatMission.RecoveryPhase, vanilla): his own value is the unmodified one
                if (home) V("max health", u.HasUnmodifiedHitPoints(), () => u.UnmodifiedHitPoints().Maximum); else V("max health", u.HasHitPoints(), () => u.HitPoints().Maximum);
                // the geoscape has no spendable time units, only the soldier's own value
                if (u.HasTimeUnits()) V("max TU", true, () => u.TimeUnits().Maximum); else V("max TU", u.HasUnmodifiedTimeUnits(), () => u.UnmodifiedTimeUnits().Maximum);
                return n;
            }
            public override string ToString() => Name + ": " + string.Join(", ", Gear) + " | " + string.Join(", ", Values.Select(v => v.Key + " " + v.Value.ToString("0.#", CultureInfo.InvariantCulture)));
        }
        private static readonly Dictionary<string, Note> _notes = new Dictionary<string, Note>(StringComparer.OrdinalIgnoreCase);

        /// <summary>`cmd note soldiers`, by the Guid of the man at home. His unit in battle carries the same one as GUIDReference (StrategyToGCMissionStartParameters.SetupCombatant); entity ids and names do not do: ids differ, all scientists are called Scientist. Values in battle are higher than at home (about a tenth), so home is compared with home.</summary>
        private static readonly Dictionary<Guid, Note> _home = new Dictionary<Guid, Note>();
        internal static Guid? NotedId(string who) => _notes.TryGetValue(who, out var n) ? n.Id : (Guid?)null;
        internal static float HpBefore(Entity e) => _home.TryGetValue(e.Guid().value, out var n) ? n.Hp : throw new UsageException("no `cmd note soldiers` before, or " + Tac.UnitName(e) + " was not there");

        private static bool Kept(World w, string who)
        {
            if (!_notes.TryGetValue(who, out var old)) throw new UsageException("no `cmd note " + who + "` before this");
            bool home = !Game.IsTactical(w); var values = old;
            if (home && !_home.TryGetValue(old.Id, out values)) throw new UsageException("no `cmd note soldiers` on the geoscape before the mission, or " + old.Name + " was not there");
            Entity u = !home ? Tac.Unit(w, who) : HomeCrew.Ours(w).FirstOrDefault(e => e.Guid().value == old.Id) ?? throw new UsageException("no soldier named " + old.Name + " on the geoscape");
            var now = Note.Of(u, home); var bad = new List<string>();
            if (home ? !HomeCrew.Active(u) : !Tac.Alive(u)) bad.Add("dead or gone" + (home ? ": " + HomeCrew.State(u) : ""));
            if (now.Name != old.Name) bad.Add("was " + old.Name + ", is " + now.Name);
            var left = now.Gear.ToList(); foreach (var g in old.Gear) if (!left.Remove(g)) bad.Add("lost " + g);
            bad.AddRange(left.Select(g => "new " + g));
            foreach (var v in values.Values)
                if (!now.Values.TryGetValue(v.Key, out float x)) bad.Add("no " + v.Key);
                else if (x < v.Value - 0.01f) bad.Add(v.Key + " " + v.Value.ToString("0.#") + " -> " + x.ToString("0.#"));
            if (home) L.Info("NOTE", who + " at home before: " + values);
            L.Info("NOTE", who + " now " + now);
            if (bad.Count > 0) L.Info("NOTE", who + " differs: " + string.Join("; ", bad));
            return bad.Count == 0;
        }
    }

    /// <summary>Items in hands and slots.</summary>
    internal static class Gear
    {
        private static List<AssetReference<Template>> _refs;
        private static List<AssetReference<Template>> Refs => _refs ?? (_refs = AssetReference.Directory<Template>("item", default, System.IO.SearchOption.AllDirectories, GameScreens.GroundCombat).ToList());

        /// <summary>Ground-combat item by exact file name, else by regex over the path. folder = weapon | ammo | armour.</summary>
        internal static AssetReference<Template> ItemTemplate(string what, string folder)
        {
            var l = Refs.Where(r => ("/" + StrategyTools.RelPath(r)?.Replace('\\', '/')).Contains("/" + folder + "/")).ToList(); var re = Rx(what);
            return l.FirstOrDefault(r => string.Equals(StrategyTools.Stem(r), what, StringComparison.OrdinalIgnoreCase)) ?? l.FirstOrDefault(r => re.IsMatch(StrategyTools.RelPath(r)))
                ?? throw new UsageException("no " + folder + " item matches " + what);
        }

        /// <summary>File a thing was made from. Spawned things have a template built in memory: then the nearest file among its parents.</summary>
        internal static string PathOf(Entity e)
        {
            try
            {
                IReference<Template> r = e.HasTemplateReference() ? e.TemplateReference().value : e.HasItemID() ? e.ItemID().value : null;
                for (int i = 0; r != null && i < 12; i++) { string p = StrategyTools.RelPath(r); if (p != null) return p.Replace('\\', '/'); r = r.Get()?.Parent; }
            }
            catch { }
            return null;
        }

        internal static IEnumerable<Entity> Items(Entity unit) => unit.HasInventorySlots() ? unit.GetContentsOfInventory().ToList() : Enumerable.Empty<Entity>();

        /// <summary>Weapons in the two weapon slots, armour, modules: file names without folder, as they are the same on the geoscape.</summary>
        internal static List<string> Kit(Entity unit)
        {
            var l = new List<string>(); if (!unit.HasInventorySlots()) return l;
            foreach (var slot in new[] { CombatantSlots.Primary(), CombatantSlots.Secondary() })
                foreach (var i in unit.GetInventoryOfSlot(slot).ToList()) if ((PathOf(i) ?? "").Contains("/weapon/") && !(PathOf(i) ?? "").Contains("grenade")) l.Add("weapon " + Name(i));
            foreach (var i in Items(unit)) { string p = PathOf(i) ?? ""; if (p.Contains("/armour/")) l.Add("armour " + Name(i)); else if (p.Contains("/attachment/")) l.Add("module " + Name(i)); }
            l.Sort(StringComparer.Ordinal); return l;
        }
        private static string Name(Entity i) => System.IO.Path.GetFileNameWithoutExtension(PathOf(i));

        internal static Entity Slot(Entity owner, IInventorySlotType t) => SlotOrNull(owner, t) ?? throw new UsageException(Tac.UnitName(owner) + " has no slot " + t);
        internal static Entity SlotOrNull(Entity owner, IInventorySlotType t) { var o = owner.GetSlot(t); return o.IsSet ? o.Value : null; }
        internal static List<Entity> GetContentsOfInventorySlot(this Entity slot) => slot.HasInventory() ? slot.Inventory().ToList() : new List<Entity>();

        /// <summary>A mission loads only what its units bring, and Get() refuses the rest (STRICT MODE). So this one is loaded here with all it names
        /// (model, sounds, pictures), as vanilla does for reinforcements. Only the loading: putting on, firing and drawing run under the player's rule.</summary>
        internal static Entity Make(World w, IReference<Template> r)
        {
            Template t; var cfg = AssetReference.ContentManager.GetConfig(); var old = cfg.loadingRule;
            try { cfg.loadingRule = Common.Content.DataStructures.LoadingRule.Immediate; t = r.Get(); } finally { cfg.loadingRule = old; }
            Entity e = t.Create(w); if (!e.HasInventorySlots()) InventorySystem.InstantiateInventoryOfSlotable(e); return e;
        }

        internal static void Drop(World w, Entity slot, Entity item)
        {
            w.GetSystem<InventorySystem>().RemoveFromSlot(slot, item, GCInventoryParameters.Default);
            Artitas.Systems.WorldExtensions.QueueCoroutine(w, DeleteLater(item));
        }
        /// <summary>The events that take its modifiers off the wearer still name the item.</summary>
        private static System.Collections.IEnumerator DeleteLater(Entity item) { yield return 3; if (item.IsAlive()) item.Delete(); }

        /// <summary>What lies in the slot goes, the new item comes; the old is back on any error. The slot's rules are not asked: what a script orders is put on.</summary>
        internal static void Swap(World w, Entity slot, Entity item, Action<Entity> wear)
        {
            var inv = w.GetSystem<InventorySystem>(); var p = GCInventoryParameters.Default;   // applyItemTransferenceCost is false in it: no TU, no carrier needed
            var old = slot.GetContentsOfInventorySlot(); var off = new List<Entity>();
            try
            {
                foreach (var o in old) { off.Add(o); inv.RemoveFromSlot(slot, o, p); }
                inv.AddToSlot(slot, item, p, Optional<PositionData>.None); wear(item);
            }
            catch
            {
                if (item.HasCarrier()) inv.RemoveFromSlot(slot, item, p);
                foreach (var o in off) { if (!o.HasCarrier()) inv.AddToSlot(slot, o, p, Optional<PositionData>.None); wear(o); }
                item.Delete(); throw;
            }
            foreach (var o in old) Artitas.Systems.WorldExtensions.QueueCoroutine(w, DeleteLater(o));
        }

        private static bool _new;
        /// <summary>Prefix on GCInventorySystem.HaveTuToMove, which throws for an item that lies in no slot yet. Only for our own new items.</summary>
        public static bool HaveTuPre(Entity item, ref bool __result) { if (!_new || item.HasCarrier()) return true; __result = true; return false; }

        /// <summary>Before anything is taken away: right kind of slot, not locked, prerequisites met. Room is not asked for. A refused item is deleted.</summary>
        internal static void Check(World w, Entity slot, Entity item)
        {
            bool ok; string why; _new = true;
            try { var r = w.GetSystem<InventorySystem>().CanAddToSlot(slot, item, GCInventoryParameters.Default, null, Prerequisite.Types.Unlocks, true); ok = r.Succeeded; why = r.ToString(); }
            catch { item.Delete(); throw; }
            finally { _new = false; }
            if (ok) return;
            string n = Tac.ItemText(item); item.Delete();
            throw new UsageException("the slot refuses " + n + ": " + why);
        }

        /// <summary>Into the slot without asking its rules.</summary>
        internal static void Put(World w, Entity slot, Entity item)
        {
            _new = true;
            try { w.GetSystem<InventorySystem>().AddToSlot(slot, item, GCInventoryParameters.Default, Optional<PositionData>.None); } finally { _new = false; }
        }

        /// <summary>The game's own rules decide whether the slot takes it.</summary>
        internal static void Add(World w, Entity slot, Entity item)
        {
            _new = true;
            try { AddNew(w, slot, item); } finally { _new = false; }
        }
        private static void AddNew(World w, Entity slot, Entity item)
        {
            var inv = w.GetSystem<InventorySystem>(); var p = GCInventoryParameters.Default; string why = null;
            if (!slot.HasBoard())
            {
                var r = inv.CanAddToSlot(slot, item, p, null, Prerequisite.Types.All, true);
                if (r.Succeeded) { inv.AddToSlot(slot, item, p, Optional<PositionData>.None); return; }
                why = r.ToString();
            }
            else foreach (var s in slot.Board().value.Slots)
            {
                var pos = new PositionData { Address = s.address, Direction = Direction.Construct(Quaternion.identity) };
                var r = inv.CanAddToSlot(slot, item, pos, p, null, Prerequisite.Types.All, true);
                if (r.Succeeded) { inv.AddToSlot(slot, item, p, pos); return; }
                why = why ?? r.ToString();
            }
            string n = Tac.ItemText(item); item.Delete();
            throw new UsageException("the slot refuses " + n + ": " + why);
        }
    }
}
