"""Visual Brain check — "what does the viewer need to SEE right now?" (references/visual_brain.md)

Every clip gets a label, written by Claude after reading the transcript:
  "visual": {"label": "SHOW" | "PROVE" | "EXPLAIN" | "EMPHASIZE" | "FEEL" | "NOTHING", "what": "<the thing>", "why": "<one line>"}
and the edit has a density setting: "visual_intensity": "calm" | "balanced" (default) | "high".

usage: python3 visualbrain.py edit.json      → one line per beat + every ⚠ to fix before rendering (storyboard.py shows the labels too)
"""
import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hn_common import expand_timeline, resolve_words, teaser_cfg

LABELS = {"SHOW": "給他看", "PROVE": "拿證據", "EXPLAIN": "畫給他懂", "EMPHASIZE": "強調", "FEEL": "留在臉上", "NOTHING": "不打擾"}
SHOWING = ("cutaway", "show", "diagram", "ui", "phone", "chart", "checklist", "bg", "headlines", "bubbles", "prompts", "cta")
LOUD = ("bigwords", "punch", "sticker", "framebreak", "doodle")
BUDGET = {"calm": 3, "balanced": 6, "high": 10}                  # showing visuals per 30 s
MEDIA_FIELDS = (("cutaway", "src"), ("show", "src"), ("phone", "src"), ("bg", "src"))

def visuals_of(it):
    out = []
    for k in SHOWING:
        v = it.get(k)
        if not v: continue
        out += [(k, x) for x in v] if isinstance(v, list) else [(k, v)]
    return out

def check(spec, spec_dir):
    rs = resolve_words(spec, spec_dir); k_ = float(spec.get("speed", 1.0)); t = 0.0; rows, warn = [], []
    inten = spec.get("visual_intensity", "balanced"); first_show = None; n_show = 0
    for i, (it, ri) in enumerate(zip(spec["timeline"], rs["timeline"])):
        if it.get("type", "clip") != "clip": t += float(it.get("dur", 1.4)); continue
        sp = float(ri.get("speed", k_)); a, b = float(ri["in"]), float(ri["out"]); dur = (b - a) / sp
        o = lambda x: t + (float(x) - a) / sp
        vb = it.get("visual") or {}; lab = vb.get("label"); vis = visuals_of(ri); loud = [k for k in LOUD if it.get(k)]
        n = i + 1; line = f"{n:02d} {t:5.1f}s {lab or '—':9s} {LABELS.get(lab, ''):6s} " + ("、".join(sorted(set(k for k, _ in vis))) or "（只有臉＋字幕）")
        if vb.get("why"): line += f" · {vb['why']}"
        rows.append(line)
        if not lab: warn.append(f"第 {n:02d} 拍沒有標 visual.label：先想「觀眾現在需要看到什麼？」再選效果")
        elif lab not in LABELS: warn.append(f"第 {n:02d} 拍 label 「{lab}」不認得（SHOW / PROVE / EXPLAIN / EMPHASIZE / FEEL / NOTHING）")
        hidden = [k for k in SHOWING if it.get(k) and not ri.get(k)]          # left out by visual_intensity (tier), not missing
        if hidden: rows[-1] += f"（畫面密度 {inten}：收起 " + "、".join(hidden) + "）"
        if lab in ("SHOW", "PROVE", "EXPLAIN") and not vis and not hidden:
            warn.append(f"第 {n:02d} 拍標了 {lab}，但畫面上什麼都沒出現 → 加 cutaway／show／diagram，或改標 EMPHASIZE")
        if lab == "PROVE":
            if not any(k in ("cutaway", "phone") for k, _ in vis): warn.append(f"第 {n:02d} 拍是 PROVE：證據要整個畫面看得到（cutaway 或 phone），不是一張小卡")
            for k, x in vis:
                if isinstance(x, dict) and x.get("generated"): warn.append(f"第 {n:02d} 拍：AI 生成的圖不能當證據，換成真的截圖，或改標 EMPHASIZE")
        if lab in ("FEEL", "NOTHING") and (vis or loud):
            warn.append(f"第 {n:02d} 拍標了 {lab}（{LABELS[lab]}），但上面有 " + "、".join(sorted(set([k for k, _ in vis] + loud))) + " → 拿掉，讓臉自己說話")
        for key, f in MEDIA_FIELDS:
            v = it.get(key)
            for x in (v if isinstance(v, list) else [v] if v else []):
                p = x.get(f) if isinstance(x, dict) else None
                if p and not os.path.exists(p if os.path.isabs(p) else os.path.join(spec_dir, p)): warn.append(f"第 {n:02d} 拍：{key} 的素材 {p} 找不到 → 跟創作者要真的檔案")
        if vis or lab == "EMPHASIZE" and loud:
            starts = [o(x["start"]) for k, x in vis if isinstance(x, dict) and "start" in x] + [o(x["at"]) for x in (ri.get("punch") or []) if lab == "EMPHASIZE"]
            if starts and first_show is None: first_show = min(starts)
        n_show += len([1 for k, _ in vis if k != "cta"]); t += dur                 # the comment CTA is the ending, not a visual
    total = t; tz = teaser_cfg(spec)
    clips = [it for it in spec["timeline"] if it.get("type", "clip") == "clip"]; guards = [i + 1 for i, it in enumerate(spec["timeline"]) if it.get("guard")]
    if len(guards) > max(1, round(0.2 * len(clips))):
        warn.append(f"{len(guards)} 拍都有 guard（第 {'、'.join(f'{g:02d}' for g in guards)} 拍）：剪輯師只在最重要的 10–20% 決定上反對，否則像 Clippy → 只留最關鍵的")
    for g in guards:
        gd = spec["timeline"][g - 1]["guard"]
        if gd.get("kind") not in ("keep", "trim") or not gd.get("why"): warn.append(f"第 {g:02d} 拍 guard 要有 kind（keep / trim）和 why（為什麼不能刪）")
        if gd.get("kind") == "trim" and not ("in" in gd or "out" in gd): warn.append(f"第 {g:02d} 拍 guard 是 trim，要給修短後的 in / out（秒）")
    allowed = BUDGET.get(inten, 6) * max(1.0, total / 30)
    if n_show > allowed: warn.append(f"畫面元素 {n_show} 個，超過「{inten}」的預算（約 {allowed:.0f} 個 / {total:.0f} 秒）→ 刪掉最不重要的，或把 visual_intensity 調高")
    if first_show is not None and first_show > 3.0 and not tz:
        warn.append(f"第一個「給他看」在 {first_show:.1f}s 才出現：觀眾 3 秒內就決定要不要滑走 → 把證據／結果提前，或開 teaser（先看結果）")
    return dict(rows=rows, warn=warn, total=round(total, 1), shown=n_show, intensity=inten)

if __name__ == "__main__":
    p = sys.argv[1]; r = check(json.load(open(p)), os.path.dirname(os.path.abspath(p)))
    print(f"Visual Brain · {r['intensity']} · {r['shown']} 個畫面元素 · {r['total']} 秒")
    for x in r["rows"]: print("  " + x)
    if not r["warn"]: print("✓ 每一拍都有理由：該看的有出現，該留在臉上的沒被打擾")
    for w in r["warn"]: print("⚠ " + w)
