"""The Reveal — what the room needs to SHOW the edit instead of describing it (storyboard.py calls build()).

  map       edited time ↔ the same words in the original take (Hold R → ORIGINAL TAKE · same moment)
  raw       a small video of the original takes (full frame, original audio, natural pauses), the source of Hold R
  decisions every editing decision with its time on the output — flashed as tags during the first watch
  receipt   measured facts only (takes picked, seconds cut, reframes, visuals, payoff moved, longest still picture)
  biggest   up to 4 before/after pairs: the original frame at the same moment vs. the edited frame

Every number comes from edit.json, words.json, qa.json or pacing.py. Nothing is estimated."""
import os, json, base64, subprocess, tempfile
from hn_common import expand_timeline, teaser_cfg, teaser_frames, end_frames, probe
import pacing as PACE

PAD = 0.5                       # seconds of the original take kept around each used line (the pauses that were cut)
RW, RH = 360, 640               # raw preview size (portrait player; landscape takes are letterboxed so the crop is visible)

TAGS = {  # kind → (zh, en, weight for "biggest changes")
    "teaser": ("先看結果", "RESULT FIRST", 10), "cutaway": ("證據畫面", "PROOF ADDED", 9), "phone": ("證據放進手機", "PROOF IN A PHONE", 8),
    "diagram": ("流程圖", "DIAGRAM", 7), "checklist": ("打勾清單", "CHECKLIST", 6), "chart": ("圖表", "CHART", 6), "show": ("圖卡", "PICTURE CARD", 6),
    "ui": ("介面卡片", "UI CARD", 5), "cta": ("留言結尾", "COMMENT ENDING", 5), "bigwords": ("頭後面的大字", "BIG WORD", 5), "headlines": ("標題牆", "HEADLINES", 5),
    "bubbles": ("對話泡泡", "CHAT BUBBLES", 4), "prompts": ("指令框", "PROMPT BOX", 4), "bg": ("換背景", "NEW BACKGROUND", 4),
    "punch": ("推近", "PUNCH-IN", 2), "zoom_in": ("穿越轉場", "ZOOM TRANSITION", 2), "whip_in": ("甩鏡轉場", "WHIP TRANSITION", 2),
    "reframe": ("換鏡", "REFRAME", 1), "cut": ("剪掉", "CUT", 1), "speed": ("語速", "PACE", 1), "loop": ("無縫循環", "SEAMLESS LOOP", 3),
}
FIELDS = ("start", "at", "show", "from")

def _first_time(v, default):
    x = v[0] if isinstance(v, list) and v else v
    if isinstance(x, dict):
        for f in FIELDS:
            if isinstance(x.get(f), (int, float)): return float(x[f])
    return default

def _dur(path):
    try: return float(probe(path)["format"]["duration"])
    except Exception: return 0.0

def _chars(spec, D):
    wp = spec.get("words")
    if not wp: return {}, 0
    from hn_common import load_chars
    p = wp if os.path.isabs(wp) else os.path.join(D, wp)
    try: return load_chars(p), len(json.load(open(p)))
    except Exception: return {}, 0

def build(spec, D, video_path=None, qa=None, fps=30, want_media=True):
    P = lambda p: p if os.path.isabs(p) else os.path.join(D, p)
    qa = qa or {}; k0 = float(spec.get("speed", 1.0))
    off = teaser_frames(spec, fps) / fps; tz = teaser_cfg(spec)
    # ---- 1. pieces on the output timeline (same frame maths as render.py / storyboard.py) ----
    pieces, t = [], 0.0
    for pc in expand_timeline(spec["timeline"], k0):
        kind = pc.get("type", "clip")
        if kind == "clip":
            a0, b0, k = float(pc["in"]), float(pc["out"]), float(pc.get("speed", k0))
            N = max(1, round((b0 - a0) / k * fps)); dur = N / fps
            pieces.append(dict(beat=pc["_beat"], src=pc["src"], a0=a0, b0=b0, keff=(b0 - a0) / dur, m0=t, m1=t + dur, item=pc))
        else:
            dur = round(float(pc.get("dur", 1.4 if kind == "cover" else 1.0 if kind == "freeze" else 2.625)) * fps) / fps
        t += dur
    main_total = t
    def main_of(bi, src_t):                                    # source time inside beat bi → main-timeline time
        for p in pieces:
            if p["beat"] == bi and p["a0"] - 1e-3 <= src_t <= p["b0"] + 1e-3: return p["m0"] + (src_t - p["a0"]) / p["keff"]
        ps = [p for p in pieces if p["beat"] == bi]
        return ps[0]["m0"] if ps else 0.0

    # ---- 2. raw preview: the original takes around each used line, full frame, original sound ----
    segs, raw_t = [], 0.0
    for p in pieces:
        fd = _dur(P(p["src"])) or p["b0"] + PAD
        s0, s1 = max(0.0, p["a0"] - PAD), min(fd, p["b0"] + PAD)
        segs.append(dict(p, s0=s0, s1=s1, r0=raw_t)); raw_t += s1 - s0
    raw_uri = ""
    if want_media and segs:
        tmp = tempfile.mkdtemp(); lst = os.path.join(tmp, "l.txt")
        with open(lst, "w") as fo:
            for j, s in enumerate(segs):
                o = os.path.join(tmp, f"r{j}.mp4")
                subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{s['s0']:.3f}", "-i", P(s["src"]), "-t", f"{s['s1'] - s['s0']:.3f}",
                                "-vf", f"scale={RW}:{RH}:force_original_aspect_ratio=decrease,pad={RW}:{RH}:(ow-iw)/2:(oh-ih)/2:color=black,fps=30,format=yuv420p",
                                "-c:v", "libx264", "-preset", "veryfast", "-crf", "30", "-g", "15", "-profile:v", "main",
                                "-c:a", "aac", "-b:a", "80k", "-ar", "48000", "-ac", "2", o], check=True)
                fo.write(f"file '{o}'\n")
        out = os.path.join(tmp, "raw.mp4")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", "-movflags", "+faststart", out], check=True)
        raw_uri = "data:video/mp4;base64," + base64.b64encode(open(out, "rb").read()).decode()
    # output-time map: [o0, o1, r0(raw time at o0), rate(raw s per output s), beat]
    M = []
    for s in segs:
        M.append([round(off + s["m0"], 3), round(off + s["m1"], 3), round(s["r0"] + (s["a0"] - s["s0"]), 3), round(s["keff"], 4), s["beat"]])
    if tz:                                                    # the teaser at 0:00 is a moment from later — map it there
        ta = None
        for s in segs:
            tzv = s["item"].get("teaser")
            if tzv:
                ta = main_of(s["beat"], float(tzv["at"])) if isinstance(tzv, dict) and isinstance(tzv.get("at"), (int, float)) else max(s["m0"], s["m1"] - float(tz["dur"]))
                break
        span = (qa.get("teaser") or {}).get("span")
        if span:
            try: ta = float(span.split("–")[0])
            except Exception: pass
        if ta is not None:
            s = next((x for x in segs if x["m0"] - 1e-3 <= ta < x["m1"]), segs[-1])
            M.insert(0, [0.0, round(float(tz["dur"]), 3), round(s["r0"] + (s["a0"] - s["s0"]) + (ta - s["m0"]) * s["keff"], 3), round(s["keff"], 4), s["beat"]])
            M.insert(1, [round(float(tz["dur"]), 3), round(off, 3), round(segs[0]["r0"] + (segs[0]["a0"] - segs[0]["s0"]), 3), 0.0, segs[0]["beat"]])
    # ---- 3. decisions on the output timeline ----
    dec = []
    def add(kind, t_out, beat, extra_zh="", extra_en=""):
        zh, en, w = TAGS[kind]; dec.append(dict(t=round(t_out, 2), kind=kind, beat=beat + 1, zh=zh + extra_zh, en=en + extra_en, w=w))
    if tz: add("teaser", 0.0, M[0][4] if M else 0)
    seen_beat = set()
    for s in segs:
        it, bi = s["item"], s["beat"]
        if bi in seen_beat: continue
        seen_beat.add(bi)
        b_start = off + s["m0"]
        for kind in ("cutaway", "phone", "diagram", "checklist", "chart", "show", "ui", "cta", "bigwords", "headlines", "bubbles", "prompts", "bg", "punch"):
            v = it.get(kind)
            if not v: continue
            for x in (v if isinstance(v, list) else [v]):
                st = _first_time(x, s["a0"])
                add(kind, off + main_of(bi, st), bi)
                if kind in ("punch",): break                  # one tag per beat for small moves
        for kind in ("zoom_in", "whip_in"):
            if it.get(kind): add(kind, b_start, bi)
    if abs(k0 - 1.0) > 1e-3 and segs: add("speed", off + segs[0]["m0"] + 0.4, segs[0]["beat"], f" {k0:g}×", f" {k0:g}×")
    for cam in (qa.get("cameras") or [])[1:]:
        try: tc = float(cam.split("s")[0])
        except Exception: continue
        bi = next((s["beat"] for s in segs if s["m0"] - 1e-3 <= tc < s["m1"]), 0); add("reframe", off + tc, bi)
    # cuts between takes: what was removed around each join (setup, silence, the rest of the take)
    for s_prev, s_next in zip(segs, segs[1:]):
        if s_prev["src"] == s_next["src"] and abs(s_prev["b0"] - s_next["a0"]) < 1e-3: continue
        fd = _dur(P(s_prev["src"]))
        gone = (max(0.0, fd - s_prev["b0"]) if s_prev["src"] != s_next["src"] else max(0.0, s_next["a0"] - s_prev["b0"])) + (s_next["a0"] if s_prev["src"] != s_next["src"] else 0.0)
        if gone >= 0.3: add("cut", off + s_next["m0"], s_next["beat"], f" {gone:.1f} 秒", f" {gone:.1f}s")
    if spec.get("loop") or spec.get("rewind"): add("loop", max(0.0, off + main_total - 1.2), segs[-1]["beat"] if segs else 0)
    dec.sort(key=lambda d: d["t"])
    # ---- 4. receipt: measured facts ----
    chars, n_takes = _chars(spec, D)
    used = []
    for s in segs:
        if s["src"] not in used: used.append(s["src"])
    used_s = sum(s["b0"] - s["a0"] for s in segs)
    takes_s = sum(_dur(P(f)) for f in used)
    silence, flubs = 0.0, 0
    for f in used:                                             # inside the used takes: what was cut, and was anyone speaking there?
        fd = _dur(P(f)); keep = sorted((s["a0"], s["b0"]) for s in segs if s["src"] == f)
        gaps, cur = [], 0.0
        for a_, b_ in keep:
            if a_ > cur: gaps.append((cur, a_))
            cur = max(cur, b_)
        if cur < fd: gaps.append((cur, fd))
        cs = [ct for _, ct in chars.get(os.path.basename(f), [])]
        for g0, g1 in gaps:
            spoken = [ct for ct in cs if g0 <= ct < g1]
            if spoken: flubs += 1
            silence += (g1 - g0)
    saved_speed = sum((s["b0"] - s["a0"]) - (s["m1"] - s["m0"]) for s in segs)
    pace = PACE.analyze(spec, fps)
    vis = [d for d in dec if d["kind"] in ("cutaway", "phone", "diagram", "checklist", "chart", "show", "ui", "cta", "headlines", "bubbles", "prompts", "bg")]
    proofs = [d for d in dec if d["kind"] in ("cutaway", "phone")]
    R = []
    total_out = off + main_total + end_frames(spec, fps) / fps
    if n_takes and n_takes > len(used):
        R.append(dict(k="takes", zh=f"從 {n_takes} 條素材挑出 {len(used)} 條", en=f"{len(used)} takes picked from {n_takes}"))
    if takes_s - used_s >= 0.5:
        R.append(dict(k="cut", zh=f"剪掉 {takes_s - used_s:.1f} 秒準備動作和停頓" + (f"（含 {flubs} 段沒用的句子）" if flubs else ""),
                      en=f"{takes_s - used_s:.1f}s of setup and pauses cut" + (f" (incl. {flubs} unused line{'s' if flubs > 1 else ''})" if flubs else "")))
    if saved_speed >= 0.3: R.append(dict(k="speed", zh=f"語速 {k0:g}×，再省 {saved_speed:.1f} 秒", en=f"Paced to {k0:g}× — {saved_speed:.1f}s tighter"))
    nre = len([d for d in dec if d["kind"] == "reframe"])
    if nre: R.append(dict(k="reframe", zh=f"{nre} 次換鏡（一支手機，剪成兩台攝影機）", en=f"{nre} reframes (one phone, cut like two cameras)"))
    if vis: R.append(dict(k="visuals", zh=f"{len(vis)} 個畫面元素" + (f"，其中 {len(proofs)} 個是真的證據畫面" if proofs else ""),
                          en=f"{len(vis)} visuals added" + (f", {len(proofs)} of them real proof" if proofs else "")))
    if tz and len(M) > 1:                                      # where the payoff sat in the story vs. where the viewer now sees it (0:00)
        r_ = M[0][2]; s_ = next((x for x in segs if x["r0"] - 1e-3 <= r_ < x["r0"] + (x["s1"] - x["s0"]) + 1e-3), None)
        if s_:
            ta_main = s_["m0"] + (r_ - s_["r0"] - (s_["a0"] - s_["s0"])) / max(s_["keff"], 1e-6)
            if ta_main > 1.0:
                R.append(dict(k="payoff", zh=f"結果從 {ta_main:.1f} 秒搬到開頭：先看結果", en=f"Payoff moved from {ta_main:.1f}s to the first second"))
    if pace.get("longest"):
        R.append(dict(k="pace", zh=f"畫面最長 {pace['longest']:.1f} 秒就會變化", en=f"The picture changes at least every {pace['longest']:.1f}s"))
    # ---- 5. biggest changes: before (original take, same moment) / after (the edit) ----
    big = []
    if want_media and video_path:
        pick, used_t = [], []
        for d in sorted(dec, key=lambda d: -d["w"]):
            if d["w"] < 4 or any(abs(d["t"] - u) < 2.0 for u in used_t): continue
            pick.append(d); used_t.append(d["t"])
            if len(pick) == 4: break
        for d in sorted(pick, key=lambda d: d["t"]):
            ta_ = min(d["t"] + (0.9 if d["kind"] != "teaser" else 0.6), total_out - 0.1)
            mrow = next((m for m in M if m[0] - 1e-3 <= ta_ < m[1]), M[-1] if M else None)
            if not mrow: continue
            rt = mrow[2] + (ta_ - mrow[0]) * mrow[3]
            seg = next((s for s in segs if s["r0"] - 1e-3 <= rt < s["r0"] + (s["s1"] - s["s0"]) + 1e-3), segs[-1])
            src_t = seg["s0"] + (rt - seg["r0"])
            def shot(path, tt, vf):
                r = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{max(0.0, tt):.3f}", "-i", path, "-frames:v", "1", "-vf", vf, "-q:v", "5", "-f", "image2pipe", "-vcodec", "mjpeg", "-"], capture_output=True)
                return "data:image/jpeg;base64," + base64.b64encode(r.stdout).decode() if r.stdout else ""
            box = "scale=216:384:force_original_aspect_ratio=decrease,pad=216:384:(ow-iw)/2:(oh-ih)/2:color=black"
            big.append(dict(t=d["t"], beat=d["beat"], zh=d["zh"], en=d["en"], before=shot(P(seg["src"]), src_t, box), after=shot(video_path, ta_, "scale=216:384")))
    return dict(map=M, raw=raw_uri, raw_dur=round(raw_t, 3), decisions=[{k: v for k, v in d.items() if k != "w"} for d in dec], receipt=R, biggest=big,
                total=round(total_out, 2), takes_used=len(used), takes_all=n_takes)

if __name__ == "__main__":                                        # python3 reveal.py edit.json [qa.json] → prints the receipt (no media)
    import sys
    from hn_common import resolve_words
    sp = sys.argv[1]; D_ = os.path.dirname(os.path.abspath(sp)); s_ = resolve_words(json.load(open(sp)), D_)
    q_ = json.load(open(sys.argv[2])) if len(sys.argv) > 2 else {}
    r = build(s_, D_, None, q_, int(s_.get("output", {}).get("fps", 30)), want_media=False)
    print(f"{r['total']}s · {len(r['decisions'])} decisions")
    for x in r["receipt"]: print("  ✓", x["zh"], "|", x["en"])
    for d in r["decisions"]: print(f"  {d['t']:5.2f}s  b{d['beat']:02d}  {d['en']}")
    for m in r["map"]: print("  map", m)
