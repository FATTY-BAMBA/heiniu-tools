# Lessons from the first real edit (read before changing the engine)

These came from a long round of real feedback; each one cost a re-render to discover.

**Lip-sync drift.** Cutting video to whole frames but audio to exact samples loses ~20 ms per cut; over 9–20 cuts the voice visibly trails the mouth by the end. The engine snaps every cut so each segment is an exact frame count, then nudges tempo so audio is exactly the same length (`keff`), and pads/trims audio per segment. If you write new segment code, keep that invariant: `video frames / fps == audio samples / 48000` for every segment, checked in `qa.json` (`av_gap_ms` must be < 40).

**loudnorm shifts timestamps.** ffmpeg's `loudnorm` can start its output at a non-zero PTS; `atrim` after it then silently drops audio. Always `asetpts=N/SR/TB` right after loudnorm/atempo.

**Freeze timing.** A freeze or before/after that interrupts a sentence feels broken. Put it after the sentence ends.

**Before/after must be slow.** Start on the full original, slide the line across over ~1.9 s with ease-in-out, rest briefly on the full result. Fast wipes are not perceived.

**Head-room.** Giant words above the head only work when there is ≥ ~250 px above the hair; otherwise use `place:"low"`. Captions sit at y≈1330 — below the chin, above the bottom UI zone.

**Platform safe zone.** Instagram Reels / TikTok draw the caption, username and audio over the bottom ~420 px and the like/comment/share buttons over the right ~150 px (y≈1000–1800), and their header over the top ~200 px. Keep text, cards and chips inside x 48–930, y 200–1500 (1080×1920 units). Captions at y≈1330 are fine.

**Typography.** Serif (Noto Serif TC Bold) for captions and big words reads premium; sans for UI. Ink box (26,26,28 @ ~200 alpha) with a faint white rim and an ember left bar — not a solid black or a copied colour from another creator.

**Text on busy clothing.** White/orange type over a plaid or white shirt disappears. Put type on a dark gradient scrim (cover) or on the ink card (captions/CTA).

**First frame.** Players and feeds use frame 0 as the thumbnail — never start on a white flash.

**Different recordings.** A take shot later in warmer light looks "high contrast" next to the others; mean-match its colour to the neighbouring clip instead of grading harder.

**Music.** Synthesised background music sounded cheap and was rejected. Use a real royalty-free track (ducked) or let the creator add a trending sound in the app.

**Memory.** Don't cache full-frame float layers without a bound — 1080×1920×4 float32 is 33 MB each.

**Honesty.** If the video claims "AI edited this", the workflow must actually be what produced it. Name the real tool.

- **Relative `--work`/`--out` paths broke the concat step** (ffmpeg resolves concat list entries relative to the list file). `render.py` now makes both absolute.
- **The review room must work without capabilities.** `sendToClaude` only goes through when a Claude session is watching the artifact (`canSendToClaude() === "available"`); otherwise the page copies the notes. Never remove the copy path.
- Full-resolution renders take ~2–3 GB each; on a small machine run them one at a time (template.py --reel does), previews two at a time. Never run a render while another full render is going.
- White, outline-free captions vanish over a white shirt: light looks carry a soft dark scrim, and big words pick ink on bright backgrounds. Check the caption frame over the brightest part of the shot.
- Caption sync must come from the transcript's character times, not from spreading the line over its duration — a 0.3 s drift reads as "wrong" to viewers.
- Emoji go beside the words, never above them (above = over the mouth).
- ffmpeg's `arnndn` delays audio by exactly 480 samples (10 ms at 48 kHz) and `afftdn` by ~25 ms: any denoiser must be followed by a trim of its latency (render.py does `atrim=start_sample=480`), or lip-sync drifts. Measured after the fix: 0.3 ms.
- RNNoise cleans steady noise (fans, traffic, AC, hiss) by ~19 dB of SNR but crowd chatter only by ~4 dB — for night markets, still tell people to clip the mic on or hold the phone close.
- Every release ships TWO zips: heiniu-video-editor.zip (skill folder → Customize → Skills → Upload skill, Free plan) and heiniu-video-editor-plugin.zip (.claude-plugin at the root → Customize → Plugins → Upload plugin). Uploading the skill zip into the Plugins box fails with "Zip must contain a .claude-plugin/plugin.json".
- Teaser (flash-forward) is a post-step on video.mp4 + audio.wav, BEFORE the size encode: teaser frames go to a raw file on disk (not RAM), the rewind uses half-size frames. Every later timeline (storyboard beats, SRT) is shifted by `teaser_frames()` — use that helper, never recompute.
- The end rewind and the teaser rewind share `vhs_rewind()` / `tape_audio()`; keep one implementation.
- Rewind / teaser text: plain characters only — ↻ ▶ and emoji render as tofu in the sans font.

- **Latin-only fonts draw 中文 as tofu boxes.** `mono` (DejaVu Sans) and `lat_serif` can't render CJK: user text in the CTA keyword, file-card badge/meta and similar showed □□□. Use `FT(kind, size, text)` for any text the person writes; it switches to the CJK face when needed.
- **Word anchors vs. mishearings.** `"@重複貼"` failed because the transcript heard 總復. `resolve_words` now falls back to the clip's corrected captions (same per-character alignment as the caption engine). Correct the captions, then anchor on the corrected words.
- **Cutaway focus on a portrait screenshot.** The push-in keeps 9:16, so a focus box as wide as the frame can't zoom at all. Choose the part that must stay visible (e.g. the bars 8/16–8/20 + the anomaly), not the whole chart.
- **Visual Brain beats replace the picture during a cutaway**, so effects that need the person matte (big words, bg, sticker, framebreak, headlines, doodle) are skipped while it is on screen. Don't plan them on PROVE beats.
- **Render cache keys must not contain paths that change per run.** The voice chain embedded the work folder (`arnndn=m='<work>/sh.rnnn'`), so every new `--work` dir missed the cache. Keys normalise it; beat keys use times relative to the beat, so trimming an earlier beat doesn't invalidate later ones unless their surroundings (camera cuts, whips, impacts, signature, credit, loop ends) change.
- **Frame 0 is the thumbnail.** With `loop`, frame 0 used to be motion-blurred (the "start whips out" half of the loop). Only the end whips into frame 0 now; frame 0 stays sharp, also on the teaser path.
- **Emoji in CJK faces are tofu.** CTA headline / reply / keyword, rewind texts and caption text drop emoji before drawing (`strip_emoji`); captions get emoji only through the `emoji` field, drawn with the colour emoji font beside the words.
- **The impact 「蛤？」 freeze** delayed a cold open and once landed mid-sentence. The template only adds it when the first clip has speech, after a clip whose line has ended (terminal punctuation, or the next clip isn't the same take continuing within 0.5 s), never after the last clip.
- **Instagram's top bar covers y < 225.** Headers default to y 235; the 「對 AI 說」 box sits under the header (masthead +150, others +90), its font shrinks 46 → 32 to fit the whole prompt (sized once, so typing never changes it) and a still-too-long prompt keeps the typed end in view.
- **Captions on the mouth in close selfies.** Mouth-corner landmarks drift up on an open mouth or a very close face, so the lower lip is the lower of (mouth + 16 % eye→mouth) and (nose + 1.6 × eye→nose) — deliberately cautious. People lean in mid-line: use the 90th-percentile lip over the whole beat, mapped through the same camera maths (`cam_y` mirrors `camera()`).
- **Review feedback on face placement (2.7.1):** captions on the forehead look like a bug even when they cover less of the face, and captions that jump between chin and brow tire the eye. So: one height per beat, under the chin or locked to the bottom of the safe zone, never above the brows. When even that can't clear the mouth, the *framing* gives way: the second-camera close-up is pulled back. Ship the face model in the plugin — never depend on a runtime download for a default feature.
- **Face pass cost:** 5 samples/s inside captions, ≈7–13 s on a 7–9 s 4K test clip (mostly decoding), cached per segment. Tested: wide shot (captions untouched, close-up kept), chest-up with lean-ins (close-up pulled back, captions on the chin line), close selfie (bottom-locked, no forehead).
- **Big words dropped to the lower third land on the mouth of a close selfie.** Check the face first: under the chin if it fits above y 1455, else in front of the forehead (no occlusion), replacing the caption while it shows.
- **Cards under punch-ins.** A medium/close camera crops a card or puts the face under it: shots with checklist / UI cards / chat bubbles are forced wide, and templates add no punch-ins to clips with cards.
- **Cut check (2.8):** SenseVoice token times run ~0.1 s early, so cuts are judged on the audio itself, with the transcript only as a guard against reaching into a neighbouring word. A clipped onset is voice sounding *before* the in-point (a word starting 20 ms after the cut is a clean cut: the fade-in is 12 ms). Clicks and breaths stay under the "voice" threshold (floor + 45 % of the floor→speech range) and speech must last 60 ms to count. Every proposed fix is re-tested with the same rule before it's offered, so `--fix` settles in one round. With no pause at all (continuous speech) the cut goes on the word boundary and is reported as "listen once", not as a failure.
- **English captions (2.9), tested on a 48 s English selfie with real retakes:** SenseVoice gives English as whole-word tokens (" ladies", with "warm"+"er" splits), so word timing is spread over the letters and every letter of a word shares the word's time — the whole word lights up and builds in together. Lines are balanced (no lonely last word: it joins the line before or takes a word from it). Inter (subset to Latin, ~40 KB a weight) for the sans looks.
- **Cut check in a quiet, noisy room (bed, fan):** a soft voice (−31 dB) over −44 dB room noise sat right at the global threshold, so tails never "ended" and the word-boundary fallback jumped 1–4.5 s to the next word. Now a voice has ended 14 dB below the word just spoken, quiet is searched up to 0.6 s, and the word-boundary fallback only applies when the next word is ≤ 0.35 s away.
- **Close-up step-back only when it helps:** if no framing fits a clean caption (face fills the frame), keep the close-up — stepping back to wide only loses the picture change. Pacing now gets render.py's real camera cuts instead of estimating them from captions.
- **Open: a face this close puts the mouth at the bottom of the safe zone.** The bottom-locked caption then covers the lips; the only clean space is the forehead, which review ruled out. Shoot medium (1–1.5 m), or decide per video.
