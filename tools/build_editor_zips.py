"""Rebuild the two downloads on /edit from the plugin in this repo, so they never fall behind the marketplace version.

usage:  python3 tools/build_editor_zips.py          # writes edit/heiniu-video-editor.zip (skill, Free plan) + edit/heiniu-video-editor-plugin.zip
        python3 tools/build_editor_zips.py --check  # exit 1 if either zip is missing or not the current version
Deterministic: fixed timestamps and order, no caches, so an unchanged plugin gives a byte-identical zip.
"""
import os, sys, json, zipfile, io

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PLUGIN = os.path.join(ROOT, "plugins", "heiniu-video-editor")
SKILL = os.path.join(PLUGIN, "skills", "heiniu-video-editor")
OUT_SKILL = os.path.join(ROOT, "edit", "heiniu-video-editor.zip")
OUT_PLUGIN = os.path.join(ROOT, "edit", "heiniu-video-editor-plugin.zip")
SKIP = ("__pycache__", ".DS_Store", ".pyc")

def files(base):
    for d, dirs, fs in os.walk(base):
        dirs[:] = sorted(x for x in dirs if x not in SKIP)
        for f in sorted(fs):
            if not f.endswith(SKIP) and f not in SKIP: yield os.path.join(d, f)

def build(base, prefix):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for p in files(base):
            zi = zipfile.ZipInfo(os.path.join(prefix, os.path.relpath(p, base)).replace(os.sep, "/"), (1980, 1, 1, 0, 0, 0))
            zi.external_attr = 0o644 << 16; zi.compress_type = zipfile.ZIP_DEFLATED
            z.writestr(zi, open(p, "rb").read())
    return buf.getvalue()

def version(): return json.load(open(os.path.join(PLUGIN, ".claude-plugin", "plugin.json")))["version"]

def zip_version(path):
    try:
        with zipfile.ZipFile(path) as z:
            name = next(n for n in z.namelist() if n.endswith(".claude-plugin/plugin.json") or n == ".claude-plugin/plugin.json")
            return json.loads(z.read(name))["version"]
    except Exception: return None

if __name__ == "__main__":
    want = {OUT_SKILL: build(SKILL, "heiniu-video-editor"), OUT_PLUGIN: build(PLUGIN, "")}
    if "--check" in sys.argv:
        stale = [os.path.relpath(p, ROOT) for p, data in want.items() if not os.path.exists(p) or open(p, "rb").read() != data]
        if stale: print(f"FAIL: rebuild with tools/build_editor_zips.py (plugin {version()}): " + ", ".join(stale)); sys.exit(1)
        print(f"PASS: /edit downloads match heiniu-video-editor {version()}"); sys.exit(0)
    for p, data in want.items(): open(p, "wb").write(data); print(f"→ {os.path.relpath(p, ROOT)} {len(data) / 1024:.0f} KB")
    print("plugin zip version:", zip_version(OUT_PLUGIN), "· plugin.json:", version())
