> **Since code 1.22.0 (2026-12-29) this is history.** User: "trait system is overpowered. I'm thinking about removing it. Instead: medal system overhaul. 2 or max 3 option for each medal. Unique traits and stat boosts." Tracks and skills are gone; every medal and award gives about 3 points and one ability the player picks. The table of today: `mods/_xo_next/assembly/common/medals.json`, in words in the mod's README; how it works: NOTES.md, "Medals, awards, abilities". Ideas came from the XCOM games (Close and Personal, Executioner, Will to Survive, Lone Wolf, Untouchable, ...); left out: concealment and anything psionic.

# Medals with traits and abilities (slice 4)

User idea, 2026-12-22: "giving unique traits and abilities for soldiers, some stats only, cheap medals small stat bonus stronger medals more and some medals unique abilities … these abilities shall be human like abilities. For example: mind shield with morale boost, take back the control over a mindcontrolled soldier, jump, sprint to your life like adding 50% moving speed if the soldier did not shoot, things like this." The user left the picking to us.

**Rules**
- Medals the whole squad earns by taking part give small stats. Medals for a personal deed give the abilities, so abilities stay rare and tell a story.
- Human abilities only: nerve, legs, voice, hands. Nothing psionic, nothing alien (that is what mutations are for).
- An ability helps in one situation; it is not a permanent flat bonus on top of the stats.
- No new button if it can be avoided: abilities trigger on their own in the described situation, with a floating text, so the player sees them work.
- The medal's own text says exactly what it does.

## Vanilla medals (vanilla gives +1 to all attributes for each)

| Medal | Earned by [V] | Class | Stats | Ability |
|---|---|---|---|---|
| Award for Bravery | UFO crash site | cheap | +2 Reflexes, +1 Accuracy | – |
| Award for Courage | terror site | cheap | +3 Bravery, +1 TU | – |
| Golden Star | 5 career kills | cheap | +3 Accuracy, +1 Reflexes | – |
| Award for Valor | alien base | middle | +3 Strength, +3 HP, +2 Bravery | – |
| Distinguished Service | 10 missions | strong | +2 TU, +3 Strength | **Leap:** climbing and vaulting cost half the TU |
| Crimson Heart | over 30 damage in one mission and alive | strong | +5 HP | **Run For Your Life:** +50 % movement in a turn while the soldier has not fired; the first shot ends it |
| Crux Solaris | 4 or more kills in one mission | strong | +4 Accuracy | **In the Zone:** the first kill of each turn gives back 15 TU |
| Gallantry Citation | over 50 % team casualties | top | +5 Bravery | **Unbroken:** cannot panic, strong resistance to mind attacks, and comrades within 6 tiles get +15 Bravery while the soldier is standing |

## New awards (ours, stored in the soldier's History, never as a new medal type in the save)

| Award | Earned by | Class | Stats | Ability |
|---|---|---|---|---|
| Clear Mind Citation | was mind-controlled and survived the mission, or killed an alien that was controlling a comrade | top | +4 Bravery | **Snap Out Of It:** once per mission, a mind-controlled comrade within 5 tiles and in sight comes back at the start of our turn |
| Guardian Angel | treated 3 wounded comrades in one mission | strong | +2 TU, +2 Bravery | **On Your Feet:** once per mission, an unconscious comrade next to the soldier wakes up at the start of our turn with half TU |

## For the engineer
- Stats: one time, at the award, the way vanilla applies medals (`docs/code-hooks.md` §3). Medals earned before the mod keep vanilla's stats; their abilities work, because an ability asks "does the soldier have this medal?".
- Abilities belong to human soldiers only, never to vehicles, and do nothing while the owner is stunned, dead or mind-controlled.
- `medals.json` holds all numbers; switch `medals` in `modules.json`. Off = vanilla medals.
- Run For Your Life must not combine into something absurd with Buzzard, stims and Light Foot: cap the total movement gain at +75 %.
- Trace each ability first. If one cannot be done safely without the game, replace it with the simplest human ability that fits the same deed and say so.
