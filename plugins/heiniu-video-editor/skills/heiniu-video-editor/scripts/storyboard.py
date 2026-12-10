"""Build the review room (剪輯室) from edit.json: a draft player with every beat playable on its own, an OK / 要改 verdict and a
one-sentence note per beat, a 'send to Claude' button (falls back to copy), a change log for each new version, and a
delivery panel once the final is out.

usage:
  python3 storyboard.py edit.json --version 1 --video _render/draft_v1.mp4
  python3 storyboard.py edit.json --version 2 --video _render/draft_v2.mp4 --prev _versions/edit.v1.json --change "2=字幕放大，幾千塊換紅色"
  python3 storyboard.py edit.json --version 3 --video _render/draft_v3.mp4 --delivered heiniu.mp4
Options:
  --video       the draft render (render.py --preview); re-encoded small and embedded so each beat can be played
  --prev        the previous edit.json: beats that differ get a 「已修改」 tag
  --change N=…  what was changed on beat N in this version (repeatable) — shown on the card and in the banner
  --delivered   the final master: switches the page to 已交片 with a 下載完整影片 button (the video is published next to the
                page with Artifact `files`; a ≤ 14 MB download copy is made when the master is bigger) plus cover / SRT downloads
Publish the HTML as an artifact with capabilities {"comments": {}, "downloads": true} and keep its URL: every later
version is republished to the SAME URL so the open page reloads itself (see SKILL.md, step 6).
"""
import sys, os, json, base64, html, argparse, io, subprocess, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hn_common import grab, ASSETS, expand_timeline, resolve_words, teaser_frames, end_frames
import pacing as PACE
import room_apply as RA
from PIL import Image

ap = argparse.ArgumentParser(); ap.add_argument("spec"); ap.add_argument("--out"); ap.add_argument("--version", type=int, default=1)
ap.add_argument("--video"); ap.add_argument("--prev"); ap.add_argument("--change", action="append", default=[]); ap.add_argument("--delivered")
ap.add_argument("--max-mb", type=float, default=8.0, help="cap for the embedded review copy")
ap.add_argument("--alts", help="_render/alts (alts.py): adds 其他做法 to the beats that have alternatives")
ap.add_argument("--no-reveal", action="store_true", help="leave out the first-watch reveal + Hold R (smaller page)")
ap.add_argument("--styles", help="_render/styles (template.py --previews): adds the 選風格 picker; with no --video the page is the picker only")
a = ap.parse_args()
if not a.styles and os.path.exists(os.path.join(os.path.dirname(os.path.abspath(a.spec)), "_render", "styles", "styles.json")):
    a.styles = os.path.join(os.path.dirname(os.path.abspath(a.spec)), "_render", "styles")   # keep 選風格 / 換風格 on every room version, even if the flag is forgotten
D = os.path.dirname(os.path.abspath(a.spec)); spec = resolve_words(json.load(open(a.spec)), os.path.dirname(os.path.abspath(a.spec))); P = lambda p: p if os.path.isabs(p) else os.path.join(D, p)
FPS = int(spec.get("output", {}).get("fps", 30))
PREV = json.load(open(a.prev))["timeline"] if a.prev else None
canon = lambda x: json.dumps(x, sort_keys=True, ensure_ascii=False)

def jpeg_uri(arr, q=78):
    b = io.BytesIO(); Image.fromarray(arr).save(b, "JPEG", quality=q); return "data:image/jpeg;base64," + base64.b64encode(b.getvalue()).decode()
def fmt_srt(t):
    ms = int(round(t * 1000)); h, ms = divmod(ms, 3600000); m, ms = divmod(ms, 60000); s, ms = divmod(ms, 1000); return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"

# ---- review copy of the draft (small, fast-start, embedded) ----
video_uri = ""
if a.video:
    src = P(a.video); tmp = tempfile.mkdtemp(); out = os.path.join(tmp, "review.mp4")
    for scale, crf in (("432:768", 28), ("360:640", 31), ("288:512", 34)):
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", src, "-vf", f"scale={scale}:flags=lanczos,format=yuv420p", "-c:v", "libx264", "-preset", "veryfast",
                        "-crf", str(crf), "-profile:v", "main", "-c:a", "aac", "-b:a", "96k", "-ac", "2", "-movflags", "+faststart", out], check=True)
        if os.path.getsize(out) <= a.max_mb * 1048576: break
    video_uri = "data:video/mp4;base64," + base64.b64encode(open(out, "rb").read()).decode()

# ---- beats on the OUTPUT timeline (same frame maths as render.py) ----
changes = {}
for c in a.change:
    k, _, v = c.partition("="); changes[int(k)] = v.strip()
# output-time span of every beat (speed-ramped beats are several clip pieces) + SRT from the pieces
spans, srt, t = {}, [], teaser_frames(spec, FPS) / FPS          # a flash-forward hook (teaser) plays before beat 1
for pc in expand_timeline(spec["timeline"], float(spec.get("speed", 1.0))):
    kind = pc.get("type", "clip"); bi = pc["_beat"]
    if kind == "clip":
        a0, b0, k = float(pc["in"]), float(pc["out"]), float(pc.get("speed", spec.get("speed", 1.0)))
        N = max(1, round((b0 - a0) / k * FPS)); dur = N / FPS; keff = (b0 - a0) / dur
        for c in pc.get("captions", []):
            c0, c1 = max(a0, float(c["start"])), min(b0, float(c["end"]))
            if c1 > c0: srt.append((t + (c0 - a0) / keff, t + (c1 - a0) / keff, c["text"]))
    else:
        dur = round(float(pc.get("dur", 1.4 if kind == "cover" else 1.0 if kind == "freeze" else 2.625)) * FPS) / FPS
    sp = spans.setdefault(bi, [t, t]); sp[1] = t + dur; t += dur
TOTAL = t + end_frames(spec, FPS) / FPS
srt.sort()
pace = PACE.analyze(spec)
warn = {}
for g in pace["dead_spots"]:
    warn.setdefault(g["beat"], g)
beats = []
for i, it in enumerate(spec["timeline"]):
    kind = it.get("type", "clip"); n = f"{i + 1:02d}"; st, en = spans[i]
    if kind == "clip":
        a0, b0, k = float(it["in"]), float(it["out"]), float(it.get("speed", spec.get("speed", 1.0)))
        line = " ".join(c["text"] for c in it.get("captions", [])) or "（無口白）"
        acts, acts_en = [], []
        def add(zh, en): acts.append(zh); acts_en.append(en)
        J = lambda xs: "、".join(xs); JE = lambda xs: ", ".join(xs)
        for bw in it.get("bigwords", []):
            up = bw.get("place", "auto") != "low"
            add(f"巨字「{bw['word']}」逐字打出" + ("，放在頭頂上方、頭部壓在字前" if up else "，放畫面下方"), f"Big word “{bw['word']}” types in" + (" above the head, with the head in front" if up else " in the lower third"))
        for pr in it.get("prompts", []): add(f"指令框打出「{pr['text']}」，按下送出 ✓", f"Prompt box types “{pr['text']}”, presses send ✓")
        for pz in it.get("punch", []): pc_ = float(pz.get('scale', 1.18)) * 100 - 100; add(f"推近 {pc_:.0f}%（punch-in）", f"Punch-in {pc_:.0f}%")
        if it.get("bubbles"):
            add("對話泡泡：" + " → ".join(("我：" if b_.get("who") == "me" else "AI：") + b_["text"] for b_ in it["bubbles"]), "Chat bubbles: " + " → ".join(("Me: " if b_.get("who") == "me" else "AI: ") + b_["text"] for b_ in it["bubbles"]))
        if it.get("checklist"): r_ = [r["text"] for r in it["checklist"].get("items", [])]; add("清單逐項打勾：" + J(r_), "Checklist ticks off: " + JE(r_))
        if it.get("phone"): add("手機畫面從下方滑上來（" + os.path.basename(it["phone"]["src"]) + "）", "Phone slides up from the bottom (" + os.path.basename(it["phone"]["src"]) + ")")
        for r in it.get("ramp", []): add(f"{float(r['from']):.1f}–{float(r['to']):.1f}s 加速 {float(r.get('speed', 3)):g}×（畫面標示「▶▶」）", f"{float(r['from']):.1f}–{float(r['to']):.1f}s sped up {float(r.get('speed', 3)):g}× (marked “▶▶”)")
        if it.get("fit"): add("螢幕錄影完整呈現，背景模糊", "Screen recording shown whole on a blurred background")
        if it.get("headlines"): h_ = [c["text"] for c in it["headlines"].get("cards", [])]; add("新聞標題牆（在頭後面）：" + J(h_), "Headline wall (behind the head): " + JE(h_))
        if it.get("chart"): c_ = [f"{b['label']} {b['value']}" for b in it["chart"]["bars"]]; add("長條圖長出來：" + J(c_), "Bar chart grows: " + JE(c_))
        if it.get("bg"): add("換背景（綠幕效果）：" + os.path.basename(it["bg"]["src"]), "New background (green-screen look): " + os.path.basename(it["bg"]["src"]))
        if it.get("sticker"): add("人物剪成貼紙（白邊＋紙張背景）", "Person as a die-cut sticker (white edge + paper)")
        if it.get("framebreak"): add("相框效果：頭從相框裡衝出來", "Frame break: the head pops out of a photo frame")
        if it.get("doodle"): add("手繪描邊＋小塗鴉（會抖動）", "Hand-drawn outline + doodles (boiling)")
        if it.get("pullback"): z_ = float(it['pullback'].get('from', 1.6)); add(f"從臉部特寫拉開到全景（{z_:g}× → 1×）", f"Pull-back from a face close-up to the wide shot ({z_:g}× → 1×)")
        if it.get("zoom_in"): add("穿越式放大轉場進來", "Zoom-through transition in")
        for c in it.get("ui", []):
            k_ = c.get("kind", "file")
            if k_ == "file": f_ = [f_.get("name", "") for f_ in (c.get("files") or [c])]; add("檔案卡滑下來：" + J(f_), "File card slides in: " + JE(f_))
            elif k_ == "steps": s_ = [r["text"] for r in c["items"]]; nn = len(s_); add("進度卡逐項打勾：" + J(s_) + f"（0/{nn} → {nn}/{nn}）", "Progress card ticks off: " + JE(s_) + f" (0/{nn} → {nn}/{nn})")
            elif k_ == "install": add(f"安裝卡：游標滑進來按「{c.get('button', 'Install')}」→ ✓ {c.get('done', 'Installed')}", f"Install card: a cursor glides in and clicks “{c.get('button', 'Install')}” → ✓ {c.get('done', 'Installed')}")
        for bw in it.get("bigwords", []):
            if bw.get("style") == "glass": add(f"「{bw['word']}」是毛玻璃字", f"“{bw['word']}” in frosted glass")
        if it.get("cta"): add(f"留言卡片滑入，逐字打出 {it['cta'].get('keyword', 'EDIT')}，愛心＋作者回覆「{it['cta'].get('reply', '')}」", f"Comment card slides in, types {it['cta'].get('keyword', 'EDIT')}, heart + creator reply “{it['cta'].get('reply', '')}”")
        if it.get("push"): add(f"畫面緩慢推近 {float(it['push']) * 100:.1f}%", f"Slow push-in {float(it['push']) * 100:.1f}%")
        if k != 1 and not it.get("ramp"): add(f"語速 {k:g}×", f"Speed {k:g}×")
        LOOK = {"impact": "粗黑描邊、跟著嘴巴一次跳 2–5 字、正在講的字變黃", "editorial": "襯線字逐字浮現、重點字斜體上色", "minimal": "小字從模糊浮現",
                "news": "黑底字幕條、正在講的字變黃", "vlog": "電影字幕、整句淡入", "card": "墨色字卡、重點字上色", "clean": "乾淨白字、重點字上色", "bold": "粗體白字、重點字螢光筆", "meme": "大字一個一個跳出來", "label": "標籤字卡"}
        LOOK_EN = {"impact": "heavy outline, 2–5 characters jump with the mouth, the spoken one turns yellow", "editorial": "serif characters rise in as spoken, key words slanted in colour", "minimal": "small text sharpens out of a blur",
                   "news": "black caption strip, the spoken character turns yellow", "vlog": "film subtitles, whole line fades in", "card": "ink card, key words in colour", "clean": "clean white text, key words in colour", "bold": "bold white text, key words highlighted", "meme": "big words pop one by one", "label": "label cards"}
        lk_ = (spec.get("captions_style") or {}).get("look", "card")
        if it.get("captions"): add("卡拉 OK 字幕逐字亮起（" + LOOK.get(lk_, "墨色字卡") + "）", "Karaoke captions light up as spoken (" + LOOK_EN.get(lk_, "ink card") + ")")
        if it.get("whip_in"): add("甩鏡模糊轉場進來", "Whip-pan transition in")
        for cu in it.get("cutaway", []):
            fn_ = os.path.basename(cu["src"]); lab_ = (cu.get("circle") or {}).get("label", "")
            add("切到實際畫面（聲音繼續）：" + fn_ + ("，推近到重點" if cu.get("focus") else "") + (f"，紅圈「{lab_}」" if cu.get("circle") else ""),
                "Cut to the real screen (voice keeps going): " + fn_ + (", pushes in on the key part" if cu.get("focus") else "") + (f", red ring “{lab_}”" if cu.get("circle") else ""))
        for c in it.get("show", []):
            r_ = c.get("side", "right") == "right"; add(f"圖卡從{'右' if r_ else '左'}邊彈進來：「{c.get('title', '')}」", f"Picture card springs in from the {'right' if r_ else 'left'}: “{c.get('title', '')}”")
        if it.get("diagram"):
            dg = it["diagram"]; a_ = " → ".join(x["text"] for x in dg["items"]); c2 = " → ".join(x["text"] for x in dg["collapse"]["items"]) if dg.get("collapse") else ""
            add("流程圖跟著講逐格長出來：" + a_ + (("，再收成 " + c2) if c2 else ""), "Flow diagram builds step by step as it is said: " + a_ + ((", then collapses into " + c2) if c2 else ""))
        shot = it.get("shot", "特寫"); shot_en = it.get("shot_en", shot)
        vb = it.get("visual") or {}
        if vb.get("label"):
            VL = {"SHOW": "給他看", "PROVE": "拿證據", "EXPLAIN": "畫給他懂", "EMPHASIZE": "強調", "FEEL": "留在臉上", "NOTHING": "不打擾"}
            VLE = {"SHOW": "Show", "PROVE": "Prove", "EXPLAIN": "Explain", "EMPHASIZE": "Emphasize", "FEEL": "Feel", "NOTHING": "Leave clean"}
            shot = f"{VL.get(vb['label'], vb['label'])} · {shot}"; shot_en = f"{VLE.get(vb['label'], vb['label'])} · {shot_en}"
            if vb.get("why"): acts.insert(0, "為什麼這樣剪：" + vb["why"]); acts_en.insert(0, "Why it’s edited this way: " + vb.get("why_en", vb["why"]))
        key = next((k_ for c in it.get("captions", []) for k_ in c.get("keys", [])), "")
        frame_src, frame_t = it["src"], a0 + (b0 - a0) * 0.5
    elif kind == "cover":
        line = "（封面開場）"; key = ""
        acts = [f"雜誌封面：刊頭「{it.get('masthead', '黑牛')}」藏在頭後", "封面標題：" + "".join(it.get("headline", [])), "最後快速甩鏡進入開場句"]
        acts_en = [f"Magazine cover: masthead “{it.get('masthead', '黑牛')}” behind the head", "Cover headline: " + "".join(it.get("headline", [])), "Quick whip into the opening line"]
        shot = "封面・冷開場"; shot_en = "Cover · cold open"; frame_src, frame_t = it["src"], float(it.get("at", 0))
    elif kind == "freeze":
        line = "（定格）"; key = ""
        acts = [f"畫面定格 {float(it.get('dur', 1.0)):.1f} 秒，蓋上紅色「{it.get('text', '等一下')}」印章" + ("，紅圈畫出重點" if it.get("circle") else ""), "刮唱片音效"]
        acts_en = [f"Freeze for {float(it.get('dur', 1.0)):.1f} s with a red “{it.get('text', '等一下')}” stamp" + (", a red ring marks the point" if it.get("circle") else ""), "Record-scratch sound"]
        shot = "定格・暫停"; shot_en = "Freeze · pause"; frame_src, frame_t = it["src"], float(it.get("at", 0))
    else:
        line = "（前後對比）"; key = ""
        acts = [f"斜線由左往右慢慢掃過：左「{it.get('label_after', 'AI 調色')}」右「{it.get('label_before', '原始')}」"]
        acts_en = [f"A slanted line sweeps slowly left to right: left “{it.get('label_after', 'AI 調色')}”, right “{it.get('label_before', '原始')}”"]
        shot = "定格・前後對比"; shot_en = "Freeze · before / after"; frame_src, frame_t = it["src"], float(it.get("at", 0))
    acts += it.get("notes", []) if isinstance(it.get("notes", []), list) else [it["notes"]]; acts_en += it.get("notes_en", it.get("notes", [])) if isinstance(it.get("notes_en", it.get("notes", [])), list) else [it.get("notes_en", it.get("notes"))]
    # what the room lets the person change directly: caption text, effects to switch off
    caps = [dict(i=j, text=c["text"]) for j, c in enumerate(it.get("captions", []))] if kind == "clip" else []
    fx = []
    for fxk in RA.FX:
        if it.get(fxk) and kind == "clip":
            lab = RA.LABEL[fxk]
            if fxk == "bigwords": lab += "「" + "、".join(b_["word"] for b_ in it["bigwords"]) + "」"
            lab_en = RA.LABEL_EN.get(fxk, lab)
            if fxk == "bigwords": lab_en += " “" + ", ".join(b_["word"] for b_ in it["bigwords"]) + "”"
            fx.append(dict(id=fxk, label=lab, label_en=lab_en))
    changed = PREV is not None and (i >= len(PREV) or canon(PREV[i]) != canon(it))
    w = warn.get(i + 1)
    beats.append(dict(n=n, start=round(st, 3), end=round(en, 3), shot=shot, line=line, acts=acts, key=key,
                      changed=bool(changed or (i + 1) in changes), applied=changes.get(i + 1, ""), _src=frame_src, _t=frame_t, caps=caps, fx=fx,
                      shot_en=shot_en, acts_en=acts_en, guard=it.get("guard") if kind == "clip" else None,
                      why=(it.get("visual") or {}).get("why", ""), why_en=(it.get("visual") or {}).get("why_en", ""),
                      label=(it.get("visual") or {}).get("label", ""),
                      warn=(dict(text=f"畫面 {w['length']:.1f} 秒沒變化（{w['start']:.1f}–{w['end']:.1f}s）", fixes=w["fixes"],
                                 text_en=f"Picture doesn’t change for {w['length']:.1f} s ({w['start']:.1f}–{w['end']:.1f}s)", fixes_en=w.get("fixes_en", w["fixes"])) if w else None)))

# ---- thumbnails: from the draft when we have it (shows captions/effects), else from the source ----
for b in beats:
    uri = ""
    if a.video:
        mid = (b["start"] + b["end"]) / 2
        r = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{mid:.3f}", "-i", P(a.video), "-frames:v", "1", "-vf", "scale=216:384", "-q:v", "4",
                            "-f", "image2pipe", "-vcodec", "mjpeg", "-"], capture_output=True)
        if r.stdout: uri = "data:image/jpeg;base64," + base64.b64encode(r.stdout).decode()
    b["thumb"] = uri or jpeg_uri(grab(P(b["_src"]), b["_t"], 216, 384))
    del b["_src"], b["_t"]

if a.alts and os.path.exists(os.path.join(P(a.alts), "alts.json")):        # 其他做法: tiny looping clips of each option, embedded
    am = json.load(open(os.path.join(P(a.alts), "alts.json")))
    for b in beats:
        opts = am.get(str(int(b["n"])))
        if not opts: continue
        b["alts"] = []
        src = {x.get("id"): x for x in ((spec["timeline"][int(b["n"]) - 1].get("alts") or []) if int(b["n"]) <= len(spec["timeline"]) else [])}
        for o in opts:
            if not os.path.exists(o["file"]): continue
            o = dict(o, **{k: v for k, v in src.get(o["id"], {}).items() if k in ("name", "desc", "name_en", "desc_en") and v})   # edit.json wins (translations added later)
            sm = os.path.join(tempfile.mkdtemp(), "a.mp4")
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", o["file"], "-vf", "scale=360:640:flags=lanczos,format=yuv420p", "-c:v", "libx264", "-preset", "medium",
                            "-crf", "30", "-profile:v", "main", "-c:a", "aac", "-b:a", "64k", "-movflags", "+faststart", sm], check=True)
            b["alts"].append(dict(id=o["id"], name=o["name"], desc=o.get("desc", ""), name_en=o.get("name_en") or ("Current" if o["id"] == "now" else o["name"]),
                                  desc_en=o.get("desc_en") or ("This version as it is now" if o["id"] == "now" else o.get("desc", "")), video="data:video/mp4;base64," + base64.b64encode(open(sm, "rb").read()).decode()))
CS = spec.get("captions_style") or {}
data = dict(name=spec.get("name", "edit"), version=a.version, cap=dict(scale=float(CS.get("scale", 1.0)), dy=int(CS.get("dy", 0))), duration=round(TOTAL, 3), beats=beats, pace=dict(max_gap=pace["max_gap"], count=len(pace["dead_spots"])),
            changes=[dict(beat=f"{k:02d}", note=v) for k, v in sorted(changes.items())],
            srt="\n".join(f"{i + 1}\n{fmt_srt(s0)} --> {fmt_srt(s1)}\n{txt}\n" for i, (s0, s1, txt) in enumerate(srt)))
if a.delivered:
    fp = P(a.delivered); mb = os.path.getsize(fp) / 1048576
    # the page carries the video as a supporting file (Artifact `files`, ≤ 15 MB per file): use the master when it fits,
    # otherwise make a download copy at Instagram-level bitrate that fits; the full master is always also sent in chat.
    dl = fp; note = ""
    if mb > 14.5:
        dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", fp], capture_output=True, text=True).stdout or 1)
        vbr = int(max(1.2e6, (14.0 * 8 * 1048576) / dur - 160_000)); dl = os.path.splitext(fp)[0] + "_download.mp4"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", fp, "-c:v", "libx264", "-b:v", str(vbr), "-maxrate", str(int(vbr * 1.15)), "-bufsize", str(vbr * 2),
                        "-preset", "medium", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", dl], check=True)
        note = f"下載版 {vbr / 1e6:.1f} Mbps（IG 上傳後的畫質相同）；{mb:.0f} MB 的最高畫質原檔在對話裡"
    dmb = os.path.getsize(dl) / 1048576
    data["delivered"] = dict(file=os.path.basename(dl), url=os.path.basename(dl), size=f"{dmb:.1f} MB", master=f"{mb:.1f} MB", spec="1080×1920 · 30fps · H.264 / AAC", note=note)
    print(f"   publish with files: {{\"{os.path.basename(dl)}\": \"{dl}\"}}")
    cov = os.path.join(D, "_render", "cover.jpg"); os.makedirs(os.path.dirname(cov), exist_ok=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", "0.6", "-i", fp, "-frames:v", "1", "-q:v", "3", cov], check=True)
    data["cover"] = "data:image/jpeg;base64," + base64.b64encode(open(cov, "rb").read()).decode()

def look_spec(sid, en=False):
    """the four facts a creator compares looks by: captions, colour, the way back from a teaser, sound"""
    try:
        import template as TPL; from hn_common import TEASER_TR_BY_STYLE, TEASER_TR_NAME
        t = TPL.T[sid]
    except Exception: return []
    CAP = {"impact": "粗黑描邊・跟嘴巴跳", "editorial": "襯線逐字浮現", "minimal": "小字從模糊浮現", "news": "黑底字幕條", "vlog": "淡字＋電影黑邊", "label": "標籤滑入"}
    GR = {"punchy": "高對比", "soft": "柔光", "muted": "低飽和・單一重點色", "crisp": "清透銳利", "film": "底片顆粒", "clean": "明亮原色"}
    KIT = {"punchy": "俐落", "cinematic": "電影感", "subtle": "安靜"}
    if en:
        CAP = {"impact": "Thick outline · jumps with the mouth", "editorial": "Serif, word by word", "minimal": "Small, out of blur", "news": "Black caption strip", "vlog": "Soft + letterbox", "label": "Labels slide in"}
        GR = {"punchy": "High contrast", "soft": "Soft light", "muted": "Muted · one accent", "crisp": "Clear and sharp", "film": "Film grain", "clean": "Bright true colour"}
        KIT = {"punchy": "Crisp", "cinematic": "Cinematic", "subtle": "Quiet"}
        TRN = {"vhs": "VHS rewind", "rewind": "Fast rewind", "whip": "Whip pan", "card": "Title card"}
        return [["CAPTIONS", CAP.get(t["look"], t["look"])], ["COLOUR", GR.get(t["grade"], t["grade"])],
                ["TEASER", TRN.get(TEASER_TR_BY_STYLE.get(sid, "vhs"), "")], ["SOUND", KIT.get(t.get("kit"), "")], ["PACE", f"A change every {t['gap']:g} s"]]
    return [["CAPTIONS", CAP.get(t["look"], t["look"])], ["COLOUR", GR.get(t["grade"], t["grade"])],
            ["TEASER", TEASER_TR_NAME.get(TEASER_TR_BY_STYLE.get(sid, "vhs"), "")], ["SOUND", KIT.get(t.get("kit"), "")], ["PACE", f"每 {t['gap']:g} 秒一個變化"]]
if a.styles:                                                         # style picker: each preview is THEIR clip in that style, small and looping
    sd = P(a.styles); meta = json.load(open(os.path.join(sd, "styles.json"))); out_ = []
    for m in meta:
        fp = m["file"] if os.path.isabs(m["file"]) else os.path.join(sd, m["file"]); sm = os.path.join(tempfile.mkdtemp(), "s.mp4")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", fp, "-vf", "scale=432:768:flags=lanczos,format=yuv420p", "-an", "-c:v", "libx264", "-preset", "medium",
                        "-crf", "29", "-profile:v", "main", "-movflags", "+faststart", sm], check=True)      # big enough for the look browser's stage
        dur_ = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", fp], capture_output=True, text=True).stdout or 3)
        pr = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{min(2.0, dur_ * 0.55):.2f}", "-i", fp, "-frames:v", "1", "-vf", "scale=216:384", "-q:v", "4",   # captions are on screen here
                             "-f", "image2pipe", "-vcodec", "mjpeg", "-"], capture_output=True)
        try: import template as TPL_; ne, le = TPL_.T_EN.get(m["id"], ("", ""))
        except Exception: ne, le = "", ""
        out_.append(dict(id=m["id"], name=m["name"], line=m["line"], name_en=m.get("name_en") or ne, line_en=m.get("line_en") or le, accent=m.get("accent"),
                         spec=look_spec(m["id"]), spec_en=look_spec(m["id"], True), video="data:video/mp4;base64," + base64.b64encode(open(sm, "rb").read()).decode(),
                         poster="data:image/jpeg;base64," + base64.b64encode(pr.stdout).decode() if pr.stdout else ""))
    data["styles"] = out_
if spec.get("template"): data["style"] = spec["template"]

# ---- 字幕顏色: every colour set of this look, drawn by the real caption engine on a clean frame of the person's own clip ----
def caption_colours():
    import numpy as np, captions as CAPV2
    from hn_common import palette
    look = CS.get("look", "card")
    if look not in CAPV2.COLOR_SETS: return None
    caps_ = [(it, c) for it in spec["timeline"] if it.get("type", "clip") == "clip" and it.get("src") for c in it.get("captions", [])]
    if not caps_: return None
    clip, c = next(((it, c) for it, c in caps_ if c.get("keys")), caps_[0])     # a line with a key word shows every colour role
    c0, c1 = float(c["start"]), float(c["end"])
    try: fr = grab(P(clip["src"]), (c0 + c1) / 2, 540, 960)
    except Exception: return None
    words = []
    if isinstance(spec.get("words"), str):
        try: words = json.load(open(P(spec["words"])))
        except Exception: pass
    chars = next(([(ch, t) for ph in f_.get("phrases", []) for ch, t in ph.get("chars", [])] for f_ in words if os.path.basename(f_.get("file", "")) == os.path.basename(clip["src"])), [])
    pal = palette(spec.get("style")); cur = CS.get("colors") if isinstance(CS.get("colors"), dict) and CS["colors"].get("look", look) == look else {}
    sets = []
    for cs_ in CAPV2.COLOR_SETS[look]:
        base = dict(CS, colors=dict({k: v for k, v in cs_.items() if k in CAPV2.COLOR_KEYS}, look=look))
        E = CAPV2.Engine(540, 960, lambda v: int(round(v * 0.5)), pal, base)
        comp = fr.astype(np.float32) / 255                                   # the engine composites in 0–1
        for t_ in (c0 + 0.02, c0 + (c1 - c0) * 0.55): out_ = E.draw(comp.copy(), t_, c, chars, lambda x: x)   # the caption half spoken: the lit word shows
        sets.append(dict(id=cs_["id"], name=cs_["name"], name_en=cs_["name_en"], img=jpeg_uri((np.clip(out_, 0, 1) * 255).astype(np.uint8)[::2, ::2], 80),
                         colors={k: ("#%02X%02X%02X" % tuple(pal["accent"]) if v == "accent" else v) for k, v in cs_.items() if k in CAPV2.COLOR_KEYS}))
    cur_id = cur.get("id") or ("custom" if any(k in cur for k in CAPV2.COLOR_KEYS) else "default")
    return dict(look=look, roles=CAPV2.COLOR_ROLES[look], sets=sets, cur=cur_id, custom={k: cur[k] for k in CAPV2.COLOR_KEYS if k in cur},
                frame=jpeg_uri(fr[::2, ::2], 80), sample=c["text"], keys=c.get("keys", []), serif=CAPV2.LOOKS[look]["face"] == "serif",
                upper=bool(CAPV2.EN.get(look, {}).get("upper")))
try: data["capcol"] = caption_colours()
except Exception as e: print("[room] 字幕顏色 preview skipped:", e)
if isinstance(spec.get("style_pick"), dict) and spec["style_pick"].get("id"): data["recommend"] = dict(id=spec["style_pick"]["id"], why=spec["style_pick"].get("why", ""), why_en=spec["style_pick"].get("why_en", ""))
# ---- 成片質感 (studio finish): what the premium pass added, so the room can show it and switch each part off ----
qa_ = {}
if a.video:
    try: qa_ = json.load(open(os.path.splitext(P(a.video))[0] + ".qa.json"))
    except Exception: qa_ = {}
from hn_common import teaser_cfg
tz_ = teaser_cfg(spec); sig_ = spec.get("signature") or spec.get("_signature_off")
data["finish"] = dict(
    multicam=bool(spec.get("multicam")), cams=max(0, len(qa_.get("cameras", [])) - 1),
    teaser=bool(tz_), teaser_text=(tz_ or {}).get("text", "先看結果"), teaser_src=(qa_.get("teaser") or {}).get("source", ""),
    teaser_tr=(tz_ or {}).get("transition", "vhs"), teaser_why=((tz_ or {}).get("why") if tz_ else spec.get("teaser_skip")) or "", teaser_why_en=((tz_ or {}).get("why_en") if tz_ else spec.get("teaser_skip_en")) or "",
    ending="rewind" if spec.get("rewind") else "loop" if spec.get("loop") else "off",
    kit=spec.get("sfx_kit") or "subtle",
    signature=bool(spec.get("signature")), sig_text=" · ".join(x for x in [(sig_ or {}).get("text", ""), (sig_ or {}).get("sub", "")] if x), has_sig=bool(sig_),
    credit=bool(spec.get("credit")),
    visual_intensity=spec.get("visual_intensity", "balanced"), density=__import__("hn_common").density_counts(json.load(open(a.spec))))

if a.video and not a.no_reveal:                                   # The Reveal: original takes for Hold R, decisions, receipt, before/after
    import reveal as RV
    try: data["reveal"] = RV.build(spec, D, P(a.video), qa_, FPS)
    except Exception as e: print("   reveal skipped:", e)
def fmt(x): return f"{int(x // 60)}:{x % 60:04.1f}"
tpl = open(os.path.join(ASSETS, "storyboard_template.html")).read()
brand = spec.get("style", {}).get("brand", "黑牛")
payload = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")
tpl = tpl.replace("/*{{REVEAL_CSS}}*/", open(os.path.join(ASSETS, "reveal_layer.css")).read()).replace("<!--{{REVEAL_JS}}-->", "<script>\n" + open(os.path.join(ASSETS, "reveal_layer.js")).read() + "</script>")
out = (tpl.replace("{{LANG}}", "en" if str(spec.get("room_lang", "zh")).lower().startswith("en") else "zh").replace("{{TITLE}}", f"{brand} AI 剪輯室").replace("{{PATH}}", html.escape(spec.get("name", "edit"))).replace("{{VER}}", str(a.version))
          .replace("{{COUNT}}", str(len(beats))).replace("{{DUR}}", f"{TOTAL:.1f}").replace("{{END}}", fmt(TOTAL))
          .replace("{{VIDEO}}", video_uri).replace("{{POSTER}}", beats[0]["thumb"] if beats else "").replace("{{DATA}}", payload))
dst = a.out or os.path.join(D, "storyboard.html"); open(dst, "w").write(out)
print("→", dst, f"{len(out) / 1048576:.2f} MB, {len(beats)} beats, {TOTAL:.1f}s, video {'embedded' if video_uri else 'none'}")
