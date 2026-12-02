#!/usr/bin/env python3
import json, random, sys

def main():
    script_path = sys.argv[1] if len(sys.argv) > 1 else "script.txt"
    out_path = sys.argv[2] if len(sys.argv) > 2 else "timings.json"
    words = open(script_path, encoding="utf-8").read().split()
    rng = random.Random(42)
    timings, t = [], 0.0
    for w in words:
        dur = (1 / 2.4) * rng.uniform(0.82, 1.18)
        gap = rng.uniform(0.01, 0.05)
        if w.endswith((".", "!", "?")):
            gap += 0.35
        elif w.endswith((",", ";", ":")):
            gap += 0.15
        timings.append({"word": w, "start": round(t, 3), "end": round(t + dur, 3)})
        t += dur + gap
    json.dump(timings, open(out_path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"wrote {len(timings)} timings, total {t:.1f}s, to {out_path}")

if __name__ == "__main__":
    main()
