"""Other ideas (其他做法) — render each alternative treatment of a beat on its own, so the room can show them side by side.

A clip lists its alternatives as patches (written by Claude, one line each on what changes and why):
  "alts": [{"id": "B", "name": "手機畫面", "desc": "儀表板在手機裡，臉留在畫面上", "patch": {"phone": {...}}, "drop": ["cutaway"]}, ...]
`patch` sets fields on the clip, `drop` removes fields. The current treatment is always option 「目前」.

usage:  python3 alts.py edit.json [--beats 4,5] [--preview]     → _render/alts/alts.json + one short clip per option
Each option renders only that beat (segments come from the render cache, so it takes ~20–40 s per option).
"""
import sys, os, json, copy, argparse, subprocess
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)

def patched(it, alt):
    it = copy.deepcopy(it)
    for k in alt.get("drop", []): it.pop(k, None)
    for k, v in (alt.get("patch") or {}).items(): it[k] = copy.deepcopy(v)
    it.pop("alts", None); return it

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("spec"); ap.add_argument("--beats"); a = ap.parse_args()
    D = os.path.dirname(os.path.abspath(a.spec)); spec = json.load(open(a.spec)); od = os.path.join(D, "_render", "alts"); os.makedirs(od, exist_ok=True)
    want = {int(x) for x in a.beats.split(",")} if a.beats else None
    meta_p = os.path.join(od, "alts.json"); meta = json.load(open(meta_p)) if os.path.exists(meta_p) else {}
    for i, it in enumerate(spec["timeline"]):
        n = i + 1
        if it.get("type", "clip") != "clip" or not it.get("alts") or (want and n not in want): continue
        opts = [dict(id="now", name="目前", desc="現在這版的做法", patch={}, drop=[])] + it["alts"]; out = []
        for o in opts:
            sub = {k: v for k, v in spec.items() if k not in ("teaser", "loop", "rewind", "signature", "credit", "timeline", "teaser_skip")}
            sub["timeline"] = [patched(it, o)]; sub["name"] = f"alt_b{n:02d}_{o['id']}"
            sp = os.path.join(D, f".alt_b{n:02d}_{o['id']}.json"); json.dump(sub, open(sp, "w"), ensure_ascii=False)
            f = os.path.join(od, f"b{n:02d}_{o['id']}.mp4")
            r = subprocess.run([sys.executable, os.path.join(HERE, "render.py"), sp, "--preview", "--out", f, "--work", os.path.join(od, "w")], capture_output=True, text=True)
            os.remove(sp)
            if r.returncode: print(r.stdout[-800:], r.stderr[-1500:]); raise SystemExit(f"beat {n} option {o['id']} failed")
            out.append(dict(id=o["id"], name=o["name"], desc=o.get("desc", ""), name_en=o.get("name_en", ""), desc_en=o.get("desc_en", ""), file=f)); print(f"✓ 第 {n:02d} 拍 · {o['id']} {o['name']}", flush=True)
        meta[str(n)] = out
    json.dump(meta, open(meta_p, "w"), ensure_ascii=False, indent=1); print("→", meta_p)
