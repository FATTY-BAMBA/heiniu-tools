"""Pack words.json into takes_packed.md — one small page Claude reads to pick takes, instead of the full per-character JSON.

usage:  python3 scripts/pack_takes.py words.json [--out takes_packed.md]
        (transcribe.py writes it automatically next to words.json)

Every spoken line gets an id (A3 = take A, line 3), its source times, the pause before it, and flags:
  ↺B2   says the same thing as an earlier line (a retake) — keep the cleanest one
  ✂     false start: the next line in the same take starts the same way
  ~     filler words (嗯 / 呃 / um / uh …)
Times are source seconds, ready for edit.json "in" / "out". The full per-character timing stays in words.json for
captions and @word anchors.
"""
import sys, os, json, re, argparse, difflib

FILLERS = ["嗯", "呃", "欸", "那個", "就是說", "然後然後", "um", "uh", "erm", "like,", "you know"]
def norm(s): return re.sub(r"[\s，。！？、,.!?；;：:\"'「」…—-]+", "", s.lower())

def pack(words, out_path=None):
    takes, lines, out = [], [], []
    for ti, f in enumerate(words):
        tag = chr(65 + ti) if ti < 26 else f"T{ti + 1}"
        ph = [p for p in f.get("phrases", []) if p.get("text", "").strip()]
        takes.append((tag, f.get("file", "?"), ph))
    total = sum((ph[-1]["end"] if ph else 0) for _, _, ph in takes)
    out.append(f"# Takes — {len(takes)} file{'s' if len(takes) != 1 else ''} · {total:.1f} s of speech span · {sum(len(p) for _, _, p in takes)} lines")
    out.append("Source seconds (use them as in/out). ⏸ = pause before the line. ↺X = same words as line X (a retake: keep the cleanest). "
               "✂ = false start (the next line restarts it). ~ = filler words.\n")
    seen = []                                                                  # (id, normalised text, take, start)
    for tag, path, ph in takes:
        span = ph[-1]["end"] if ph else 0
        out.append(f"## {tag} · {os.path.basename(path)} · {span:.1f} s")
        for i, p in enumerate(ph):
            lid = f"{tag}{i + 1}"; n = norm(p["text"]); flags = []
            gap = p["start"] - (ph[i - 1]["end"] if i else 0.0)
            best = max(((difflib.SequenceMatcher(None, n, m).ratio(), sid) for sid, m, tk, st in seen      # a retake in the same take comes soon after
                        if len(m) >= 3 and len(n) >= 3 and (tk != tag or p["start"] - st < 12)), default=(0, None))
            if best[0] >= 0.6: flags.append(f"↺{best[1]}")
            if i + 1 < len(ph):
                nx = norm(ph[i + 1]["text"])
                if len(n) >= 2 and len(nx) > len(n) and (nx.startswith(n) or difflib.SequenceMatcher(None, n, nx[:len(n)]).ratio() >= 0.75): flags.append("✂")
            if any(fl in p["text"].lower() for fl in FILLERS): flags.append("~")
            out.append(f"{lid:<4} {p['start']:6.2f}–{p['end']:6.2f}  {'⏸%.1f' % gap if gap >= 0.4 else '    '}  {p['text']}" + (f"   {' '.join(flags)}" if flags else ""))
            seen.append((lid, n, tag, p["start"]))
        out.append("")
    md = "\n".join(out)
    if out_path: open(out_path, "w", encoding="utf-8").write(md)
    return md

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("words"); ap.add_argument("--out")
    a = ap.parse_args()
    dst = a.out or os.path.join(os.path.dirname(os.path.abspath(a.words)), "takes_packed.md")
    md = pack(json.load(open(a.words, encoding="utf-8")), dst)
    print(md); print("→", dst, f"({len(md.encode('utf-8')) / 1024:.1f} KB)")
