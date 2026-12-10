# 黑牛 AI 剪輯 · heiniu-video-editor

Zero-API-key talking-head Reels editor for Claude — English, 繁體中文 and mixed EN/ZH captions.

A Claude skill (Agent Skills format) that edits talking-head short videos end to end: raw takes → transcript with retakes and false starts marked → every cut checked against the audio → six styles previewed on your own clip (Bold · Magazine · Minimal · Breaking News · Cinematic Vlog · Unboxing) → a review room where every beat is approved or changed in one sentence → a finished 1080×1920 video with word-by-word captions that stay off your face, caption colour sets, giant words behind the head, prompt boxes, a before/after reveal, a magazine-cover cold open and a comment-CTA ending.

Overview and examples: [README](../../README.md) · [繁體中文](../../README.zh-TW.md) · https://fattybamba.com/edit/

## Install

**Claude (web / desktop app), paid plans** — Customize → Plugins → Add → Add marketplace → `FATTY-BAMBA/heiniu-tools` → Add **heiniu-video-editor**. It updates automatically. Turn on Settings → Capabilities → **Code execution and file creation** first.

**Free plan** — download [`heiniu-video-editor.zip`](../../edit/heiniu-video-editor.zip), then Customize → Skills → ＋ → Upload skill.

**Claude Code**

```bash
claude plugin marketplace add FATTY-BAMBA/heiniu-tools
claude plugin install heiniu-video-editor@heiniu-tools
```

## What it runs, sends and fetches

- **Runs:** Python and ffmpeg scripts inside Claude's own code-execution environment (the person's sandbox). They read only the video files the person attaches and write the edit, previews and the finished MP4 back into that conversation.
- **Sends:** nothing to the author or any third party. No analytics, no accounts, no API keys. The review room page (an artifact) only sends the person's own edit notes back to their Claude conversation.
- **Fetches, once, on first use:** two open-source models from GitHub releases — the SenseVoice speech-to-text model (via sherpa-onnx) and the u2net human-segmentation model for "text behind the head". If the environment cannot download them, the skill keeps working in a lighter mode and asks for an .srt subtitle file instead. Python packages it needs (numpy, opencv, Pillow, soundfile, onnxruntime) are installed from PyPI only when missing.
- **Bundled data:** only readable text files. The review-room HTML template; an RNNoise voice clean-up model stored as plain-text parts (`assets/rnnoise/sh.rnnn.part*`, from GregorR/rnnoise-models, not subject to copyright); and, as base64 text parts decoded once into `~/.cache/heiniu/bundled/` on first use, the YuNet face-landmark model (`assets/face/`, OpenCV Zoo, MIT) and four Inter font weights for English captions (`assets/fonts/`, SIL OFL 1.1). Nothing extra is downloaded for these. Sound effects are synthesised in Python; there are no audio or binary files.

## What's inside

`skills/heiniu-video-editor/` — `SKILL.md` (workflow), `references/` (edit.json spec, one-sentence edit catalogue, lessons learned), `scripts/` (environment check, transcription, style templates, caption engine, review room, renderer), `assets/` (review-room template, voice clean-up model, face model, Inter fonts).

Requires ffmpeg, Python 3 with numpy / opencv / Pillow / soundfile, and a Traditional Chinese font (Noto CJK) for Chinese captions. Speech-to-text (sherpa-onnx SenseVoice) and the person matte (u2net human-seg) download once from GitHub on first use; without them the skill runs in a lighter mode.

Made by 黑牛 [@fatty_bamba](https://www.instagram.com/fatty_bamba).
