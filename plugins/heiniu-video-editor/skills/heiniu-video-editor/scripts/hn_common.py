"""Shared helpers for the 黑牛 AI editor: fonts, the 墨牛 palette, drawing primitives, person mask, easing.

Everything that draws on a frame works in float RGB arrays (H, W, 3) in 0..1, and RGBA layers made with PIL.
"""
import os, glob, subprocess, functools, math, urllib.request
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.join(os.path.dirname(HERE), "assets")

# ---------------- palette (墨牛) ----------------
def hex2rgb(h): h = h.lstrip("#"); return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))
STYLE = dict(ink="#1A1A1C", ivory="#F3EEE4", accent="#FF6A1A", red="#E84E40", seal="#D63027", brand="黑牛", avatar="牛")
def palette(style=None):
    s = dict(STYLE); s.update(style or {})
    return {k: (hex2rgb(v) if isinstance(v, str) and v.startswith("#") else v) for k, v in s.items()}

# ---------------- fonts ----------------
FONT_QUERIES = {
    "serif": ["Noto Serif CJK TC:style=Bold", "Noto Serif TC:style=Bold", "Source Han Serif TC:style=Bold", "serif:lang=zh-tw:style=Bold"],
    "sans": ["Noto Sans CJK TC:style=Bold", "Noto Sans TC:style=Bold", "Source Han Sans TC:style=Bold", "PingFang TC:style=Semibold", "sans:lang=zh-tw:style=Bold"],
    "sans_m": ["Noto Sans CJK TC:style=Medium", "Noto Sans TC:style=Medium", "Noto Sans CJK TC", "sans:lang=zh-tw"],
    "black": ["Noto Sans CJK TC:style=Black", "Noto Sans TC:style=Black", "Noto Sans CJK TC:style=Bold"],
    "lat_serif": ["DejaVu Serif:style=Bold", "Liberation Serif:style=Bold", "serif:style=Bold"],
    "mono": ["DejaVu Sans:style=Bold", "Liberation Sans:style=Bold", "sans:style=Bold"],
}
BUNDLED_FONTS = {"lat_black": "Inter-Black.otf", "lat_xbold": "Inter-ExtraBold.otf", "lat_sans": "Inter-Bold.otf", "lat_semi": "Inter-SemiBold.otf"}   # assets/fonts, Latin only (OFL)
LATIN_FACE = {"black": "lat_black", "sans": "lat_xbold", "sans_m": "lat_semi"}       # English captions use these instead of the CJK faces' Latin
@functools.lru_cache(None)
def font_path(kind):
    if kind in BUNDLED_FONTS:
        p = bundled("fonts/" + BUNDLED_FONTS[kind])
        if p: return p, 0
        kind = {"lat_black": "black", "lat_xbold": "sans", "lat_sans": "sans", "lat_semi": "sans_m"}[kind]
    for q in FONT_QUERIES[kind]:
        try:
            out = subprocess.run(["fc-match", "-f", "%{file}:%{index}", q], capture_output=True, text=True, timeout=10).stdout.strip()
            if out and os.path.exists(out.rsplit(":", 1)[0]): p, i = out.rsplit(":", 1); return p, int(i or 0)
        except Exception: pass
    raise RuntimeError(f"No font found for {kind}. Install fonts-noto-cjk (apt) or Noto Sans/Serif TC.")
@functools.lru_cache(None)
def F(kind, size):
    p, i = font_path(kind); return ImageFont.truetype(p, int(size), index=i)
HDR_Y = 235                                                             # header lines start below Instagram's Reels top bar (unsafe: top 225 px)
_EMOJI_RANGES = ((0x1F000, 0x1FAFF), (0x2600, 0x27BF), (0x2B00, 0x2BFF), (0xFE00, 0xFE0F), (0x200D, 0x200D), (0x1F1E6, 0x1F1FF))
def strip_emoji(text):
    """drop emoji (and their joiners / variation selectors) from text drawn with the CJK faces, which render them as tofu boxes"""
    out = "".join(ch for ch in str(text) if not any(a <= ord(ch) <= b for a, b in _EMOJI_RANGES))
    return " ".join(out.split()) if out != str(text) else out
def is_latin(text):
    """mostly English (≥ 80 % of the letters are Latin)"""
    letters = [ch for ch in str(text) if ch.isalpha()]
    return bool(letters) and sum(ch.isascii() for ch in letters) / len(letters) >= 0.8
def spec_lang(spec):
    """'en' or 'zh': spec["lang"] when set, else what the captions are written in"""
    if spec.get("lang") in ("en", "zh"): return spec["lang"]
    caps = [c["text"] for it in spec.get("timeline", []) for c in it.get("captions", []) if c.get("text")]
    return "en" if caps and sum(is_latin(t) for t in caps) > len(caps) / 2 else "zh"
UI_TEXT = {   # words the editor draws itself (not the creator's): they follow the language of the video
    "zh": dict(breaking="快報", unbox="開箱", comment=lambda kw: f"留言「{kw}」", placeholder="新增留言⋯", reply="流程傳給你了", freeze="等一下", huh="蛤？",
               ask_ai="對 AI 說", from_top="從頭說起", result_first="先看結果", credit="剪輯 by 黑牛 AI", issue="AI 剪輯特刊",
               cover_head=["一秒都沒剪，", "全靠跟 AI 聊"], after="AI 調色", before="原始"),
    "en": dict(breaking="BREAKING", unbox="UNBOXING", comment=lambda kw: f'Comment "{kw}"', placeholder="Add a comment…", reply="Sent you the workflow",
               freeze="WAIT", huh="WAIT, WHAT?", ask_ai="Ask AI", from_top="From the top", result_first="RESULT FIRST", credit="Edited by Heiniu AI",
               issue="THE AI EDIT", cover_head=["Not one cut by hand,", "just a chat with AI"], after="AI GRADE", before="ORIGINAL")}
def FT(kind, size, text):
    """F() for user-written text: latin-only faces (mono, lat_serif) can't draw 中文 — switch to the CJK sans/serif instead of drawing tofu boxes"""
    if kind in ("mono", "lat_serif") and any(ord(ch) > 0x2E7F for ch in str(text)): kind = "serif" if kind == "lat_serif" else "sans_m"
    return F(kind, size)

# ---------------- maths / layers ----------------
def ease(p): p = min(max(p, 0.0), 1.0); return 1 - (1 - p) ** 3
def eq(p): p = min(max(p, 0.0), 1.0); return 1 - (1 - p) ** 5              # ease-out quint, used for premium entrances
def smooth(p): p = min(max(p, 0.0), 1.0); return p * p * (3 - 2 * p)
def to_np(im): return np.asarray(im, dtype=np.float32) / 255.0
def over(base, layer, a=1.0):
    al = layer[..., 3:4] * a; return base * (1 - al) + layer[..., :3] * al
def shadow(im, off=(0, 10), blur=18, op=0.4):
    a = im.getchannel("A").filter(ImageFilter.GaussianBlur(blur)).point(lambda v: int(v * op))
    sh = Image.new("RGBA", im.size, (0, 0, 0, 0)); sh.paste(Image.new("RGBA", im.size, (0, 0, 0, 255)), off, a)
    return Image.alpha_composite(sh, im)
def zoom(img_u8, z, yfrac=0.5):
    if abs(z - 1) < 1e-4: return img_u8
    import cv2
    H, W = img_u8.shape[:2]; cw, ch = int(W / z), int(H / z); x0, y0 = (W - cw) // 2, int((H - ch) * yfrac)
    return cv2.resize(img_u8[y0:y0 + ch, x0:x0 + cw], (W, H), interpolation=cv2.INTER_LINEAR)

def zoom_at(img_u8, z, cx=0.5, cy=0.5):
    """crop a 1/z window centred on (cx, cy) (fractions of the frame, clamped to stay inside) and scale it back up"""
    if abs(z - 1) < 1e-4: return img_u8
    import cv2
    H, W = img_u8.shape[:2]; cw, ch = W / z, H / z
    x0 = min(max(cx * W - cw / 2, 0), W - cw); y0 = min(max(cy * H - ch / 2, 0), H - ch)
    M = np.float32([[z, 0, -x0 * z], [0, z, -y0 * z]])
    return cv2.warpAffine(img_u8, M, (W, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)

# ---------------- person mask (optional: text behind the head) ----------------
MASK_URL = "https://github.com/danielgatis/rembg/releases/download/v0.0.0/u2net_human_seg.onnx"
MODEL_DIR = os.environ.get("HN_MODELS", os.path.expanduser("~/.cache/heiniu"))
_sess = None
def mask_available():
    global _sess
    if _sess is not None: return _sess is not False
    try:
        import onnxruntime as ort
        path = os.path.join(MODEL_DIR, "u2net_human_seg.onnx")
        if not os.path.exists(path):
            os.makedirs(MODEL_DIR, exist_ok=True); urllib.request.urlretrieve(MASK_URL, path + ".part"); os.replace(path + ".part", path)
        _sess = ort.InferenceSession(path, providers=["CPUExecutionProvider"])
    except Exception as e:
        print("[mask] unavailable, falling back to text without occlusion:", e); _sess = False
    return _sess is not False
def person_mask(rgb_u8, blur=3.0):
    """Soft person matte (H, W, 1) in 0..1, or None when the model is unavailable."""
    if not mask_available(): return None
    import cv2
    H, W = rgb_u8.shape[:2]; inp = _sess.get_inputs()[0].name
    x = cv2.resize(rgb_u8, (320, 320), interpolation=cv2.INTER_AREA).astype(np.float32) / 255.0
    x = ((x - [0.485, 0.456, 0.406]) / [0.229, 0.224, 0.225]).transpose(2, 0, 1)[None].astype(np.float32)
    m = _sess.run(None, {inp: x})[0][0, 0]; m = (m - m.min()) / (m.max() - m.min() + 1e-6)
    m = np.clip((cv2.resize(m, (W, H)) - 0.35) / 0.3, 0, 1)
    return cv2.GaussianBlur(m, (0, 0), blur)[..., None]
def head_top(mask, default=520):
    if mask is None: return default
    H, W = mask.shape[:2]
    band = (mask[220:H - 220, int(W * 0.25):int(W * 0.75), 0] > 0.5).mean(axis=1); idx = np.where(band > 0.18)[0] + 220
    return int(idx[0]) if len(idx) else default

# ---------------- bundled binaries ship as plain-text base64 parts (each < 256 KiB, like the RNNoise model) ----------------
def bundled(rel):
    """path to a bundled binary (assets/<rel>): decoded once from assets/<rel>.b64.part* into ~/.cache/heiniu; None if missing"""
    src = os.path.join(ASSETS, rel)
    if os.path.exists(src): return src
    parts = sorted(glob.glob(src + ".b64.part*"), key=lambda p: int(p.rsplit("part", 1)[1]))
    if not parts: return None
    dst = os.path.join(MODEL_DIR, "bundled", rel)
    if not os.path.exists(dst):
        import base64
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        data = base64.b64decode("".join(open(p).read() for p in parts))
        open(dst + ".tmp", "wb").write(data); os.replace(dst + ".tmp", dst)
    return dst

# ---------------- face landmarks (captions never sit on the mouth or the eyes) ----------------
FACE_URLS = ["https://media.githubusercontent.com/media/opencv/opencv_zoo/main/models/face_detection_yunet/face_detection_yunet_2023mar.onnx",
             "https://github.com/opencv/opencv_zoo/raw/main/models/face_detection_yunet/face_detection_yunet_2023mar.onnx"]
_fdet = None
def _face_detector():
    """OpenCV YuNet (≈230 KB), bundled in assets/face (no download needed); False when it can't be loaded"""
    global _fdet
    if _fdet is not None: return _fdet
    _fdet = False
    if os.environ.get("HN_FACE") == "off": return _fdet
    try:
        import cv2
        path = bundled("face/face_detection_yunet_2023mar.onnx") or os.path.join(MODEL_DIR, "face_detection_yunet_2023mar.onnx")
        if not os.path.exists(path) or os.path.getsize(path) < 100_000:             # only if the bundled copy is missing
            os.makedirs(MODEL_DIR, exist_ok=True)
            for u in FACE_URLS:
                try:
                    urllib.request.urlretrieve(u, path + ".part")
                    if os.path.getsize(path + ".part") > 100_000: os.replace(path + ".part", path); break
                except Exception: pass
        _fdet = cv2.FaceDetectorYN.create(path, "", (320, 320), 0.6, 0.3, 20)
    except Exception as e:
        print("[face] landmarks unavailable, captions keep their default height:", e)
    return _fdet
def face_available(): return bool(_face_detector())
def face_points(rgb_u8, work_w=360):
    """the largest face's key heights in frame pixels: brow (top of the eyebrows), eyes, nose, lip (bottom of the lower lip), and x0/x1,
    or None. Mouth-corner landmarks drift up on an open mouth or a very close face, so the lower lip is the lower of two estimates."""
    det = _face_detector()
    if not det: return None
    import cv2
    H, W = rgb_u8.shape[:2]; k = work_w / W; small = cv2.resize(rgb_u8, (work_w, int(round(H * k))), interpolation=cv2.INTER_AREA)
    det.setInputSize((small.shape[1], small.shape[0]))
    _, faces = det.detect(cv2.cvtColor(small, cv2.COLOR_RGB2BGR))
    if faces is None or not len(faces): return None
    f = max(faces, key=lambda r: r[2] * r[3]) / k
    x, y, w, h = f[:4]; (rex, rey), (lex, ley), (nx, ny), (rmx, rmy), (lmx, lmy) = f[4:14].reshape(5, 2)
    eye = (rey + ley) / 2; mouth = (rmy + lmy) / 2; nose = ny
    lip = max(mouth + 0.16 * (mouth - eye), nose + 1.6 * (nose - eye))
    brow = eye - 0.55 * max(1.0, nose - eye)
    return dict(brow=float(brow), eyes=float(eye), nose=float(nose), lip=float(lip), x0=float(x), x1=float(x + w), top=float(y))

# ---------------- media helpers ----------------
def probe(path):
    import json
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,width,height,r_frame_rate,duration:format=duration",
                          "-of", "json", path], capture_output=True, text=True).stdout
    return json.loads(out)
def grab(path, t, w=1080, h=1920, vf=None):
    """One frame at time t as uint8 RGB, scaled/cropped to cover w x h."""
    chain = vf or f"scale={w}:{h}:force_original_aspect_ratio=increase:flags=lanczos,crop={w}:{h}"
    b = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{max(0, t):.3f}", "-i", path, "-frames:v", "1", "-vf", chain,
                        "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
    return np.frombuffer(b, np.uint8).reshape(h, w, 3).copy()
def sfx(name, sr=48000):
    """the four base sound effects, synthesised in code (no binary audio files in the plugin):
    boom = 50→60 Hz body thump, pop = 900 Hz blip, tick = 1.8 kHz click, whoosh = swelling band of air peaking at 0.45 s"""
    rng = np.random.default_rng({"boom": 1, "pop": 2, "tick": 3, "whoosh": 4}.get(name, 0))
    if name == "boom":
        t = np.arange(int(0.6 * sr)) / sr; f = 50 + 10 * t / 0.6; ph = 2 * np.pi * np.cumsum(f) / sr
        x = (np.sin(ph) + 0.18 * np.sin(2 * ph)) * np.exp(-t / 0.45) * np.minimum(1, t / 0.003)
        x *= 0.08 / np.abs(x).max()
    elif name in ("pop", "tick"):
        f, d, tau, pk = (900, 0.08, 0.045, 0.026) if name == "pop" else (1800, 0.05, 0.03, 0.031)
        t = np.arange(int(d * sr)) / sr; x = (np.sin(2 * np.pi * f * t) + 0.3 * np.sin(4 * np.pi * f * t)) * np.exp(-t / tau) * np.minimum(1, t / 0.0015); x *= pk / np.abs(x).max()
    elif name == "whoosh":
        n = int(0.8 * sr); t = np.arange(n) / sr; noise = rng.standard_normal(n)
        fq = np.fft.rfftfreq(n, 1 / sr); band = np.fft.irfft(np.fft.rfft(noise) * np.exp(-0.5 * ((fq - 3000) / 1400) ** 2), n)   # air around 3 kHz
        env = np.where(t < 0.12, 0, np.where(t < 0.45, np.sin(np.pi / 2 * (t - 0.12) / 0.33) ** 3, np.cos(np.pi / 2 * np.minimum(1, (t - 0.45) / 0.35)) ** 2))
        x = (band + 0.25 * np.sin(2 * np.pi * 560 * t)) * env; x *= 0.121 / np.abs(x).max()
    else: raise ValueError(f"unknown sound {name}")
    x = x.astype(np.float32); return np.stack([x, x], 1)

# ---------------- timeline expansion (speed ramps) ----------------
def expand_timeline(timeline, default_speed=1.0):
    """A clip with "ramp": [{from, to, speed, mute?}] becomes several clip pieces (frame-exact cuts at the ramp edges).
    Every piece keeps the item's captions/overlays (each only draws inside its own time range) and remembers its beat
    index in "_beat"; later pieces drop whip_in/push so the beat still reads as one shot."""
    out = []
    for bi, it in enumerate(timeline):
        if it.get("type", "clip") != "clip" or not it.get("ramp"):
            d = dict(it); d["_beat"] = bi; out.append(d); continue
        a, b = float(it["in"]), float(it["out"]); base = float(it.get("speed", default_speed)); cur = a; pieces = []
        for r in sorted(it["ramp"], key=lambda r: float(r["from"])):
            r0, r1 = max(a, float(r["from"])), min(b, float(r["to"]))
            if r1 <= r0: continue
            if r0 > cur + 1e-3: pieces.append((cur, r0, base, False))
            pieces.append((r0, r1, float(r.get("speed", 3.0)), bool(r.get("mute", True)))); cur = r1
        if cur < b - 1e-3: pieces.append((cur, b, base, False))
        for k, (x, y, sp, mu) in enumerate(pieces):
            d = dict(it); d.pop("ramp", None); d.update({"in": x, "out": y, "speed": sp, "_beat": bi})
            if k > 0: d["whip_in"] = False; d["push"] = 0
            if mu: d["_mute"] = True; d["normalize"] = False
            if sp >= 1.5: d["_fast"] = sp
            out.append(d)
    return out

# ---------------- word-locked timing ----------------
TIME_START_KEYS = {"at", "start", "send", "show", "type_at", "heart_at", "reply_at", "from", "click_at", "zoom_at"}
TIME_END_KEYS = {"end", "until", "to"}
def load_chars(words_path):
    """words.json (transcribe.py) → {file basename: [(char, t), …]} in source seconds"""
    import json
    out = {}
    for f in json.load(open(words_path)):
        cs = []
        for ph in f.get("phrases", []): cs += [(c, float(t)) for c, t in ph.get("chars", [])]
        out[os.path.basename(f["file"])] = cs
    return out
def resolve_words(spec, spec_dir, lead=0.067):
    """Any time field may name a word instead of a number: "@6萬", "@6萬#2" (2nd time it is said), or
    {"word": "6萬", "n": 1, "offset": -0.067}. Start-type fields land `lead` (2 frames) before the word starts —
    editors cut on anticipation; end-type fields land just after the word ends. Search is limited to the clip."""
    wp = spec.get("words")
    if not wp: return apply_density(spec)
    chars = load_chars(wp if os.path.isabs(wp) else os.path.join(spec_dir, wp))
    def find(src, a, b, word, n):
        cs = chars.get(os.path.basename(src)) or chars.get(os.path.basename(os.path.realpath(os.path.join(spec_dir, src))), [])
        w = word.replace(" ", ""); seq = [(c, t) for c, t in cs if c.strip() and a - 0.3 <= t <= b + 0.3]; s_ = "".join(c for c, _ in seq); k, pos = 0, -1
        while k < n:
            pos = s_.find(w, pos + 1)
            if pos < 0: raise ValueError(f"word 「{word}」 (#{n}) not found in {src} {a:.2f}–{b:.2f}s")
            k += 1
        t0 = seq[pos][1]; j = pos + len(w); t1 = seq[j][1] if j < len(seq) else seq[pos + len(w) - 1][1] + 0.28
        return t0, t1
    def in_captions(it, word, n):
        """find `word` in the clip's corrected captions and time it with the same per-character alignment the captions use"""
        try: from captions import caption_times
        except Exception: return None
        cs = chars.get(os.path.basename(it["src"]), []); w = word.replace(" ", ""); k = 0
        for c in it.get("captions", []):
            if not isinstance(c.get("start"), (int, float)) or not isinstance(c.get("end"), (int, float)): continue
            txt = c["text"]; flat = txt.replace(" ", ""); pos = -1
            while True:
                pos = flat.find(w, pos + 1)
                if pos < 0: break
                k += 1
                if k == n:
                    idx = [j for j, ch in enumerate(txt) if ch != " "]; j0 = idx[pos]; j1 = idx[pos + len(w) - 1]
                    tm = caption_times(cs, txt, float(c["start"]), float(c["end"]))
                    return tm[j0], (tm[j1 + 1] if j1 + 1 < len(tm) else float(c["end"]))
        return None
    def walk(x, it, key=None):
        if isinstance(x, dict) and "word" in x and set(x) <= {"word", "n", "offset"}:
            try: t0, t1 = find(it["src"], float(it.get("in", 0)), float(it.get("out", 1e9)), x["word"], int(x.get("n", 1)))
            except ValueError:
                hit = in_captions(it, x["word"], int(x.get("n", 1)))       # the transcript misheard it: look in the corrected captions
                if hit is None: raise
                t0, t1 = hit
            return (t1 + float(x.get("offset", 0.03))) if key in TIME_END_KEYS else (t0 + float(x.get("offset", -lead)))
        if isinstance(x, str) and x.startswith("@") and key in TIME_START_KEYS | TIME_END_KEYS:
            w, _, n = x[1:].partition("#"); return walk({"word": w, "n": int(n or 1)}, it, key)
        if isinstance(x, dict): return {k: walk(v, it, k) for k, v in x.items()}
        if isinstance(x, list): return [walk(v, it, key) for v in x]
        return x
    spec = dict(spec); spec["timeline"] = [walk(it, it) if it.get("src") and it.get("type", "clip") in ("clip", "freeze") else it for it in spec["timeline"]]
    return apply_density(spec)

# ---------------- visual density (Visual Brain): each visual may carry "tier": core | extra | bonus ----------------
TIERED = ("cutaway", "show", "diagram", "ui", "phone", "chart", "checklist", "bg", "headlines", "bubbles", "prompts", "bigwords", "punch", "sticker", "framebreak", "doodle")
DENSITY = {"calm": ("core",), "balanced": ("core", "extra"), "high": ("core", "extra", "bonus")}
def apply_density(spec):
    """drop the visuals the chosen visual_intensity leaves out (calm = core only, balanced = core + extra, high = everything)"""
    keep = DENSITY.get(spec.get("visual_intensity", "balanced"), DENSITY["balanced"])
    tl = []
    for it in spec["timeline"]:
        if it.get("type", "clip") != "clip": tl.append(it); continue
        it = dict(it)
        for k in TIERED:
            v = it.get(k)
            if isinstance(v, list):
                v2 = [x for x in v if not isinstance(x, dict) or x.get("tier", "core") in keep]
                if v2: it[k] = v2
                else: it.pop(k)
            elif isinstance(v, dict) and v.get("tier", "core") not in keep: it.pop(k)
        tl.append(it)
    spec = dict(spec); spec["timeline"] = tl; return spec
def density_counts(spec):
    """how many visuals each intensity would show — for the room's 畫面密度 switch"""
    n = {t: 0 for t in ("core", "extra", "bonus")}
    for it in spec["timeline"]:
        for k in TIERED:
            v = it.get(k)
            for x in (v if isinstance(v, list) else [v] if v else []):
                if isinstance(x, dict) and k not in ("punch",): n[x.get("tier", "core")] = n.get(x.get("tier", "core"), 0) + 1
    return {"calm": n["core"], "balanced": n["core"] + n["extra"], "high": n["core"] + n["extra"] + n["bonus"]}
TEASER_TR_DUR = {"vhs": 0.8, "rewind": 0.7, "whip": 0.4, "card": 0.9}
TEASER_TR_BY_STYLE = {"impact": "vhs", "news": "whip", "editorial": "card", "minimal": "rewind", "vlog": "card", "product": "whip"}
TEASER_TR_NAME = {"vhs": "VHS 倒帶", "rewind": "快速倒轉", "whip": "甩鏡", "card": "字卡"}
def teaser_cfg(spec):
    """flash-forward hook: top-level "teaser" (true / {text, rewind_text, dur, rewind}) or any clip carrying "teaser". None when off."""
    if spec.get("teaser") is False: return None
    top = spec.get("teaser"); marked = any(isinstance(it, dict) and it.get("teaser") for it in spec.get("timeline", []))
    if not top and not marked: return None
    # how the teaser gets back to the start — varied per style so every creator's videos don't share one look
    tr = (top if isinstance(top, dict) else {}).get("transition") or TEASER_TR_BY_STYLE.get(spec.get("template"), "vhs")
    c = dict(text="先看結果", rewind_text="", dur=2.0, transition=tr, rewind=TEASER_TR_DUR.get(tr, 0.8)); c.update(top if isinstance(top, dict) else {})
    c["transition"] = tr if tr in TEASER_TR_DUR else "vhs"
    for it in spec.get("timeline", []):
        if isinstance(it, dict) and isinstance(it.get("teaser"), dict) and "dur" in it["teaser"]: c["dur"] = float(it["teaser"]["dur"])
    return c
def teaser_frames(spec, fps):
    """frames the teaser + its rewind add at the start of the video (storyboard / SRT shift everything by this)"""
    c = teaser_cfg(spec)
    return 0 if not c else int(round(float(c["dur"]) * fps)) + int(round(float(c["rewind"]) * fps))
def end_frames(spec, fps):
    r = spec.get("rewind")
    return int(round(float((r if isinstance(r, dict) else {}).get("dur", 1.6)) * fps)) if r else 0
def spring(p):
    """ease-out with ~6% overshoot — for pops (bubbles, cards, ticks)"""
    p = min(max(p, 0.0), 1.0); return 1 - math.exp(-7 * p) * math.cos(8.5 * p) if p < 1 else 1.0
