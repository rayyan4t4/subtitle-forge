# Subtitle Forge

## Generate subtitles, do not just check them

- Use this skill when a narration script needs a timed SRT subtitle file that viewers can actually read.

- Treat existing subtitle tools that only inspect a finished SRT as a last step, not as the workflow: forge the file so the rules pass by construction, then verify.

- Forge from two inputs only: the narration script (plain text, one paragraph per block) and word timings for that exact script.

- Deliver the SRT file itself, plus the checker output showing zero violations. Never deliver an SRT that has not been run through the checker.

## Get the script and the word timings first

- Take the script text exactly as it will be narrated. Do not paraphrase, shorten or clean it up while forging.

- Keep respellings from the script consistent everywhere: if the script writes a name one way for pronunciation (for example "Zaamil"), that exact spelling stays in every cue and is never normalised back.

- Prefer word timings from a Whisper-style JSON export: a list of objects with `word`, `start` and `end` in seconds, one entry per script word, in order.

- Confirm the timing word count matches the script word count before forging. Stop and realign when they differ; never forge against shifted timings.

- Use the even-split fallback only when no real timings exist: pass the total narration duration in seconds and let the forge divide it evenly across the script words. Say plainly in the delivery note that the fallback was used, because its cues follow the text, not the voice.

## Pick the preset before forging

- `youtube` — max 20 CPS, 42 characters per line, 2 lines, minimum duration 0.9s, maximum duration 7s. Default for long-form videos.

- `calm` — max 17 CPS, 42 characters per line, 2 lines, minimum duration 0.9s, maximum duration 7s. Use for slow, serious or documentary narration.

- `shorts` — max 20 CPS, 32 characters per line, 2 lines, minimum duration 0.9s, maximum duration 3.5s. Use for vertical Shorts and Reels.

- Ask which preset applies when the destination is unclear; never guess between long-form and Shorts, because the line length and maximum duration differ.

## Forge, check, iterate

- Run `scripts/forge_srt.py` with the script file, the timings file (or `--duration` for the fallback), the preset and the output path.

- Run `scripts/check_srt.py` on the forged SRT with the same preset.

- Read every reported violation: CPS, line length, line count, duration and overlaps are reported per cue, with a total at the end.

- Re-forge after fixing the cause — a shorter cue, a different split point, corrected timings — and re-check. Iterate until the checker reports 0 violations.

- Never hand-edit the SRT to silence the checker, and never loosen the preset to make a failing file pass. The file changes, the rules do not.

## Split at phrase boundaries, never mid-phrase

- Split cues at sentence punctuation first, then at commas and clause boundaries.

- Never split a cue mid-phrase when a comma or clause boundary exists nearby; move the split to that boundary even if the cue ends up slightly shorter.

- Keep a clause and the words it depends on in the same cue when the limits allow it.

- Let a cue end early at a natural pause rather than filling it to the character limit with the start of the next sentence.

## Match the narration text exactly

- Build every cue from the script words, in script order, with no added, dropped or reordered words.

- Check the finished SRT by joining its cue text back together: it must reproduce the script word for word, punctuation included.

- Fix a mismatch in the script or the timings, never by quietly editing one cue.

## Available connectors

- Use `muse.connector_search` to find other connectors and `muse.skill_search` to find related skills.

- If nothing here fits, look on the web for a maintained API or MCP server and set it up with [Custom Connectors and MCPs](/opt/muse/skills/custom-connector-setup/SKILL.md), or build a custom connector.

## Alternatives for better results

- Re-run the transcription to get real word timings when the even-split fallback produces cues that drift from the voice.

- Switch a dense, fast passage to the `calm` preset's lower CPS only when the user agrees the slower reading speed fits the video.

- Split one long narration into per-scene SRT files when a single file keeps failing on one fast section, then merge the checked files in order.
