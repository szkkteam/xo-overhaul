using System;

namespace XoOverhaul.SpawnOrder
{
    // How many come, without any game type (Options/Tests). Our files hold crews of 1.75 and reinforcements of 1.5 times the plain game's;
    // times = the player's choice for the crew, so 1.75 leaves both as they are and 1 is the plain game again.
    internal static class Numbers
    {
        internal static int Crew(int ordered, float times) =>
            ordered <= 0 ? 0 : Math.Max(1, (int)Math.Round(ordered * times / Options.Option.CREW, MidpointRounding.AwayFromZero));

        // By chance on top, whole men, every number from 0 to `most` (a share) as likely as the next. dice: 0 to below 1.
        internal static int Extra(int crew, float most, double dice) => crew <= 0 ? 0 : (int)(dice * ((int)(crew * most + 0.001f) + 1));

        // Waves are small, so the part of a man that is left over is a chance: over many waves the number is right. At least one comes.
        internal static int Wave(int ordered, float times, double dice)
        {
            if (ordered <= 0) return 0;
            double wanted = ordered * (1 + (times - 1) * (Options.Option.WAVE - 1) / (Options.Option.CREW - 1)) / Options.Option.WAVE + 0.0001;
            int whole = (int)wanted;
            return Math.Max(1, whole + (wanted - whole > 0.001 && dice < wanted - whole ? 1 : 0));
        }
    }
}
