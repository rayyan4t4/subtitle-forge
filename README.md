# Subtitle Forge

An agent skill that **generates** a timed, readable SRT subtitle file from a narration script and word timings — instead of checking a finished file after the damage is done.

## The problem

Most subtitle tools are checkers. TypographyEdit, FilmScribe and similar tools inspect an SRT you already made and report that cue 14 flashes by at 38 characters per second, cue 22 has three lines, and cue 31 lasts half a second. You then re-split, re-time and re-export by hand — for every flagged cue, on every video.

Fast, unreadable subtitles are a generation problem, not a checking problem. By the time a checker complains, the cues were already built wrong.

## How this is better

Subtitle Forge builds the SRT so the reading-speed rules pass **by construction**:

- Cues are grouped from the script words and their real timings (Whisper-style JSON), respecting max characters per second, characters per line, line count, and minimum/maximum cue duration on every single cue.
- Splits happen at phrase boundaries first — sentence punctuation, then commas and clause boundaries — never mid-phrase when a boundary exists nearby.
- A cue's end is extended into the pause that follows it when that is what brings its CPS inside the limit.
- The cue text is script-derived and word-for-word identical to the narration, including pronunciation respellings (write "Zaamil" in the script, get "Zaamil" in every cue).
- A bundled checker then verifies the result, and the workflow iterates until it reports **0 violations**.

No word timings? An even-split fallback divides a total duration across the script words so you still get a valid, rule-passing file.

## Presets

| Preset | Max CPS | Chars/line | Lines | Min duration | Max duration |
|---|---|---|---|---|---|
| `youtube` | 20 | 42 | 2 | 0.9s | 7s |
| `calm` | 17 | 42 | 2 | 0.9s | 7s |
| `shorts` | 20 | 32 | 2 | 0.9s | 3.5s |

## Usage

```bash
# 1. (example) generate word timings for the sample script
python3 examples/make_timings.py examples/script.txt examples/timings.json

# 2. forge a CPS-safe SRT
python3 scripts/forge_srt.py --script examples/script.txt \
    --timings examples/timings.json --preset youtube --out out.srt

# fallback when you have no timings, only a total duration in seconds
python3 scripts/forge_srt.py --script examples/script.txt \
    --duration 62 --preset youtube --out out.srt

# 3. verify — exit code 1 and a per-cue report if anything violates
python3 scripts/check_srt.py out.srt --preset youtube
```

Both scripts are Python 3 standard library only. Timings input is a JSON list of `{"word", "start", "end"}` objects in seconds — the shape Whisper exports use.

Made for video creators, including Roman Urdu / Hinglish narration channels where narration scripts carry pronunciation respellings that must survive into the subtitles unchanged.

## Keywords

subtitles, srt generator, captions, characters per second, CPS, youtube subtitles, subtitle timing, whisper timings, video captions, agent skill
