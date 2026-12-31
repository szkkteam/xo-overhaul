using System;
using System.Collections;
using System.Collections.Generic;
using System.Linq;
using System.Reflection;
using System.Text.RegularExpressions;
using Artitas;
using Artitas.Systems;
using Artitas.Utils;
using Common.Boards;
using Common.Components;
using Common.Scripts;
using Common.Systems;
using Common.FSM.Events;
using Common.Taxonomies;
using Common.UI.Tooltips.Creators;
using GroundCombat.Systems;
using HarmonyLib;
using UnityEngine;
using Xenonauts;
using Xenonauts.Common.Components;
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
using Xenonauts.GroundCombat.Systems.Actions;
using Xenonauts.GroundCombat.Utils;
using Xenonauts.Strategy;
using Xenonauts.Strategy.Components;
using Xenonauts.Strategy.Systems;
using Xenonauts.Strategy.UI;
using static XoAutoTest.Commands;

namespace XoAutoTest
{
    /// <summary>One soldier through home, mission and home again; medals, awards, ranks and skills of the overhaul (its types by reflection), and what they change in a mission.</summary>
    internal static class Honours
    {
        private static readonly Dictionary<string, Guid> _men = new Dictionary<string, Guid>(StringComparer.OrdinalIgnoreCase);
        private static readonly Dictionary<Guid, Dictionary<string, float>> _before = new Dictionary<Guid, Dictionary<string, float>>();
        private static readonly HashSet<Entity> _frozen = new HashSet<Entity>();
        private static readonly List<string> _picked = new List<string>();
        private static readonly Dictionary<string, float> _numbers = new Dictionary<string, float>(StringComparer.OrdinalIgnoreCase);
        private static bool _broke, _asked;

        internal static void Register()
        {
            Freezer.Ensure();
            All["@reset honours"] = new Action<World, string[]>((w, a) => { _men.Clear(); _before.Clear(); _frozen.Clear(); _picked.Clear(); _numbers.Clear(); _broke = _asked = false; });

            // ---- who
            Commands.Register("man", "<name> next|seat:<n>|<regex> on the geoscape: this name means the same man at home, in the mission (after `men`) and at home again. next = the lowest rank in the dropship without a name and without a track", (w, a) =>
            {
                NeedStrategy(w); string how = Arg(a, 1); Entity e;
                if (how != "next") e = HomeCrew.One(w, how);
                else e = Seated(w).Where(x => !_men.ContainsValue(x.Guid().value) && History(x, "xo.track") == 0).OrderBy(x => XenonautsConstants.GetRatingForRank(x.Rank())).FirstOrDefault() ?? throw new UsageException("nobody without a name and a track is left in the dropship");
                _men[Arg(a, 0)] = e.Guid().value; L.Info("MAN", a[0] + " = " + Tac.UnitName(e) + ", " + e.Rank().value + ", " + Values(e));
            });
            Commands.Register("men", "in the mission: every name given with `man` is a UNIT from now on", (w, a) =>
            {
                NeedTactical(w); if (_men.Count == 0) throw new UsageException("no `cmd man` before");
                foreach (var m in _men) { Entity u = InBattle(w, m.Value) ?? throw new UsageException(m.Key + " is not in this mission"); Tac.Name(m.Key, u); L.Info("MAN", m.Key + " = " + Tac.Describe(u)); }
            });

            // ---- at home
            Commands.Register("stats", "MAN|* remember the six values at home, for gained? and promised?", (w, a) =>
            {
                NeedStrategy(w);
                foreach (Entity e in Arg(a, 0) == "*" ? HomeCrew.All(w).Where(x => !HomeCrew.Machine(x)).ToList() : new List<Entity> { Man(w, a[0]) }) _before[e.Guid().value] = Six(e);
            });
            Commands.Register("home.hp", "MAN <n> on the geoscape: wounded as after a mission, n of n hit points (the full value stays)", (w, a) => { NeedStrategy(w); Entity e = Man(w, a[0]); var hp = (Xenonauts.Common.Stats.HitPoints)((ICloneable)e.HitPoints()).Clone(); hp.Maximum = float.Parse(a[1]); hp.Value = hp.Maximum; e.Add(hp); });
            RegisterCheck("home.hp?", "MAN <op> <n> his hit points now, on the geoscape", (w, a) => { NeedStrategy(w); var hp = Man(w, a[0]).HitPoints(); L.Info("MAN", a[0] + " has " + hp.Value + " of " + hp.Maximum); return Compare(hp.Value, a, 1); });
            RegisterCheck("gained?", "MAN timeUnits|hitPoints|accuracy|strength|reflexes|bravery <op> <n> points at home since `stats`", (w, a) =>
            {
                Entity e = Man(w, Arg(a, 0)); var d = Gains(e);
                if (!d.TryGetValue(Arg(a, 1), out float x)) throw new UsageException("no value " + a[1] + ", only " + string.Join(", ", d.Keys));
                L.Info("MAN", a[0] + " gained " + Text(d)); return Compare(x, a, 2);
            });
            Commands.Register("medal", "MAN <class> as the ceremony after a mission writes it: AwardForBravery AwardForCourage GoldenStar AwardForValor DistinguishedServiceMedal CrimsonHeart CruxSolaris GallantryCitation; then wait 0.5", (w, a) =>
            {
                Entity e = Man(w, Arg(a, 0)); NeedStrategy(w);
                var def = XenonautsConstants.Medals.DEFINITIONS.FirstOrDefault(m => m.GetType().Name == Arg(a, 1)) ?? throw new UsageException("no medal " + a[1]);
                if (HasMedal(e, a[1])) throw new UsageException(a[0] + " has it already");
                SetHistory(e, "xo.medal." + a[1], 1);   // what CeremonyPostfix notes: these are our points and not vanilla's +1
                var all = (MedalsComponent)((ICloneable)e.Medals()).Clone(); all.Add(def.Copy()); e.Add(all);
                L.Info("MAN", a[0] + " gets " + def.Name);
            });
            Commands.Register("award", "MAN clear_mind|guardian_angel through the overhaul's own code; then wait 0.5", (w, a) =>
            {
                Entity e = Man(w, Arg(a, 0)); NeedStrategy(w);
                var cfg = Static("XoOverhaul.Medals.MedalsModule", "Config") ?? throw new UsageException("the medals module is off");
                var awards = (IDictionary)AccessTools.Field(cfg.GetType(), "Awards").GetValue(cfg);
                if (!awards.Contains(Arg(a, 1))) throw new UsageException("no award " + a[1]);
                Call("XoOverhaul.Medals.MedalHooks", "Give", e, awards[a[1]]);
            });
            RegisterCheck("medal?", "MAN <class> he has it", (w, a) => HasMedal(Man(w, Arg(a, 0)), Arg(a, 1)));
            Commands.Register("history", "MAN <key> <n> write a note into his history", (w, a) => SetHistory(Man(w, Arg(a, 0)), Arg(a, 1), Num(a, 2)));
            RegisterCheck("history?", "MAN <key> <op> <n> a note in his history, 0 = none: xo.track xo.skill.<id> xo.medal.<class> xo.award.<id> xo.run.snap|feet|zone|attacked|controlled", (w, a) => Compare(History(Man(w, Arg(a, 0)), Arg(a, 1)), a, 2));
            Commands.Register("promote", "MAN <points> rank points through the game's own level-up: 6 corporal, 17 sergeant, 32, 50, 70, 98, 128; they add up", (w, a) =>
            {
                Entity e = Man(w, Arg(a, 0)); NeedStrategy(w);
                e.Add(new ExperienceComponent { [ExperienceComponent.Attribute.Rank] = Num(a, 1) });
                StrategyExperienceSystem.ProcessLevelUp(e);
                L.Info("MAN", a[0] + " is " + e.Rank().value);
            });
            RegisterCheck("rank?", "MAN <rank> e.g. private, sergeant", (w, a) => { string r = Man(w, Arg(a, 0)).Rank().value; Reason = r; return string.Equals(r, Arg(a, 1), StringComparison.OrdinalIgnoreCase); });
            Commands.Register("skill", "MAN <skill id> gives him this skill (and the first one of its track) without the question", (w, a) => Skill(Man(w, Arg(a, 0)), Arg(a, 1)));

            // ---- the question for a skill (policy dialogs none first)
            RegisterCheck("dialog?", "none | MAN <regex> a message box is open whose title names him and whose text or buttons match", (w, a) =>
            {
                var d = Dialog(w, out _); if (Arg(a, 0) == "none") return d == null;
                if (d == null) { Reason = "no dialog is open"; return false; }
                string all = d.title + " | " + d.description + " | " + string.Join(" | ", d.callbacks.Values.Select(c => c.Name)); Reason = all; L.Info("DIALOG", all);
                return d.title.Contains(Tac.UnitName(Man(w, a[0]))) && Rx(Arg(a, 1)).IsMatch(all);
            });
            Commands.Register("dialog.pick", "<n>|later|all a real click on the n-th skill button (from 0), on Later or on Later for all", (w, a) =>
            {
                var d = Dialog(w, out var box) ?? throw new UsageException("no dialog is open"); string how = Arg(a, 0);
                Taxonomy key = how == "later" ? DialogSystem.CANCEL : how == "all" ? "xo/postpone_all" : "xo/option/" + how;
                if (!d.callbacks.TryGetValue(key, out var cb)) throw new UsageException("the dialog has no button " + how);
                var b = box.GetComponentsInChildren<DialogButtonController>(false).FirstOrDefault(x => Equals(x.Target.Key, key)) ?? throw new UsageException("the button " + how + " is not on screen");
                if (!UiPilot.Click(b.button)) throw new UsageException("the button " + how + " cannot be clicked yet");
                if (how != "later" && how != "all") _picked.Add(cb.Name);
                L.Info("DIALOG", "clicked: " + cb.Name);
            });
            Commands.Register("dialog.clear", "Later for whoever the overhaul asks about right now; nothing when nobody is asked", (w, a) =>
            {
                if (!(Dialog(w, out _) is DialogBoxData d)) return;
                string bad = Run(d.callbacks.ContainsKey("xo/postpone_all") ? "dialog.pick all" : "dialog.pick later"); if (bad != null) throw new UsageException(bad);
            });
            RegisterCheck("promised?", "MAN since `stats` he gained exactly what the clicked buttons promised, and nothing else", (w, a) =>
            {
                var want = new Dictionary<string, float>();
                foreach (string p in _picked) foreach (Match m in Regex.Matches(p, @"\+(\d+) (Time Units|Health|Accuracy|Strength|Reflexes|Bravery)"))
                    { string k = m.Groups[2].Value == "Time Units" ? "timeUnits" : m.Groups[2].Value == "Health" ? "hitPoints" : m.Groups[2].Value.ToLowerInvariant(); want.TryGetValue(k, out float x); want[k] = x + int.Parse(m.Groups[1].Value); }
                var got = Gains(Man(w, Arg(a, 0))); Reason = "promised " + Text(want) + "; gained " + Text(got); L.Info("DIALOG", Reason);
                return want.Count > 0 && got.All(g => Math.Abs(g.Value - (want.TryGetValue(g.Key, out float x) ? x : 0)) < 0.01f);
            });
            Commands.Register("soldier", "MAN his page in the armoury, as a click on his row; then wait 2", (w, a) =>
            {
                Entity e = Man(w, Arg(a, 0)); NeedStrategy(w);
                w.QueueTrigger(StrategyUITriggers.MoveTo, new ArmoryElement.Parameters(w.GetSystem<StrikeTeamSystem>(), e.AssignedPersonnelOwner(), null, null, e), StrategyUIStates.Armory);
            });
            RegisterCheck("tip?", "portrait|timeUnits|hitPoints|accuracy|strength|reflexes|bravery <regex> the tooltip on the soldier page", (w, a) =>
            {
                NeedStrategy(w); var p = UnityEngine.Object.FindObjectsOfType<SoldierInfoPanelController>().FirstOrDefault(x => x.isActiveAndEnabled) ?? throw new UsageException("no soldier page is open: cmd soldier MAN, wait 2");
#pragma warning disable CS0618
                StaticTextTooltipCreator t; string k = Arg(a, 0);
                if (k == "portrait") t = (StaticTextTooltipCreator)Call(AccessTools.TypeByName("XoOverhaul.Soldiers.SoldierPage") != null ? "XoOverhaul.Soldiers.SoldierPage" : "XoOverhaul.Soldiers.SoldierHooks", "PortraitTooltip", p) /* the second name: until 1.21.0 */;
                else t = (k == "timeUnits" ? p.TimeUnits : k == "hitPoints" ? p.Health : k == "accuracy" ? p.Accuracy : k == "strength" ? p.Strength : k == "reflexes" ? p.Reflexes : k == "bravery" ? p.Bravery : throw new UsageException("no tooltip " + k)).Tooltip;
#pragma warning restore CS0618
                Reason = t == null ? "there is no tooltip" : (t.Title + " | " + t.Description).Replace("\n", " / "); L.Info("TIP", k + ": " + Reason);
                return t != null && Rx(Arg(a, 1)).IsMatch(Reason);
            });

            // ---- in the mission
            Commands.Register("freeze", "UNIT|side:* [off] no time units in any turn but ours: he stands still and nobody is shot; again after loading", (w, a) =>
            {
                foreach (var u in Tac.Units(w, Arg(a, 0))) if (Arg(a, 1, "on") == "off") _frozen.Remove(u); else _frozen.Add(u);
                if (Arg(a, 1, "on") == "off") Ways.Thaw(w);
            });
            Commands.Register("stun", "UNIT [n] stun points; without n as many as he has health: he drops unconscious", (w, a) =>
            {
                Entity u = Tac.Unit(w, Arg(a, 0)); var s = u.Stun(); float n = Num(a, 1, u.HitPoints().Value);
                if (n > s.Maximum) throw new UsageException("he can only have " + s.Maximum);
                u.AddStun(s.Minimum, n, s.Maximum); L.Info("TACTICAL", Tac.Describe(u) + " stun " + n);
            });
            Commands.Register("panic", "UNIT the game's morale check, at once; morale must be 0 already (s8.morale UNIT 0, wait 0.5): then everybody breaks who can", (w, a) =>
            {
                Entity u = Tac.Unit(w, Arg(a, 0)); if (u.Morale().Value > 0) throw new UsageException("his morale is " + u.Morale().Value + ", the check would roll dice");
                var sys = w.GetSystem<MoraleSystem.MoraleCheckSystem>() ?? throw new UsageException("no MoraleCheckSystem");
                var acts = AccessTools.Field(sys.GetType(), "_activeActs").GetValue(sys); var count = AccessTools.Property(acts.GetType(), "Count");
                int n = (int)count.GetValue(acts); w.HandleEvent(new InstantMoraleBreakReport(u)); _broke = (int)count.GetValue(acts) > n; _asked = true;
                L.Info("TACTICAL", Tac.Describe(u) + (_broke ? " breaks" : " does not break"));
            });
            RegisterCheck("broke?", "the unit of the last `cmd panic` broke", (w, a) => _asked ? _broke : throw new UsageException("no finished `cmd panic` before"));
            Commands.Register("over", "UNIT <n> suppression n points above his bravery (pinned from 0 on)", (w, a) => { Entity u = Tac.Unit(w, Arg(a, 0)); u.DeltaSuppression(u.Bravery().Value + Num(a, 1) - u.Suppression().Value); });
            RegisterCheck("pinned?", "UNIT", (w, a) => { Entity u = Tac.Unit(w, Arg(a, 0)); Reason = "suppression " + u.Suppression().Value + ", bravery " + u.Bravery().Value; return u.IsMemberOfSuppressed(); });
            RegisterCheck("mindshield?", "CASTER TARGET <op> <n> how many points his real chance to take this target is below vanilla's formula", (w, a) => Compare(Shield(Tac.Unit(w, Arg(a, 0)), Tac.Unit(w, Arg(a, 1))), a, 2));
            Commands.Register("vaultspot", "NAME UNIT marks NAME.from and NAME.to, two tiles with something to vault over between them; UNIT must be one without Leap", (w, a) => VaultSpot(w, Arg(a, 0), Tac.Unit(w, Arg(a, 1))));
            Commands.Register("strip", "UNIT nothing left in belt and backpack; the gun in hand stays", (w, a) =>
            {
                Entity u = Tac.Unit(w, Arg(a, 0));
                foreach (var t in new IInventorySlotType[] { CombatantSlots.Belt(), CombatantSlots.Backpack() }) { var s = Gear.SlotOrNull(u, t); if (s != null) foreach (var i in s.GetContentsOfInventorySlot()) Gear.Drop(w, s, i); }
            });
            Commands.Register("stow", "UNIT weapon|ammo <item> belt|pack a new one, the game decides about room", (w, a) =>
            {
                Entity u = Tac.Unit(w, Arg(a, 0)), i = Gear.Make(w, Gear.ItemTemplate(Arg(a, 2), Arg(a, 1)));
                Gear.Add(w, Gear.Slot(u, Slot(Arg(a, 3))), i); L.Info("TACTICAL", Tac.Describe(u) + " has " + Tac.ItemText(i) + " in the " + a[3]);
            });
            Commands.Register("rounds", "UNIT <n> rounds left in the gun in hand", (w, a) => { Entity c = Shots.InHand(Tac.Unit(w, Arg(a, 0))).LoadedAmmo()?.Value ?? throw new UsageException("no magazine in it"); c.DeltaShots(Num(a, 1) - c.Shots().Value); });
            Commands.Register("reload", "UNIT the reload button: first fitting clip of the belt, at the player's cost", (w, a) =>
            {
                Entity u = Tac.Unit(w, Arg(a, 0)); var p = Reloading(u); _tu = u.TimeUnits().Value; L.Info("TACTICAL", Tac.Describe(u) + " reloads, shown cost " + p.FullCost + " of " + _tu + " TU");
                w.HandleEvent(p.CreateActCommand(true));
            });
            RegisterCheck("price?", "UNIT reload | throw <item> | move <item> hand|off|belt|pack, then <op> <n>: time units the game asks him for", (w, a) => { float p = Price(w, Tac.Unit(w, Arg(a, 0)), a, 1, out int next); return Compare(p, a, next); });
            Commands.Register("number", "<name> <n> a value at the top of a script, for the factor of cheaper?", (w, a) => _numbers[Arg(a, 0)] = Num(a, 1));
            RegisterCheck("cheaper?", "UNIT OTHER <factor or its `cmd number` name> reload | throw <item> | move <item> <where>: his price is this part of the other's, one point of rounding allowed", (w, a) =>
            {
                Entity u = Tac.Unit(w, Arg(a, 0)), o = Tac.Unit(w, Arg(a, 1)); float x = Price(w, u, a, 3, out _), y = Price(w, o, a, 3, out _), want = y * (_numbers.TryGetValue(Arg(a, 2), out float named) ? named : Num(a, 2));
                if (a[3] == "throw") want *= ThrowCost(u, a[4]) / ThrowCost(o, a[4]);   // a share of his own time units differs from man to man, a flat price does not
                Reason = x + " against " + y + ", expected about " + want.ToString("0.#"); return y > 0 && Math.Abs(x - want) <= 1.01f;
            });
            Commands.Register("purse", "UNIT his time units now, for paid?", (w, a) => _tu = Tac.Unit(w, Arg(a, 0)).TimeUnits().Value);
            RegisterCheck("paid?", "UNIT <op> <n|price> time units gone since `cmd reload` or `cmd purse`; price = the one asked last", (w, a) =>
                Compare(_tu - Tac.Unit(w, Arg(a, 0)).TimeUnits().Value, Arg(a, 2) == "price" ? new[] { a[0], a[1], _price.ToString(System.Globalization.CultureInfo.InvariantCulture) } : a, 1));
        }
        private static float _tu, _price;

        // ---- who
        private static List<Entity> Seated(World w)
        {
            var l = new List<Entity>();
            for (int n = 0; ; n++) try { l.Add(HomeCrew.One(w, "seat:" + n)); } catch (UsageException) { return l; }
        }
        private static Entity InBattle(World w, Guid id) => w.FindGroup<CombatantsGroup>().FirstOrDefault(e => e.HasGUIDReference() && e.GUIDReference().value == id);
        private static Entity Man(World w, string who)
        {
            if (!_men.TryGetValue(who, out var id)) return Game.IsTactical(w) ? Tac.Unit(w, who) : HomeCrew.One(w, who);
            if (Game.IsTactical(w)) return InBattle(w, id) ?? throw new UsageException(who + " is not in this mission");
            NeedStrategy(w); Entity e = HomeCrew.Ours(w).FirstOrDefault(x => x.Guid().value == id) ?? throw new UsageException(who + " is not on the geoscape");
            return HomeCrew.Active(e) ? e : throw new UsageException(who + " does not live here any more: " + HomeCrew.State(e));
        }

        // ---- values and notes
        private static Dictionary<string, float> Six(Entity e) => new Dictionary<string, float>
        {
            ["timeUnits"] = e.TimeUnits().Maximum, ["hitPoints"] = e.UnmodifiedHitPoints().Maximum, ["accuracy"] = e.Accuracy().Value,
            ["strength"] = e.Strength().Value, ["reflexes"] = e.Reflexes().Value, ["bravery"] = e.Bravery().Value,
        };
        private static Dictionary<string, float> Gains(Entity e) =>
            _before.TryGetValue(e.Guid().value, out var old) ? Six(e).ToDictionary(v => v.Key, v => v.Value - old[v.Key]) : throw new UsageException("no `cmd stats` before");
        private static string Values(Entity e) => Text(Six(e));
        private static string Text(Dictionary<string, float> d) => string.Join(", ", d.Where(v => v.Value != 0).Select(v => v.Key + " " + v.Value.ToString("0.#"))) is var s && s != "" ? s : "nothing";
        private static bool HasMedal(Entity e, string cls) => e.HasMedals() && e.Medals().Any(m => m.GetType().Name == cls);
        private static float History(Entity e, string key) { var h = e.Get<HistoryComponent>(); return h != null && h.ContainsKey(key) ? h[key] : 0; }
        private static void SetHistory(Entity e, string key, float n) { var h = (HistoryComponent)((ICloneable)e.Get<HistoryComponent>()).Clone(); h[key] = n; e.Add(h); }

        // ---- the overhaul, by name: this DLL has no reference to it
        private static Type T(string name) => AccessTools.TypeByName(name) ?? throw new UsageException("the overhaul is not loaded: no " + name);
        private static object Static(string type, string field) => (AccessTools.Field(T(type), field) ?? throw new UsageException("no field " + type + "." + field)).GetValue(null);
        private static object Call(string type, string method, params object[] args)
        {
            var m = AccessTools.Method(T(type), method) ?? throw new UsageException("no method " + type + "." + method);
            try { return m.Invoke(null, args); } catch (TargetInvocationException x) { throw x.InnerException ?? x; }
        }
        private static object F(object o, string field) => (AccessTools.Field(o.GetType(), field) ?? throw new UsageException("no field " + field)).GetValue(o);

        private static void Skill(Entity e, string id)
        {
            var cfg = Static("XoOverhaul.Soldiers.SoldiersModule", "Config") ?? throw new UsageException("the soldiers module is off");
            foreach (object track in (IEnumerable)F(cfg, "Tracks"))
            {
                var ranks = (IDictionary)F(track, "SkillsByRank"); object found = null;
                foreach (IList l in ranks.Values) foreach (object s in l) if ((string)F(s, "Id") == id) found = s;
                if (found == null) continue;
                float now = History(e, "xo.track"); int its = (int)F(track, "Id");
                if (now != 0 && now != its) throw new UsageException("he follows another track (" + now + ")");
                if (!(bool)AccessTools.Property(found.GetType(), "Works").GetValue(found)) throw new UsageException("the overhaul says that " + id + " does not work: its module is off");
                var give = (IList)Activator.CreateInstance(typeof(List<>).MakeGenericType(found.GetType())); object first = ((IList)ranks[1])[0];
                if (History(e, "xo.skill." + (string)F(first, "Id")) == 0) give.Add(first);
                if (found != first) give.Add(found);
                Call("XoOverhaul.Soldiers.SoldierSkillSystem", "Grant", e, track, give);
                L.Info("MAN", Tac.UnitName(e) + ", " + F(track, "Name") + ": " + string.Join(", ", give.Cast<object>().Select(s => F(s, "Name")))); return;
            }
            throw new UsageException("no skill " + id);
        }

        private static DialogBoxData Dialog(World w, out Component box)
        {
            box = null; if (!UiPilot.DialogOpen(w)) return null;
            var stack = (List<IDialogBoxController>)AccessTools.Field(typeof(DialogSystem), "_controllerStack").GetValue(w.GetSystem<DialogSystem>());
            if (stack.Count == 0) return null;
            box = stack[stack.Count - 1] as Component;
            return AccessTools.Property(box.GetType(), "Target")?.GetValue(box) as DialogBoxData;
        }

        // ---- the mission
        private static float Shield(Entity caster, Entity target)
        {
            foreach (Entity src in new[] { caster }.Concat(Gear.Items(caster)).Where(e => e.HasAbilities()))
                foreach (var kv in src.Abilities().value)
                {
                    if (kv.Value.Definition.ID != GroundCombatConstants.NAME_ABILITY_MIND_CONTROL_ATTACK) continue;
                    var c = PsionicConflict.Generate(caster, target, src, kv.Key); c.Compute();
                    if (!c.TargetSightPreconditionsAreMet) throw new UsageException(Tac.Describe(caster) + " does not see " + Tac.Describe(target));
                    float plain = MindControlAttackAbility.CalcChanceToHit(caster.PsionicStrength().Value, c.AttackerAddress.EuclidTileDistanceTo(c.TargetAddress), target.Morale().Value, target.Bravery().Value);
                    L.Info("MIND", Tac.Describe(caster) + " -> " + Tac.Describe(target) + ": " + c.TrueChanceToHit.ToString("0.#") + "%, vanilla's formula " + plain.ToString("0.#") + "%");
                    if (plain < 45) throw new UsageException("the plain chance is only " + plain.ToString("0.#") + ", too small to see a difference (s8.morale TARGET 0 first)");
                    return plain - c.TrueChanceToHit;
                }
            throw new UsageException(Tac.Describe(caster) + " has no mind control ability");
        }

        private static void VaultSpot(World w, string name, Entity u)
        {
            Board b = Tac.Board(w); var paths = w.GetSystem<PathingSystem>(); int tried = 0;
            foreach (Address a in Tac.FreeTilesAround(w, Tac.Where(u), 200, int.MaxValue))
                foreach (var d in new[] { (i: 2, j: 0), (i: 0, j: 2), (i: -2, j: 0), (i: 0, j: -2) })
                {
                    var edge = new Address(a.floor, a.i + d.i / 2, a.j + d.j / 2, a.boardParam); var to = new Address(a.floor, a.i + d.i, a.j + d.j, a.boardParam);
                    if (!edge.isValid || !to.isValid || !b.IsAnySet(edge, Pathing.Vaultable) || !Tac.Free(w, to)) continue;
                    if (++tried > 400) throw new UsageException("no place to vault found in 400 tries");
                    var p = paths.PathPosition(u, a, to, false, false, default(Optional<Func<Address, float>>), limitToTimeUnits: false);
                    if (!p.IsSet || !Tac.SameTile(p.Value[p.Value.Count - 1].Address, to) || p.Value.Cost != GroundCombatConstants.TIME_UNIT_VAULT || p.Value.Count(s => s.Action is VaultAction) != 1) continue;
                    Tac.Mark(name + ".from", a); Tac.Mark(name + ".to", to); return;
                }
            throw new UsageException("nothing to vault over on this floor (" + tried + " places tried)");
        }

        private static IInventorySlotType Slot(string s) =>
            s == "hand" ? CombatantSlots.Primary() : s == "off" ? CombatantSlots.Secondary() : s == "belt" ? CombatantSlots.Belt() : s == "pack" ? CombatantSlots.Backpack() : throw new UsageException("hand|off|belt|pack");

        private static Entity Item(Entity u, string rx)
        {
            var re = Rx(rx); return Gear.Items(u).FirstOrDefault(i => re.IsMatch(Gear.PathOf(i) ?? "")) ?? throw new UsageException(Tac.Describe(u) + " has no " + rx + ", only " + string.Join(", ", Gear.Items(u).Select(Gear.PathOf)));
        }

        /// <summary>What the grenade's own file asks of this man, without skills.</summary>
        private static float ThrowCost(Entity u, string rx)
        {
            var a = Item(u, rx).Abilities().value.Values.First(); return a.GetPercentageTimeUnitsCost(u.UnmodifiedTimeUnits().Maximum) + a.GetAbsoluteTimeUnitsCost();
        }

        private static ReloadWeaponActParameters Reloading(Entity u)
        {
            Entity gun = Shots.InHand(u);
            Entity clip = Gear.Slot(u, CombatantSlots.Belt()).GetContentsOfInventorySlot().FirstOrDefault(i => i.IsMemberOfAmmo() && gun.IsAmmoCompatible(i)) ?? throw new UsageException(Tac.Describe(u) + " has no clip for " + Tac.ItemText(gun) + " in the belt");
            return new ReloadWeaponActParameters(u, gun, clip);
        }

        private static float Price(World w, Entity u, string[] a, int i, out int next)
        {
            float p; string what = Arg(a, i);
            if (what == "reload") { next = i + 1; p = Reloading(u).FullCost; }
            else if (what == "throw")
            {
                next = i + 2; Entity item = Item(u, Arg(a, i + 1)); Address at = Tac.Where(u);
                Entity floor = Tac.Board(w).GetSlot(at).GetEntities(e => e.HasTaxonomy() && e.Taxonomy().IsA(GroundCombatConstants.TaxonomyConstants.FLOOR)).FirstOrDefault() ?? throw new UsageException("no floor under him");
                var c = ThrowingConflict.Generate(u, floor, item, item.HasSelectedAbility() ? item.SelectedAbility().value : item.Abilities().value.Keys.First()); c.SetTarget(floor, at); c.Compute(); p = c.TimeUnits;
            }
            else if (what == "move")
            {
                next = i + 3; Entity item = Item(u, Arg(a, i + 1)), from = item.Carrier()?.Value ?? throw new UsageException("it lies nowhere");
                p = (u.InventoryMovementTracking() ?? new InventoryMovementTrackingComponent()).CalculateCostOfMove(u, item, from, Gear.Slot(u, Slot(Arg(a, i + 2))));
            }
            else throw new UsageException("reload | throw <item> | move <item> hand|off|belt|pack");
            L.Info("PRICE", Tac.Describe(u) + " " + string.Join(" ", a.Skip(i).Take(next - i)) + ": " + p + " TU"); return _price = p;
        }

        // ---- freeze
        internal static void Tick()
        {
            if (_frozen.Count == 0) return;
            World w = Game.World; if (w == null || Game.Transitioning || !Game.IsTactical(w)) return;
            _frozen.RemoveWhere(u => u.World != w || !u.IsAlive()); if (_frozen.Count == 0) return;
            Entity turn = w.FindTagged<TurnOwnerPlayerTag>(); if (turn == null || turn.Equals(Game.Player(w))) return;
            if (_frozen.Any(Moving)) w.QueueTask(() =>
            {
                Entity now = w.FindTagged<TurnOwnerPlayerTag>(); if (now == null || now.Equals(Game.Player(w))) return;
                foreach (var u in _frozen.Where(Moving).ToList()) u.DeltaTimeUnits(-u.TimeUnits().Value);
            });
        }
        private static bool Moving(Entity u) => u.HasTimeUnits() && u.TimeUnits().Value > 0;

        private sealed class Freezer : MonoBehaviour
        {
            private static Freezer _i; private bool _said;
            internal static void Ensure() { if (_i != null) return; var go = new GameObject("XoAutoTest.Honours"); DontDestroyOnLoad(go); _i = go.AddComponent<Freezer>(); }
            private void Update() { try { Tick(); Scenes.Tick(); } catch (Exception e) { if (!_said) L.Ex("FREEZE", e); _said = true; } }
        }
    }
}
