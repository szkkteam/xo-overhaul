---
name: debug-mod
description: Playbook for when a mod misbehaves in game — doesn't appear in the Mods menu, has no effect, wrong numbers, missing text, crash or error on load. Reproduce from logs, isolate, fix, redeploy, then run the learn skill.
---

# Debug a mod

1. **Get the symptom precisely** from the user (one question max): not in Mods menu / enabled but no effect / partly works / crash or error popup / text wrong. Which save (new campaign or existing)?
2. **Static check:** `python tools/x2.py status` and `python tools/x2.py validate <name>`. STALE → redeploy first and ask the user to retest.
3. **Logs:** send a `scout` to run `python tools/x2.py log` (and `--all` if empty) and report only lines about this mod, `[Mod]`, `[JsonPatch]`, `fsResult`, `ContentRuntimeException`, "produced the following errors".
   - Logs empty but the mod has no effect → the default level hides warnings. Ask the user: "OK to raise the game's log level to WARN? (edits one config file in the install; Steam verify restores it)". On yes: `python tools/x2.py logging warn`, user replays once, re-read logs.
4. **Common causes, by symptom:**
   | Symptom | Check |
   |---|---|
   | not in Mods menu | deployed folder exists (`x2.py paths` → game Mods); manifest JSON valid; UID unique |
   | no effect | mod ticked + Apply Changes + game restarted; patch selector matches exactly one element (`show` the target); target path exact & lowercase; stat actually lives in a different file (Parent chain / strategy vs ground-combat side); another mod earlier in load order overrides the same file |
   | new item missing | unlock path (research already done in this save?); strategy template present; unlock refs use the exact file path |
   | wrong/missing text | LocalizableGUID still present (pulls vanilla text) or removed where needed |
   | crash/error on load | JSON shape vs vanilla peer (wrapper `$t`, `_components` structure), circular Parent |
5. **Isolate** when unclear: make the smallest version (one op / one component), deploy, ask the user to check.
6. **Fix → validate → deploy →** tell the user exactly what to retest.
7. **Learn:** run the `learn` skill — this was a failure, and the playbook or validator that let it through must be updated.
