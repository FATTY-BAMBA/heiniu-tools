<p align="center">
  <img src="media/editor/hero_before_after.webp" alt="Raw phone take with a retake and pauses, next to the edit: tight cuts, punch-ins and English captions" width="540">
</p>

<h1 align="center">Heiniu Video Editor</h1>

<p align="center">
  <b>Zero-API-key talking-head Reels editor for Claude. English + bilingual EN/ZH.</b><br>
  Drop in your raw takes, stumbles included. Get back a captioned 9:16 Reel. Change anything with one sentence.
</p>

<p align="center">
  <a href="README.zh-TW.md">繁體中文</a> ·
  <a href="https://fattybamba.com/edit/">Website</a> ·
  <a href="#quick-start">Quick start</a> ·
  <a href="#how-it-works">How it works</a> ·
  <a href="plugins/heiniu-video-editor/skills/heiniu-video-editor/SKILL.md">SKILL.md</a>
</p>

---

## Why Heiniu

- **No API keys, no `.env` file.** Speech-to-text runs inside Claude's own sandbox (SenseVoice). Nothing to sign up for.
- **Works in a normal Claude chat**, not only in a terminal: turn on code execution, attach your clip, type `/heiniu-video-editor`.
- **You review it like an editor would.** A review page plays the cut beat by beat, shows how each beat was edited and the other ideas it tried, flags slow spots, and takes your notes beat by beat.
- **Captions done properly in English, Traditional Chinese and mixed lines.** "Claude Code" stays whole inside a Chinese line; fonts never fall back to boxes; captions keep off your mouth and eyes.

## What you get

| English | 繁體中文 | Mixed EN/ZH |
|:---:|:---:|:---:|
| <img src="media/editor/showcase_en.webp" width="230" alt="English captions, whole-word highlight"> | <img src="media/editor/showcase_zh.webp" width="230" alt="Chinese captions with a big word behind the head"> | <img src="media/editor/showcase_mix.webp" width="230" alt="Mixed Chinese line with an English term"> |

From one raw shoot, the editor:

| | |
|---|---|
| **Picks the takes** | Reads a compact transcript (`takes_packed.md`) with retakes ↺, false starts ✂ and fillers marked, keeps the cleanest take of each line, drops the rest. |
| **Cuts cleanly** | Every cut is checked against the audio before rendering and in the finished video: no clipped word endings or onsets, no dead air, no clicks or flash frames. Flagged cuts are moved and only those beats re-render. |
| **Cleans the voice** | Noise removal sized to each take, light studio EQ, de-essing, compression, −14 LUFS for Reels and TikTok. |
| **Keeps the picture moving** | Second-camera punch-ins, push-ins and cutaways timed to words. A close-up steps back when it would leave the caption nowhere to go. |
| **Shows what you're saying** | Real screenshots as cutaways, picture cards beside your head, step diagrams that build word by word, giant words behind your head. |
| **Captions** | Word-by-word highlight. English: 2–4 words a line, whole words light up. One height per beat, under the chin or at the bottom of the safe zone — never on the forehead. 5–6 colour sets per style, or your own colours. |
| **Finishes it** | Cover frame, optional "result first" opening, comment CTA ending, seamless loop, sound effects. |
| **Checks itself** | Lip sync, leftover silences, captions inside Instagram/TikTok safe zones, nothing covering your face, every cut. |

## Six looks

| Bold | Magazine | Minimal | Breaking News | Cinematic Vlog | Unboxing |
|:---:|:---:|:---:|:---:|:---:|:---:|
| <img src="media/editor/style_impact.webp" width="130" alt="Bold"> | <img src="media/editor/style_editorial.webp" width="130" alt="Magazine"> | <img src="media/editor/style_minimal.webp" width="130" alt="Minimal"> | <img src="media/editor/style_news.webp" width="130" alt="Breaking News"> | <img src="media/editor/style_vlog.webp" width="130" alt="Cinematic Vlog"> | <img src="media/editor/style_product.webp" width="130" alt="Unboxing"> |

You see all six on **your own clip** before the first cut, and you can switch looks — or just the caption colours — at any time.

## Change it with one sentence

```
tighter cuts
bigger captions
make the highlight pink
cut beat 3
switch to Minimal
make the opening a magazine cover
change the hook text to "I almost quit"
```

Or open the review page, play each beat, mark it **OK** or **Change**, pick caption colours, and press send.

## Quick start

**In the Claude app (no terminal)**
1. Turn on **Settings → Capabilities → Code execution and file creation**.
2. **Customize → Plugins → Add → Add marketplace** → `FATTY-BAMBA/heiniu-tools` → add **heiniu-video-editor**. It updates automatically.
3. Attach your clip and type `/heiniu-video-editor`.

**Claude Code**
```bash
claude plugin marketplace add FATTY-BAMBA/heiniu-tools
claude plugin install heiniu-video-editor@heiniu-tools
```

<details>
<summary>Free plan, manual install, requirements</summary>

- **Free plan:** download [`heiniu-video-editor.zip`](edit/heiniu-video-editor.zip) (don't unzip it) → **Customize → Skills → ＋ → Upload skill**. Re-download it for new versions.
- **Plugin upload:** [`heiniu-video-editor-plugin.zip`](edit/heiniu-video-editor-plugin.zip) → **Customize → Plugins → Add → Upload plugin**. (The skill zip won't work in the Plugins box.)
- **Requirements:** ffmpeg and Python 3 with numpy, opencv, Pillow and soundfile — present in Claude's sandbox. `scripts/check_env.py` says what's missing and installs Python packages from PyPI only when needed.
- **Big files:** a 4K take can be too large to upload in a chat. Export at 1080p, or connect a folder.
</details>

## How it works

```
raw takes ─▶ transcribe (SenseVoice, local) ─▶ takes_packed.md ─▶ Claude plans the edit (edit.json) ─▶ cut check (source audio)
          ─▶ style previews ─▶ draft render ─▶ review page ─▶ notes ─▶ re-render changed beats only
          ─▶ final render ─▶ QA + cut check (output) ─▶ MP4 + cover + SRT
```

- **`edit.json` is the single source of truth.** Every cut, caption and effect is plain JSON that you or Claude can read and change ([spec](plugins/heiniu-video-editor/skills/heiniu-video-editor/references/spec.md)).
- **Rendering:** ffmpeg with frame-exact cuts; audio held to within 40 ms of the picture on every segment.
- **Vision:** a person matte for text behind your head; YuNet face landmarks so captions and cards never sit on your mouth or eyes.
- **Speed:** every cut and every finished beat is cached, so a one-beat change re-renders in about a minute.
- **Fonts:** Noto CJK from the system plus bundled Inter for English captions.

### What it runs, sends and fetches

- **Runs** Python and ffmpeg inside Claude's code-execution sandbox, on the files you attach only.
- **Sends** nothing to the author or any third party: no analytics, accounts or API keys. The review page only sends your own notes back to your Claude conversation.
- **Fetches once, on first use,** two open-source models from GitHub releases: SenseVoice speech-to-text (via sherpa-onnx) and the u2net person matte. Without them it runs in a lighter mode and asks for an `.srt`.
- **Bundles** only text files: the review-page template, the RNNoise voice model, and — as base64 text parts decoded on first use — the YuNet face model (MIT) and Inter fonts (OFL).

## When to use something else

- Motion graphics or explainers from scratch: [HyperFrames](https://github.com/heygen-com/hyperframes) or [Remotion skills](https://github.com/remotion-dev/skills).
- Long-form footage with an ElevenLabs transcript: [video-use](https://github.com/browser-use/video-use).

Heiniu does one thing: talking-head Reels from raw phone takes, reviewed like a real edit.

## License

MIT. Made by 黑牛 Heiniu ([@fatty_bamba](https://www.instagram.com/fatty_bamba)) · [fattybamba.com/edit](https://fattybamba.com/edit/)
