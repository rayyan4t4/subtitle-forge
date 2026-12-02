#!/usr/bin/env python3
import argparse, re, sys

PRESETS = {
    "youtube": {"cps": 20.0, "line": 42, "lines": 2, "min_dur": 0.9, "max_dur": 7.0},
    "calm": {"cps": 17.0, "line": 42, "lines": 2, "min_dur": 0.9, "max_dur": 7.0},
    "shorts": {"cps": 20.0, "line": 32, "lines": 2, "min_dur": 0.9, "max_dur": 3.5},
}
TS = re.compile(r"(\d+):(\d+):(\d+),(\d+)\s*-->\s*(\d+):(\d+):(\d+),(\d+)")


def secs(h, m, s, ms):
    return int(h) * 3600 + int(m) * 60 + int(s) + int(ms) / 1000.0


def parse(path):
    raw = open(path, encoding="utf-8").read().replace("\r\n", "\n").strip()
    cues = []
    for block in re.split(r"\n\s*\n", raw):
        lines = [l for l in block.split("\n") if l.strip()]
        if len(lines) < 2:
            continue
        m = TS.search(lines[1] if TS.search(lines[1]) else lines[0])
        if not m:
            continue
        g = m.groups()
        start, end = secs(*g[:4]), secs(*g[4:])
        text_lines = lines[2:] if TS.search(lines[1]) else lines[1:]
        cues.append((start, end, text_lines))
    return cues


def main():
    ap = argparse.ArgumentParser(description="Check an SRT against reading-speed rules.")
    ap.add_argument("srt")
    ap.add_argument("--preset", choices=sorted(PRESETS), default="youtube")
    a = ap.parse_args()
    p = PRESETS[a.preset]
    cues = parse(a.srt)
    total = 0
    prev_end = None
    for i, (s, e, lines) in enumerate(cues, 1):
        problems = []
        dur = e - s
        text = " ".join(lines)
        if dur <= 0:
            problems.append(f"non-positive duration {dur:.2f}s")
        else:
            cps = len(text) / dur
            if cps > p["cps"]:
                problems.append(f"CPS {cps:.1f} > {p['cps']:.0f}")
            if dur < p["min_dur"]:
                problems.append(f"duration {dur:.2f}s < min {p['min_dur']}s")
            if dur > p["max_dur"]:
                problems.append(f"duration {dur:.2f}s > max {p['max_dur']}s")
        if len(lines) > p["lines"]:
            problems.append(f"{len(lines)} lines > max {p['lines']}")
        for ln in lines:
            if len(ln) > p["line"]:
                problems.append(f"line length {len(ln)} > {p['line']}: {ln!r}")
        if prev_end is not None and s < prev_end - 1e-9:
            problems.append(f"overlap: starts {s:.2f}s before previous cue ends {prev_end:.2f}s")
        prev_end = e
        if problems:
            total += len(problems)
            print(f"cue {i} ({s:.2f}s-{e:.2f}s): " + "; ".join(problems))
    print(f"{len(cues)} cues checked, {total} violation(s), preset {a.preset}")
    sys.exit(1 if total else 0)


if __name__ == "__main__":
    main()
