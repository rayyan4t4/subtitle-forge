#!/usr/bin/env python3
import argparse, json, re, sys

PRESETS = {
    "youtube": {"cps": 20.0, "line": 42, "lines": 2, "min_dur": 0.9, "max_dur": 7.0},
    "calm": {"cps": 17.0, "line": 42, "lines": 2, "min_dur": 0.9, "max_dur": 7.0},
    "shorts": {"cps": 20.0, "line": 32, "lines": 2, "min_dur": 0.9, "max_dur": 3.5},
}
SENT_END = (".", "!", "?", "…")
CLAUSE_END = (",", ";", ":", "—")


def fmt(t):
    t = max(0.0, t)
    ms = int(round(t * 1000))
    h, ms = divmod(ms, 3600000)
    m, ms = divmod(ms, 60000)
    s, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def wrap(words, line_len, max_lines):
    lines, cur = [], ""
    for w in words:
        trial = w if not cur else cur + " " + w
        if len(trial) <= line_len:
            cur = trial
        else:
            if cur:
                lines.append(cur)
            cur = w
            if len(cur) > line_len:
                return None
    if cur:
        lines.append(cur)
    return lines if len(lines) <= max_lines else None


def split_phrases(words):
    phrases, cur = [], []
    for w in words:
        cur.append(w)
        if w.endswith(SENT_END) or w.endswith(CLAUSE_END):
            phrases.append(cur)
            cur = []
    if cur:
        phrases.append(cur)
    return phrases


def cue_text(idxs, words):
    return " ".join(words[i] for i in idxs)


def fits(idxs, words, starts, ends, nxt_start, p):
    text = cue_text(idxs, words)
    if wrap(text.split(), p["line"], p["lines"]) is None:
        return False
    start = starts[idxs[0]]
    raw_end = ends[idxs[-1]]
    if raw_end - start > p["max_dur"]:
        return False
    limit = start + p["max_dur"]
    if nxt_start is not None:
        limit = min(limit, nxt_start)
    eff_end = max(raw_end, min(limit, start + max(p["min_dur"], len(text) / p["cps"])))
    dur = eff_end - start
    if dur <= 0:
        return False
    return len(text) / dur <= p["cps"] + 1e-9


def build_cues(words, starts, ends, p):
    n = len(words)
    phrases = split_phrases(words)
    units = []
    pos = 0
    for ph in phrases:
        units.append(list(range(pos, pos + len(ph))))
        pos += len(ph)
    cues = []
    i = 0
    flat = [idx for u in units for idx in u]
    ui = 0
    while ui < len(units):
        cue = []
        while ui < len(units):
            cand = cue + units[ui]
            nxt = starts[flat[flat.index(cand[-1]) + 1]] if flat.index(cand[-1]) + 1 < n else None
            if cue and not fits(cand, words, starts, ends, nxt, p):
                break
            if not cue and not fits(cand, words, starts, ends, nxt, p):
                cue = split_long(units[ui], words, starts, ends, p, cues)
                ui += 1
                cand = None
                break
            cue = cand
            ui += 1
            if words[cue[-1]].endswith(SENT_END) and ends[cue[-1]] - starts[cue[0]] >= 1.2:
                break
        if cue:
            cues.append(cue)
    return cues


def split_long(unit, words, starts, ends, p, cues):
    cue = []
    for k, idx in enumerate(unit):
        nxt = ends[idx + 1] if False else None
        cand = cue + [idx]
        nxt_start = starts[idx + 1] if idx + 1 < len(words) else None
        if cue and not fits(cand, words, starts, ends, nxt_start, p):
            cues.append(cue)
            cue = [idx]
        else:
            cue = cand
    return cue


def fix_short(cues, words, starts, ends, p):
    for _ in range(50):
        bad = None
        for i, idxs in enumerate(cues):
            start = starts[idxs[0]]
            limit = start + p["max_dur"]
            if i + 1 < len(cues):
                limit = min(limit, starts[cues[i + 1][0]])
            if limit - start < p["min_dur"] - 1e-9:
                bad = i
                break
        if bad is None:
            return cues
        i = bad
        if i + 1 >= len(cues):
            return cues
        nxt = cues[i + 1]
        after = starts[nxt[1]] if len(nxt) > 1 else None
        cand = cues[i] + [nxt[0]]
        if fits(cand, words, starts, ends, after, p):
            cues[i] = cand
            cues[i + 1] = nxt[1:]
            if not cues[i + 1]:
                del cues[i + 1]
            continue
        merged = cues[i] + nxt
        nxt2 = starts[cues[i + 2][0]] if i + 2 < len(cues) else None
        if fits(merged, words, starts, ends, nxt2, p):
            cues[i] = merged
            del cues[i + 1]
            continue
        return cues
    return cues


def finalize(cues, words, starts, ends, p):
    out = []
    n = len(words)
    for ci, idxs in enumerate(cues):
        start = starts[idxs[0]]
        raw_end = ends[idxs[-1]]
        nxt_start = starts[cues[ci + 1][0]] if ci + 1 < len(cues) else None
        limit = start + p["max_dur"]
        if nxt_start is not None:
            limit = min(limit, nxt_start)
        text = cue_text(idxs, words)
        need = max(p["min_dur"] + 0.05, len(text) / p["cps"])
        end = max(raw_end, min(limit, start + need))
        if end <= start:
            end = start + 0.1
        out.append((start, end, text))
    return out


def repair(out, words, p):
    changed = True
    rounds = 0
    while changed and rounds < 20:
        changed = False
        rounds += 1
        merged = []
        i = 0
        while i < len(out):
            s, e, t = out[i]
            dur = e - s
            bad = dur < p["min_dur"] - 1e-9 or len(t) / max(dur, 1e-9) > p["cps"] + 1e-9
            if bad and i + 1 < len(out):
                s2, e2, t2 = out[i + 1]
                nt = t + " " + t2
                if wrap(nt.split(), p["line"], p["lines"]) is not None and e2 - s <= p["max_dur"]:
                    merged.append((s, e2, nt))
                    i += 2
                    changed = True
                    continue
            merged.append(out[i])
            i += 1
        out = merged
        split = []
        for s, e, t in out:
            dur = e - s
            if len(t) / max(dur, 1e-9) > p["cps"] + 1e-9 and len(t.split()) > 1:
                ws = t.split()
                best = None
                for k in range(1, len(ws)):
                    if ws[k - 1].endswith(CLAUSE_END + SENT_END):
                        best = k
                cut = best if best else len(ws) // 2
                left, right = " ".join(ws[:cut]), " ".join(ws[cut:])
                mid = s + dur * (len(left) / max(len(t), 1))
                mid = min(max(mid, s + 0.1), e - 0.1)
                split.append((s, mid, left))
                split.append((mid, e, right))
                changed = True
            else:
                split.append((s, e, t))
        out = split
    return out


def main():
    ap = argparse.ArgumentParser(description="Forge a CPS-safe SRT from a script and word timings.")
    ap.add_argument("--script", required=True)
    ap.add_argument("--timings")
    ap.add_argument("--duration", type=float)
    ap.add_argument("--preset", choices=sorted(PRESETS), default="youtube")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    p = PRESETS[a.preset]
    script = open(a.script, encoding="utf-8").read().strip()
    words = script.split()
    if not words:
        sys.exit("script is empty")
    if a.timings:
        data = json.load(open(a.timings, encoding="utf-8"))
        if len(data) != len(words):
            sys.exit(f"timing count {len(data)} != script word count {len(words)}")
        starts = [float(d["start"]) for d in data]
        ends = [float(d["end"]) for d in data]
    elif a.duration:
        step = a.duration / len(words)
        starts = [i * step for i in range(len(words))]
        ends = [(i + 1) * step for i in range(len(words))]
    else:
        sys.exit("provide --timings or --duration")
    cues = build_cues(words, starts, ends, p)
    cues = fix_short(cues, words, starts, ends, p)
    out = finalize(cues, words, starts, ends, p)
    out = repair(out, words, p)
    blocks = []
    for i, (s, e, t) in enumerate(out, 1):
        lines = wrap(t.split(), p["line"], p["lines"]) or [t]
        blocks.append(f"{i}\n{fmt(s)} --> {fmt(e)}\n" + "\n".join(lines))
    open(a.out, "w", encoding="utf-8").write("\n\n".join(blocks) + "\n")
    print(f"wrote {len(out)} cues to {a.out} (preset {a.preset})")


if __name__ == "__main__":
    main()
