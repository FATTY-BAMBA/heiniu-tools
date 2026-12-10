"""Cut check — listens (and looks) at every cut, so no word is clipped and no cut lands mid-syllable.

usage:  python3 scripts/cutcheck.py edit.json                       # before rendering: every clip's in/out against the SOURCE audio
        python3 scripts/cutcheck.py edit.json --fix                 # … and move each flagged cut to the nearest clean point (writes edit.json)
        python3 scripts/cutcheck.py edit.json --video final.mp4     # after rendering: the OUTPUT audio + picture at every cut (needs final.qa.json)
        python3 scripts/cutcheck.py edit.json --video final.mp4 --fix   # … and fix the source cuts behind any flagged output cut

Before rendering (source audio, per clip):
  · out lands while the voice is still sounding → word ending clipped ("-ts", "-ed", the last 字) → moved later to where the voice has
    died away, never past the next word's start (from words.json)
  · in lands after the voice already started → onset clipped → moved earlier, never into the previous word
  · more than 0.35 s of silence kept at a clip's start or end → dead air → trimmed to 0.06 s before / after the voice
After rendering (output):
  · voice at the very edge of a cut (just before the 15 ms fade-out / after the fade-in) → a word cut off
  · a click (sample jump far above its neighbours) at the cut
  · a flash frame (one frame unlike both neighbours) or no picture change at all where a cut should be
Exit code 1 when anything is left to fix. Writes <edit>.cutcheck.json with every finding.
Run it in a loop of at most 2 rounds (fix → re-render changed beats → check): the beat cache makes a round cheap.
"""
import sys, os, json, argparse, subprocess
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hn_common import resolve_words

SR = 16000; HOP = 0.005; WIN = 0.02                     # 5 ms hop, 20 ms window
PAD_OUT, PAD_IN, DEAD = 0.06, 0.06, 0.35

def pcm(path, sr=SR, start=None, dur=None):
    cmd = ["ffmpeg", "-v", "error"] + (["-ss", f"{start:.3f}"] if start is not None else []) + ["-i", path] + (["-t", f"{dur:.3f}"] if dur else []) + \
          ["-vn", "-ac", "1", "-ar", str(sr), "-f", "s16le", "-"]
    return np.frombuffer(subprocess.run(cmd, capture_output=True).stdout, np.int16).astype(np.float32) / 32768

def envelope(x, sr=SR):
    """dB RMS every 5 ms over 20 ms windows"""
    h, w = int(sr * HOP), int(sr * WIN)
    if len(x) < w: return np.full(1, -90.0)
    n = 1 + (len(x) - w) // h; idx = np.arange(w)[None, :] + h * np.arange(n)[:, None]
    return 20 * np.log10(np.sqrt((x[idx] ** 2).mean(axis=1)) + 1e-5)

class Take:
    def __init__(self, path):
        self.x = pcm(path); self.env = envelope(self.x)
        lo, hi = np.percentile(self.env, 10), np.percentile(self.env, 90)
        self.floor, self.speech = lo, hi
        self.thr = lo + 0.45 * (hi - lo)                    # "voice sounding" above this (breaths and clicks stay below)
    def e(self, a, b):
        """loudest 20 ms window between a and b (seconds)"""
        i, j = max(0, int(a / HOP)), max(int(a / HOP) + 1, int(b / HOP))
        seg = self.env[i:j]; return float(seg.max()) if len(seg) else -90.0
    def loud(self, a, b):
        """voice sounding: above the take's threshold AND within 14 dB of the loudest moment just before
        (in a noisy room the hiss after a word sits near the threshold — the word has still ended)"""
        return self.e(a, b) > max(self.thr, self.e(a - 0.4, a + 0.05) - 14)
    def quiet_after(self, t, limit):
        """first moment ≥ t where 30 ms of quiet starts, before limit"""
        u = t
        while u < limit:
            if not self.loud(u, u + 0.03): return u
            u += HOP
        return None
    def quiet_before(self, t, limit):
        """last moment ≤ t that follows 30 ms of quiet, not before limit"""
        u = t
        while u > limit:
            if not self.loud(u - 0.03, u): return u
            u -= HOP
        return None
    def sustained(self, u): return all(self.loud(u + i * 0.02, u + (i + 1) * 0.02) for i in range(3))   # 60 ms of voice, not a click
    def voice_start(self, a, b):
        u = a
        while u < b:
            if self.sustained(u): return u
            u += HOP
        return None
    def voice_end(self, a, b):
        u = b
        while u > a:
            if self.sustained(u - 0.06): return u
            u -= HOP
        return None

def char_times(words, src):
    """sorted start times of every recognised character / token in a take"""
    base = os.path.basename(src)
    for f in words or []:
        if os.path.basename(f.get("file", "")) == base:
            return sorted(t for ph in f.get("phrases", []) for _, t in ph.get("chars", []))
    return []

def check_clip(k, it, take, ct):
    a, b = float(it["in"]), float(it["out"]); out = []
    nxt = next((t for t in ct if t > b + 0.02), None)          # the next word after the out-point (guard)
    prv = [t for t in ct if t <= a + 0.02]                    # words that start before the in-point
    guard_in = (prv[-2] + 0.12) if len(prv) >= 2 else None    # never reach back into the word before the clipped one
    out_bad = lambda x: take.loud(x - 0.03, x)                # voice in the last 30 ms (the 15 ms fade-out would cut it)
    in_bad = lambda x: take.loud(x - 0.02, x + 0.012)         # voice already sounding as the 12 ms fade-in ends
    if out_bad(b):
        lim = min(b + 0.60, (nxt - 0.03) if nxt else b + 0.60)
        q = take.quiet_after(b, lim); fix = round(q + 0.03, 3) if q is not None else None
        if fix is not None and not out_bad(fix):
            out.append(dict(beat=k, edge="out", at=b, kind="fix", issue="voice still sounding at the cut — word ending clipped", fix=fix))
        elif nxt and abs(b - (nxt - 0.03)) > 0.01 and b < nxt - 0.03 <= b + 0.35:     # only a true word boundary, close by
            out.append(dict(beat=k, edge="out", at=b, kind="fix", issue="cut inside a word (continuous speech) — moved to the word boundary", fix=round(nxt - 0.03, 3)))
        else:
            out.append(dict(beat=k, edge="out", at=b, kind="listen", issue="continuous speech, no pause to cut in — the cut sits on a word boundary; listen once", fix=None))
    if in_bad(a):
        lim = max(a - 0.30, guard_in if guard_in is not None else a - 0.30)
        q = take.quiet_before(a, lim); fix = round(q - 0.03, 3) if q is not None else None
        if fix is not None and not in_bad(fix):
            out.append(dict(beat=k, edge="in", at=a, kind="fix", issue="voice already sounding at the cut — word onset clipped", fix=fix))
        else:
            out.append(dict(beat=k, edge="in", at=a, kind="listen", issue="starts inside continuous speech — listen once", fix=None))
    vs, ve = take.voice_start(a, b), take.voice_end(a, b)        # dead air kept at either end
    if vs is not None and vs - a > DEAD and not any(i["edge"] == "in" for i in out):
        out.append(dict(beat=k, edge="in", at=a, kind="fix", issue=f"{vs - a:.2f}s of silence before the first word", fix=round(vs - PAD_IN, 3)))
    if ve is not None and b - ve > DEAD and not any(i["edge"] == "out" for i in out):
        out.append(dict(beat=k, edge="out", at=b, kind="fix", issue=f"{b - ve:.2f}s of silence after the last word", fix=round(ve + PAD_OUT, 3)))
    return out

def output_check(video, qa, fps):
    x = pcm(video, 48000); env = envelope(x, 48000)
    lo, hi = np.percentile(env, 10), np.percentile(env, 90); thr = lo + 0.45 * (hi - lo)
    def e(a, b): i, j = max(0, int(a / HOP)), max(int(a / HOP) + 1, int(b / HOP)); s = env[i:j]; return float(s.max()) if len(s) else -90.0
    def frames(t, n=4):
        """grey 96×170 frames at t-2/fps … t+1/fps"""
        raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{max(0, t - 2.0 / fps):.4f}", "-i", video, "-frames:v", str(n),
                              "-vf", "scale=96:170,format=gray", "-f", "rawvideo", "-"], capture_output=True).stdout
        return [np.frombuffer(raw[i * 96 * 170:(i + 1) * 96 * 170], np.uint8).astype(np.float32) for i in range(len(raw) // (96 * 170))]
    found = []
    for c in qa.get("cuts", []):
        t = float(c["t"])
        if c.get("prev") and e(t - 0.045, t - 0.016) > thr:
            found.append(dict(beat=c["beat"] - 1, edge="out", t=t, issue="voice right up to the cut (word cut off)"))
        if c.get("next") and e(t, t + 0.004) > thr:                            # voice inside the first 20 ms (the fade-in) = started mid-sound
            found.append(dict(beat=c["beat"], edge="in", t=t, issue="voice right from the cut (onset cut off)"))
        i = int(t * 48000); w = x[max(0, i - 2400):i + 2400]
        if len(w) > 100:
            d = np.abs(np.diff(w)); near = d[2400 - 240:2400 + 240].max() if len(d) > 2640 else 0
            if near > 6 * (np.median(d) + 1e-4) and near > 0.08: found.append(dict(beat=c["beat"], edge="cut", t=t, issue=f"click at the cut ({near:.2f} jump)"))
        f = frames(t)
        if len(f) == 4:
            m = [float(np.abs(f[i + 1] - f[i]).mean()) for i in range(3)]          # changes: (-2→-1), (-1→0), (0→+1)
            if m[1] > 25 and m[2] > 25 and float(np.abs(f[3] - f[1]).mean()) < 0.5 * m[1]:
                found.append(dict(beat=c["beat"], edge="cut", t=t, issue="flash frame right after the cut"))
            if c.get("prev") and c.get("next") and max(m) < 0.6 and c["prev"]["src"] != c["next"]["src"]:
                found.append(dict(beat=c["beat"], edge="cut", t=t, issue="no picture change at a cut between two takes (frozen frame?)"))
    return found

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("spec"); ap.add_argument("--fix", action="store_true"); ap.add_argument("--video")
    a = ap.parse_args()
    raw = json.load(open(a.spec)); sdir = os.path.dirname(os.path.abspath(a.spec)); spec = resolve_words(json.loads(json.dumps(raw)), sdir)
    words = None
    if isinstance(raw.get("words"), str):
        try: words = json.load(open(os.path.join(sdir, raw["words"])))
        except Exception: pass
    takes = {}
    def take(src):
        p = src if os.path.isabs(src) else os.path.join(sdir, src)
        if p not in takes: takes[p] = Take(p)
        return takes[p]
    clips = [(k, it) for k, it in enumerate(spec["timeline"]) if it.get("type", "clip") == "clip" and not it.get("_mute") and it.get("src")]
    report = dict(source=[], output=[])
    for k, it in clips:
        try: report["source"] += check_clip(k, it, take(it["src"]), char_times(words, it["src"]))
        except Exception as e: report["source"].append(dict(beat=k, edge="?", issue=f"could not read audio: {e}", fix=None))
    if a.video:
        qa_path = os.path.splitext(a.video)[0] + ".qa.json"
        qa = json.load(open(qa_path)) if os.path.exists(qa_path) else {}
        if not qa.get("cuts"): print(f"[cutcheck] {qa_path} has no cut list — render with render.py ≥ 2.8 first")
        report["output"] = output_check(a.video, qa, int(spec.get("fps", 30)))
    listen = {(f["beat"], f["edge"]) for f in report["source"] if f.get("kind") == "listen"}
    for f in report["output"]: f["kind"] = "listen" if (f["beat"], f["edge"]) in listen else "fix"   # continuous speech: known, not a failure
    flagged_out = {(f["beat"], f["edge"]) for f in report["output"]}
    todo = [f for f in report["source"] if f.get("fix") is not None and (not a.video or (f["beat"], f["edge"]) in flagged_out)]
    for f in report["source"]: print(f"[source] beat {f['beat'] + 1:02d} {f['edge']:>3} @ {f.get('at', 0):.3f}s — {f['issue']}" + (f"  → {f['fix']:.3f}s" if f.get("fix") is not None else "  (no clean point nearby: check by ear)"))
    for f in report["output"]: print(f"[output] {f['t']:6.2f}s beat {f['beat'] + 1:02d} {f['edge']:>3} — {f['issue']}" + ("  (continuous speech: listen once)" if f["kind"] == "listen" else ""))
    changed = []
    if a.fix and todo:
        for f in todo:
            it = raw["timeline"][f["beat"]]; key = "out" if f["edge"] == "out" else "in"
            if isinstance(it.get(key), (int, float)):                       # word anchors (@…) are left alone: say so instead
                new = f["fix"]
                if key == "out" and new <= float(it["in"]) + 0.2: continue
                if key == "in" and new >= float(it["out"]) - 0.2: continue
                it[key] = round(new, 3); changed.append(f"{f['beat'] + 1}={key} {f['at']:.3f}→{new:.3f}")
        if changed:
            json.dump(raw, open(a.spec, "w"), indent=1, ensure_ascii=False)
            print("[cutcheck] moved: " + " · ".join(changed) + "  → re-render (only these beats re-render)")
    report["moved"] = changed
    json.dump(report, open(os.path.splitext(a.spec)[0] + ".cutcheck.json", "w"), indent=1, ensure_ascii=False)
    left = [f for f in report["source"] if f.get("kind") == "fix" and not a.fix] + ([f for f in report["output"] if f["kind"] == "fix"] if not changed else [])
    if changed: print("[cutcheck] re-render, then run this again (round 2 is the last: report what is still flagged)")
    elif not left: print("[cutcheck] ✓ every cut is clean" + (" (listen once to the cuts marked above)" if any(f.get("kind") == "listen" for f in report["source"]) else ""))
    sys.exit(1 if left else 0)

if __name__ == "__main__":
    main()
