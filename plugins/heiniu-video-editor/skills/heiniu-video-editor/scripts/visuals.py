"""Visual Brain layer — "you say it, it shows up". Three ways to SHOW what is being said, all word-locked like every other effect:

  cutaway  (PROVE / SHOW)  the picture switches to a screenshot / screen recording / photo while the voice keeps going
           [{src, start, end?, fit?: "cover"|"contain", focus?: [x0, y0, x1, y1], zoom_at?, circle?: {at, label?},
             tag?: "實際畫面", captions_over?: true}]
           focus = the part of the picture that matters (fractions 0–1 of the fitted frame): the shot starts on the whole
           screenshot, then pushes in until the focus fills the frame (at `zoom_at`, default 0.35 s in). `circle` draws a
           red ring round the focus at `at`, with an optional label pill. A small 「● 實際畫面」 tag says it is the real thing.
  show     (SHOW)          a picture card pops in beside the head — the thing that was just named
           [{start, end?, src?: image, title, sub?, side?: "right"|"left", top?: 470, width?: 330, tilt?}]
  diagram  (EXPLAIN)       a flow that builds node by node as each step is said, and can collapse into a shorter flow
           {start, end?, title?, y?: 1070, items: [{text, at, sub?}], collapse?: {at, items: [{text}], label?}}

Rules (references/visual_brain.md): evidence > demonstration > illustration > decoration; never a generated picture as proof;
cutaways only from the creator's own material; one idea per visual; leave FEEL / NOTHING beats on the face.
"""
import math, os, subprocess
import numpy as np, cv2
from PIL import Image, ImageDraw
from hn_common import F, eq, smooth, spring, shadow, to_np, over

CARD = (247, 243, 234); MUTED = (138, 130, 116); INKT = (26, 26, 28)
def has_cjk(s): return any(ord(ch) > 0x2E7F for ch in s)

class Visuals:
    def __init__(self, W, H, S, P, FPS, src_path, cache):
        self.W, self.H, self.S, self.P, self.FPS, self.src_path, self.cache = W, H, S, P, FPS, src_path, cache
        self.EM = tuple(P["accent"]); self.IV = tuple(P["ivory"]); self.INK = tuple(P["ink"]); self.RED = tuple(P.get("seal", (214, 48, 39)))

    # ---------------- helpers ----------------
    def _c(self, key, fn):
        if key not in self.cache:
            if len(self.cache) > 60: self.cache.pop(next(iter(self.cache)))
            self.cache[key] = fn()
        return self.cache[key]
    def frames(self, src, n, fit):
        """picture or video → list of uint8 W×H frames (cover = fill and crop; contain = whole picture on a blurred, dimmed copy)"""
        W, H = self.W, self.H
        def mk():
            p = self.src_path(src)
            if os.path.splitext(p)[1].lower() in (".png", ".jpg", ".jpeg", ".webp"): raw = [np.asarray(Image.open(p).convert("RGB"))]
            else:
                pr = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v", "-show_entries", "stream=width,height", "-of", "csv=p=0", p], capture_output=True, text=True).stdout.split(",")
                vw, vh = int(pr[0]), int(pr[1]); sc = min(1.0, 1440 / max(vw, vh)); vw, vh = int(vw * sc) // 2 * 2, int(vh * sc) // 2 * 2
                b = subprocess.run(["ffmpeg", "-v", "error", "-i", p, "-frames:v", str(n), "-vf", f"scale={vw}:{vh},fps={self.FPS}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
                k = len(b) // (vw * vh * 3); raw = list(np.frombuffer(b[:k * vw * vh * 3], np.uint8).reshape(k, vh, vw, 3)) or [np.zeros((vh, vw, 3), np.uint8)]
            out = []
            for im in raw:
                h0, w0 = im.shape[:2]
                if fit == "cover":
                    sc = max(W / w0, H / h0); r = cv2.resize(im, (int(w0 * sc) + 1, int(h0 * sc) + 1), interpolation=cv2.INTER_AREA)
                    y0, x0 = (r.shape[0] - H) // 2, (r.shape[1] - W) // 2; out.append(r[y0:y0 + H, x0:x0 + W].copy())
                else:
                    sc = max(W / w0, H / h0); bg = cv2.resize(im, (int(w0 * sc) + 1, int(h0 * sc) + 1), interpolation=cv2.INTER_AREA)
                    y0, x0 = (bg.shape[0] - H) // 2, (bg.shape[1] - W) // 2; bg = cv2.GaussianBlur(bg[y0:y0 + H, x0:x0 + W], (0, 0), 30)
                    bg = (bg.astype(np.float32) * 0.55).astype(np.uint8)
                    sc = min(W * 0.94 / w0, H * 0.82 / h0); fw, fh = int(w0 * sc), int(h0 * sc); fg = cv2.resize(im, (fw, fh), interpolation=cv2.INTER_AREA)
                    x, y = (W - fw) // 2, int((H - fh) * 0.42); bg[y:y + fh, x:x + fw] = fg; out.append(bg)
            return out
        return self._c(("vis_frames", src, n, fit), mk)

    # ---------------- cutaway: replaces the picture, the voice keeps going ----------------
    def cutaway(self, it, t, to_out, seg_end):
        """returns (uint8 frame, cutaway spec) when a cutaway is on screen at output time t, else (None, None)"""
        for cu in it.get("cutaway", []):
            t0 = to_out(cu["start"]); t1 = to_out(cu["end"]) if "end" in cu else seg_end
            if not (t0 <= t < t1): continue
            fit = cu.get("fit", "cover"); fr = self.frames(cu["src"], int((t1 - t0) * self.FPS) + 2, fit)
            img = fr[min(len(fr) - 1, int((t - t0) * self.FPS))]
            W, H = self.W, self.H; box = (0.0, 0.0, 1.0, 1.0)
            if cu.get("focus"):
                fx0, fy0, fx1, fy1 = cu["focus"]; tz = to_out(cu["zoom_at"]) if "zoom_at" in cu else t0 + 0.35
                u = smooth((t - tz) / 0.75)
                cx, cy = (fx0 + fx1) / 2, (fy0 + fy1) / 2; fw_, fh_ = (fx1 - fx0) / 0.86, (fy1 - fy0) / 0.86
                tw = min(1.0, max(fw_, fh_))                                        # window as a fraction of W and of H → keeps 9:16
                w_ = 1 + (tw - 1) * u; h_ = w_
                x0 = min(max((0.5 + (cx - 0.5) * u) - w_ / 2, 0), 1 - w_); y0 = min(max((0.5 + (cy - 0.5) * u) - h_ / 2, 0), 1 - h_)
                box = (x0, y0, x0 + w_, y0 + h_)
                M = np.float32([[1 / w_, 0, -x0 * W / w_], [0, 1 / h_, -y0 * H / h_]])
                img = cv2.warpAffine(img, M, (W, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
            k = (t - t0) / 0.14                                                   # 0.14 s entrance: a tiny settle so the cut reads as intentional
            if k < 1: img = cv2.resize(img[int(H * 0.02 * (1 - k)):H - int(H * 0.02 * (1 - k)), int(W * 0.02 * (1 - k)):W - int(W * 0.02 * (1 - k))], (W, H))
            out = img.astype(np.float32) / 255
            out = self._proof_marks(out, cu, t, t0, t1, to_out, box)
            return (np.clip(out * 255, 0, 255).astype(np.uint8), cu)
        return None, None
    def _proof_marks(self, fr, cu, t, t0, t1, to_out, box):
        S, W, H = self.S, self.W, self.H
        # screenshots are often bright: dim the top (style header) and the caption band so text on top stays readable
        g = np.zeros((H, 1, 1), np.float32); top_h, cap0, cap1 = S(340), S(1150), S(1620)
        g[:top_h, 0, 0] = np.linspace(0.62, 0.0, top_h); g[cap0:cap1, 0, 0] = 0.5 * np.sin(np.linspace(0, np.pi, cap1 - cap0))
        fr = fr * (1 - g * float(cu.get("dim", 1.0)))
        im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
        tag = cu.get("tag", "實際畫面")
        if tag:
            a = eq((t - t0 - 0.1) / 0.3); fn = F("sans", S(28)); tw = d.textlength(tag, font=fn)
            x, y = S(56), S(cu.get("tag_y", 300))
            d.rounded_rectangle([x, y, x + tw + S(62), y + S(54)], S(27), fill=(20, 20, 22, int(210 * a)))
            d.ellipse([x + S(20), y + S(20), x + S(34), y + S(34)], fill=self.RED + (int(255 * a),))
            d.text((x + S(44), y + S(9)), tag, font=fn, fill=(255, 255, 255, int(255 * a)))
        ci = cu.get("circle")
        if ci and cu.get("focus"):
            tc = to_out(ci["at"]) if "at" in ci else t0 + 1.0
            if t >= tc:
                p = smooth((t - tc) / 0.45); fx0, fy0, fx1, fy1 = ci.get("box", cu["focus"])
                bx0, by0, bx1, by1 = box; sx, sy = W / (bx1 - bx0), H / (by1 - by0)
                X0, Y0, X1, Y1 = (fx0 - bx0) * sx, (fy0 - by0) * sy, (fx1 - bx0) * sx, (fy1 - by0) * sy
                pad = S(26); X0, Y0, X1, Y1 = X0 - pad, Y0 - pad, X1 + pad, Y1 + pad
                d.arc([X0, Y0, X1, Y1], -100, -100 + 370 * p, fill=self.RED + (255,), width=max(3, S(11)))
                if ci.get("label") and p > 0.6:
                    q = eq((t - tc - 0.3) / 0.35); fn = F("sans", S(40)) if has_cjk(ci["label"]) else F("mono", S(40)); lw = d.textlength(ci["label"], font=fn)
                    lx = min(max((X0 + X1) / 2 - lw / 2 - S(26), S(56)), S(930) - lw - S(52)); ly = Y1 + S(18) + (1 - q) * S(16)
                    if ly + S(78) > S(1500): ly = Y0 - S(96) - (1 - q) * S(16)
                    d.rounded_rectangle([lx, ly, lx + lw + S(52), ly + S(76)], S(38), fill=self.RED + (int(240 * q),))
                    d.text((lx + S(26), ly + S(12)), ci["label"], font=fn, fill=(255, 255, 255, int(255 * q)))
        return over(fr, to_np(im))

    # ---------------- show: a picture card beside the head ----------------
    def _show_card(self, c):
        S = self.S
        def mk():
            w = S(c.get("width", 330)); pad = S(16); tf = F("sans", S(34)); sf = F("sans_m", S(24))
            thumb_h = int(w * 0.62) if c.get("src") else 0
            h = pad + thumb_h + (S(14) if thumb_h else 0) + S(44) + (S(34) if c.get("sub") else 0) + pad
            im = Image.new("RGBA", (w + S(60), h + S(60)), (0, 0, 0, 0)); d = ImageDraw.Draw(im); o = S(30)
            d.rounded_rectangle([o, o, o + w, o + h], S(26), fill=CARD + (252,), outline=(255, 255, 255, 220), width=max(1, S(2)))
            y = o + pad
            if thumb_h:
                src = Image.open(self.src_path(c["src"])).convert("RGB"); iw, ih = w - 2 * pad, thumb_h
                fx = c.get("thumb_focus")                                       # optional crop of the picture: [x0, y0, x1, y1] fractions
                if fx: src = src.crop((int(fx[0] * src.width), int(fx[1] * src.height), int(fx[2] * src.width), int(fx[3] * src.height)))
                sc = max(iw / src.width, ih / src.height); src = src.resize((int(src.width * sc) + 1, int(src.height * sc) + 1), Image.LANCZOS)
                src = src.crop(((src.width - iw) // 2, (src.height - ih) // 2, (src.width - iw) // 2 + iw, (src.height - ih) // 2 + ih))
                m = Image.new("L", (iw, ih), 0); ImageDraw.Draw(m).rounded_rectangle([0, 0, iw - 1, ih - 1], S(16), fill=255)
                im.paste(src, (o + pad, y), m); y += thumb_h + S(14)
            d.text((o + pad + S(4), y), c.get("title", ""), font=tf, fill=INKT + (255,)); y += S(44)
            if c.get("sub"): d.text((o + pad + S(4), y), c["sub"], font=sf, fill=MUTED + (255,))
            return shadow(im, (0, S(14)), S(22), 0.38)
        return self._c(("vis_show", id(c)), mk)
    def draw_show(self, comp, t, it, to_out, seg_end, rects, face_fn=None, cam=None):
        W, H, S = self.W, self.H, self.S
        for c in it.get("show", []):
            t0 = to_out(c["start"]); t1 = to_out(c["end"]) if "end" in c else seg_end
            if not (t0 <= t < t1): continue
            card = self._show_card(c); side = c.get("side", "right")
            p = spring((t - t0) / 0.5); out = eq((t - (t1 - 0.25)) / 0.25) if (t > t1 - 0.25 and "end" in c) else 0
            tilt = float(c.get("tilt", 3 if side == "right" else -3)) * (1 - 0.6 * p)
            im = card.rotate(tilt, resample=Image.BICUBIC, expand=True)
            key = ("vis_show_pos", id(c), cam)               # re-placed on a camera cut (the face size changes), never mid-shot
            if key not in self.cache:                                         # place once, beside the face if there is room, else under the chin
                rx = (W - S(40) - im.width) if side == "right" else S(40) - S(30)
                if side == "right": rx = min(rx, S(950) - im.width + S(30))    # stay clear of the Reels button column
                ry = S(c.get("top", 470)) - S(30); fb = face_fn() if face_fn else None
                if fb:
                    fx0, fy0, fx1, fy1 = fb; cw, ch_ = im.width - S(60), im.height - S(60); gap = S(24)
                    room = (S(950) - (fx1 + gap)) if side == "right" else (fx0 - gap - S(40))
                    if room >= cw: rx = (fx1 + gap - S(30)) if side == "right" else (fx0 - gap - cw - S(30))
                    elif ry + S(30) < fy1 + gap and ry + S(30) + ch_ > fy0:                 # no room beside the face: drop below the chin
                        ry = min(int(fy1 + gap) - S(30), S(1240) - ch_)
                self.cache[key] = (rx, ry)
            rest_x, y = self.cache[key]
            x = int(rest_x + (1 - p) * (S(420) if side == "right" else -S(420)))
            lay = np.zeros((H, W, 4), np.float32); arr = to_np(im)
            xa, ya = max(0, x), max(0, y); xb, yb = min(W, x + im.width), min(H, y + im.height)
            if xb <= xa or yb <= ya: continue
            lay[ya:yb, xa:xb] = arr[ya - y:yb - y, xa - x:xb - x]
            comp = over(comp, lay, 1 - out); rects.append(("圖卡", xa + S(30), ya + S(30), xb - S(30), yb - S(30)))
        return comp

    # ---------------- diagram: a flow that builds as it is said ----------------
    def _node(self, text, sub, w, h, state):
        S = self.S
        def mk():
            im = Image.new("RGBA", (w + S(40), h + S(40)), (0, 0, 0, 0)); d = ImageDraw.Draw(im); o = S(20)
            fill = (24, 24, 27, 236) if state != "new" else (24, 24, 27, 246)
            d.rounded_rectangle([o, o, o + w, o + h], S(24), fill=fill, outline=(self.EM + (255,)) if state == "new" else (255, 255, 255, 46), width=max(1, S(3) if state == "new" else S(2)))
            size = S(40); fn = F("sans", size)
            while d.textlength(text, font=fn) > w - S(28) and size > S(24): size -= S(2); fn = F("sans", size)
            tw = d.textlength(text, font=fn); ty = o + (h - size) / 2 - (S(12) if sub else 0) - S(4)
            d.text((o + (w - tw) / 2, ty), text, font=fn, fill=self.IV + (255,))
            if sub:
                sf = F("sans_m", S(22)); sw = d.textlength(sub, font=sf); d.text((o + (w - sw) / 2, ty + size + S(8)), sub, font=sf, fill=(170, 165, 156, 255))
            return shadow(im, (0, S(10)), S(16), 0.45)
        return self._c(("vis_node", text, sub, w, h, state), mk)
    def _row(self, items, ats, t, y, alpha, squeeze=1.0):
        W, S = self.W, self.S; n = len(items); gap = S(46); total = S(968) * squeeze
        w = int((total - gap * (n - 1)) / n); h = S(118); x0 = int((S(930) + S(56)) / 2 - (w * n + gap * (n - 1)) / 2)
        im = Image.new("RGBA", (W, h + S(80)), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
        for k, itm in enumerate(items):
            ta = ats[k]
            if t < ta: break
            p = spring((t - ta) / 0.42); nxt = ats[k + 1] if k + 1 < n else None
            state = "new" if (nxt is None or t < nxt) and t - ta < 1.2 else "done"
            node = self._node(itm["text"], itm.get("sub"), w, h, state)
            sc = 0.7 + 0.3 * p; nw, nh = int(node.width * sc), int(node.height * sc)
            nd = node.resize((max(1, nw), max(1, nh)), Image.LANCZOS)
            cx = x0 + k * (w + gap) + w // 2; im.alpha_composite(nd, (int(cx - nw / 2), int(S(40) + h / 2 - nh / 2)))
            if k > 0:                                                        # arrow from the previous node, drawn as this one arrives
                q = eq((t - ta) / 0.3); ax0 = x0 + (k - 1) * (w + gap) + w + S(6); ax1 = ax0 + (gap - S(12)) * q; ay = S(40) + h // 2
                d.line([(ax0, ay), (ax1, ay)], fill=self.EM + (255,), width=max(2, S(6)))
                if q > 0.85: d.polygon([(ax1 + S(4), ay), (ax1 - S(12), ay - S(11)), (ax1 - S(12), ay + S(11))], fill=self.EM + (255,))
        arr = to_np(im); arr[..., 3] *= alpha
        lay = np.zeros((self.H, W, 4), np.float32); top = int(y - (h + S(80)) / 2); ya, yb = max(0, top), min(self.H, top + arr.shape[0])
        lay[ya:yb] = arr[ya - top:yb - top]
        return lay
    def draw_diagram(self, comp, t, it, to_out, seg_end, rects):
        dg = it.get("diagram")
        if not dg: return comp
        S = self.S; t0 = to_out(dg["start"]); t1 = to_out(dg["end"]) if "end" in dg else seg_end
        if not (t0 <= t < t1): return comp
        y = S(dg.get("y", 1070)); fade = 1 - (eq((t - (t1 - 0.25)) / 0.25) if t > t1 - 0.25 and "end" in dg else 0)
        items = dg["items"]; ats = [to_out(x["at"]) for x in items]
        col = dg.get("collapse"); tc = to_out(col["at"]) if col else None
        if dg.get("title"):
            im = Image.new("RGBA", (self.W, S(60)), (0, 0, 0, 0)); d = ImageDraw.Draw(im); fn = F("sans_m", S(26)); a = eq((t - t0) / 0.3) * fade
            tw = d.textlength(dg["title"], font=fn); tx = (S(986) - tw) / 2
            d.rounded_rectangle([tx - S(22), S(4), tx + tw + S(22), S(52)], S(24), fill=(20, 20, 22, int(190 * a)))
            d.text((tx, S(10)), dg["title"], font=fn, fill=(243, 238, 228, int(240 * a)))
            lay = np.zeros((self.H, self.W, 4), np.float32); top = y - S(140); lay[top:top + S(60)] = to_np(im); comp = over(comp, lay)
        if not col or t < tc:
            comp = over(comp, self._row(items, ats, t, y, fade))
        else:
            u = smooth((t - tc) / 0.45)
            if u < 1: comp = over(comp, self._row(items, ats, t, y, fade * (1 - u), squeeze=1 - 0.45 * u))
            new = col["items"]; nats = [tc + 0.25 + 0.18 * k for k in range(len(new))]
            comp = over(comp, self._row(new, nats, t, y, fade))
            if col.get("label") and t > tc + 0.4:
                q = eq((t - tc - 0.4) / 0.35) * fade; im = Image.new("RGBA", (self.W, S(80)), (0, 0, 0, 0)); d = ImageDraw.Draw(im); fn = F("sans", S(36))
                lw = d.textlength(col["label"], font=fn); lx = (S(986) - lw) / 2 - S(24)
                d.rounded_rectangle([lx, S(6), lx + lw + S(48), S(70)], S(32), fill=self.EM + (int(240 * q),)); d.text((lx + S(24), S(14)), col["label"], font=fn, fill=INKT + (int(255 * q),))
                lay = np.zeros((self.H, self.W, 4), np.float32); top = y + S(96); lay[top:top + S(80)] = to_np(im); comp = over(comp, lay)
        rects.append(("流程圖", S(56), y - S(80), S(930), y + S(80)))
        return comp

    # ---------------- sound ----------------
    @staticmethod
    def sfx(it, to_out):
        ev = []
        for cu in it.get("cutaway", []):
            ev.append((to_out(cu["start"]) - 0.03, "swish", 0.7))
            if cu.get("circle"): ev.append((to_out(cu["circle"]["at"]) if "at" in cu["circle"] else to_out(cu["start"]) + 1.0, "swish", 0.45))
        for c in it.get("show", []): ev.append((to_out(c["start"]), "pop", 0.8))
        dg = it.get("diagram")
        if dg:
            for x in dg["items"]: ev.append((to_out(x["at"]), "tick", 0.85))
            if dg.get("collapse"): ev.append((to_out(dg["collapse"]["at"]), "whoosh", 0.6))
        return ev
