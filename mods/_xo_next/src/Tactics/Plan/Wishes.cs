namespace XoOverhaul.Tactics.Plan
{
    // The player's choices in the settings screen, laid over tactics.json. All of them at the most = the file as it is.
    public static class Wishes
    {
        // light: the teamwork of 2.2.0: smaller groups, two of them in the fight at a time, and none of them comes to help. ambush, rear: may these plans be drawn?
        // help: a group that hears the others fight comes, and one holds the enemy down while the others go round.
        public static Settings Apply(Settings s, bool light, bool ambush, bool rear, bool help)
        {
            if (light) (s.LinkTiles, s.MaxSize, s.OpeningRounds, s.Parties, s.Apart, s.RearRound, s.HoldRounds, s.Help, s.Careful, s.Together) = (11, 6, 2, 2, 3, 4, 3, false, false, false);
            if (!help) s.Help = s.Together = false;
            if (!ambush) s.Active.Remove(PlanKind.BaitAndAmbush);
            if (!rear) s.Active.Remove(PlanKind.StrikeRear);
            return s;
        }
    }
}
