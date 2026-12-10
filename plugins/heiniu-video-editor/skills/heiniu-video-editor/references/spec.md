# edit.json — the single source of truth for an edit

`render.py` and `storyboard.py` both read this file. Every one-sentence change the person asks for becomes a change here, then you re-render.
All times inside a clip are **source seconds of that clip's file** (what `transcribe.py` prints), so you never have to recompute the output timeline yourself.

```json
{
  "name": "my-video",                       // output file name (my-video.mp4) and storyboard id
  "output": {"w": 1080, "h": 1920, "fps": 30, "max_mb": 30, "lufs": -14},
  "style": {"brand": "黑牛", "avatar": "牛", "accent": "#FF6A1A", "ink": "#1A1A1C", "ivory": "#F3EEE4"},
  "grade": "soft",                          // default for clips: soft | warm | none | any ffmpeg filter string
  "speed": 1.0,                             // default clip speed
  "bars": false, "bars_px": 200,            // cinematic black bars (default off)
  "captions_style": {"size": 64, "y": 1330, "look": "card"},// size, vertical centre (1080x1920 units), look: card | clean | bold | meme | label
  "topic": "月薪 6 萬，錢去哪了？",          // one-line topic: the header bar of the 知識乾貨 / 開箱 styles (else the first caption)
  "template": "knowledge",                  // written by scripts/template.py — never edit by hand (see Style templates below)
  "music": {"src": "track.mp3", "gain_db": -20, "start": 0, "fade_out": 2.0},   // optional; ducked under the voice
  "voice": "auto",                          // voice clean-up: auto (sized to each take's noise) | strong | off — qa.json "voice" reports SNR per take
  "timeline": [ ...items, played in order... ]
}
```

## Timeline items

### `clip` — a piece of a take
| field | meaning |
|---|---|
| `src`, `in`, `out` | file and source seconds. Cut on word boundaries from the transcript (start ≈ 0.05 s before the first character, end ≈ 0.2 s after the last). |
| `speed` | 1.0–1.5 for talking (1.2–1.3 feels "energetic"; up to 1.5 stays clean — pitch kept, lip-sync exact — once long pauses are cut into separate clips). Use 1.0 on beats people must read. |
| `crop` | 1.0 = full frame; 1.1–1.2 = tighter "punch-in" shot for variety. |
| `grade`, `bars` | override the defaults for this clip. |
| `push` | slow push-in amount across the clip, e.g. 0.035. |
| `whip_in` | zoom + motion-blur transition into this clip, with a whoosh. |
| `match_color` | `true` (or a timeline index) when this take was shot in different light — matches brightness/colour to that clip. |
| `normalize` | per-clip loudness levelling (default true). |
| `captions` | `[{text, keys:[...], start, end, size?, y?, instant?}]` karaoke captions; `keys` are lit in the accent colour. Keep each ≤ 9 characters, split long lines. |
| `bigwords` | `[{word, start, end, size?, place?: "auto"|"low", overlap?}]` giant serif word typed in letter by letter. `auto` puts it above the head with the head in front (needs the person matte); falls back to `low` (lower third) when there is no head-room. `overlap` (0.10 default … 0.5) sets how much of the letters the head covers — use ~0.45 for 「放在頭後面」. Captions hide while a low word shows. |
| `prompts` | `[{text, start, send?, end?, label?}]` the cream 「對 AI 說」 box at the top typing the instruction, pressing send, ✓. Time `send` to land on the word it refers to. |
| `cta` | comment call-to-action on glass cards: `{show, type_at?, heart_at?, reply_at?, keyword, headline?, sub, reply, author?}`. Captions hide once it shows. Put `reply_at` ≥ 1.2 s before the clip ends so people can read it. |
| `shot`, `transition`, `sound`, `notes` | text only, shown on the storyboard card. |

### `cover` — magazine-cover cold open (≈1.4 s)
`{type:"cover", src, at, dur:1.4, crop?, masthead, issue:[left, centre, right], kicker?, headline:[line1, line2], stat:[big, small], barcode?, barcode_text?, occlude?:true}`
Pick `at` on a frame where the person is smiling, eyes open, centred. The masthead sits behind the head when the matte is available.

### `compare` — before/after reveal on a freeze (≈2.6 s)
`{type:"compare", src, at, crop?, dur:2.625, sweep:1.9, grade_to:"soft", bars_after:true, label_after:"AI 調色", label_before:"原始"}`
Starts on the untouched frame; a slanted line slides slowly left→right revealing the graded frame. Place it **after** the sentence that announces the change, never mid-sentence. Use `at` = the clip's `out`, so the freeze matches the last frame.


## Movement effects (keep the picture changing every ≤ 3 s)
Times are source seconds, like captions. Budget per reel: one big moment + 3–5 light effects; `python3 scripts/pacing.py edit.json` lists dead spots.

| Field | Shape | What it does |
|---|---|---|
| `punch` | `[{at, scale?: 1.18, until?, y?: 0.38}]` | Hard punch-in (60 ms snap) on a word, held until `until` or the clip end. Use on the punchline / key number. |
| `bubbles` | `[{who: "me"|"ai", text, start, end?}]` | Chat bubbles stack up from just above the bottom UI zone (below the chin); newest at the bottom, max 3. Captions step aside while they show (`captions_over: true` keeps them). `pop` SFX. |
| `checklist` | `{start, end?, title?, side?: "left"|"right"|"center", width?: 360, bottom?: 1240, items: [{text, at}]}` | Glass card; each item ticks at `at` with a `tick`. Side card keeps the face clear. |
| `phone` | `{src, start, end?, width?: 0.46, x?: 0.5, top?: 1060, scroll?: 1.0, src_in?: 0}` | Phone slides up from the bottom edge and stops below the chin. `src` = a phone screenshot (scrolls by `scroll`) or a video. Captions hide under it. |
| `ramp` | `[{from, to, speed?: 3, mute?: true}]` | Speed ramp inside one clip (e.g. typing at 3× then real speed for the result). Fast part shows a 「▶▶ 3×」 badge — never hide a speed-up. |
| `fit` | `true` (+ `fit_width?`, `fit_y?`) | Landscape screen recording shown whole on a blurred, dimmed copy of itself (instead of cropping to 9:16). |
| timeline `freeze` | `{type: "freeze", src, at, dur?: 1.0, text?: "等一下", circle?: [cx, cy, r], text_y?}` | Held frame with drained colour, a red 「等一下」 stamp and an optional self-drawing red circle (1080×1920 coords); record scratch. Put the next clip's `in` at `at`. |

### Cut-out & depth effects (need the person matte — FULL mode)
| Field | Shape | What it does |
|---|---|---|
| `pullback` | `{at?, from?: 1.6, dur?: 0.8, y?: 0.32}` | Pull-back reveal: starts tight on the face and releases to the full shot. Best on the first beat. |
| `zoom_in` | `true` | Zoom-through transition into this clip (the cut zooms through the frame). Use instead of `whip_in` once or twice per reel. |
| `chart` | `{start, end?, title?, unit?, bars: [{label, value}], width?: 820, height?: 330, bottom?: 1510}` | Bar chart grows with counting numbers (highest bar in ember). The `title` replaces the caption while it shows — write the spoken line there. Mark made-up numbers as 示意. |
| `headlines` | `{start, end?, behind?: true, cards: [{text, src?, at, slot?: [x, y, rot]}]}` | Headline wall: paper clippings slam in around the head — behind the person. Up to 6 slots. Never imitate a real news brand; `src` is a short label like 「帳單 · 03/01」. |
| `bg` | `{src, start, end?, blur?, dim?}` | Green screen without a green screen: replaces the background behind the person with an image or video. |
| `sticker` | `{start, end?, paper?: "#F3EEE4", outline?: 16, tilt?: -3, scale?: 0.86}` | The person as a die-cut sticker (white outline, shadow, paper grain), tilted. |
| `framebreak` | `{start, end?, box?: [x0, y0, x1, y1], paper?: "#1A1A1C", border?: 22}` | The shot sits in a framed photo and the head breaks out over the top edge. Without `box` the frame is placed from the head automatically. |
| `doodle` | `{start, end?, color?: "#FFFFFF", gap?: 22, doodles?: true}` | Hand-drawn outline around the person that "boils" (re-draws every 3 frames), plus a heart and an ember star by the head. |
| `bigwords[].style` | `"glass"` | Frosted-glass letters (blurred background, white rim, soft shadow) instead of solid ivory. |
Not built on purpose: vertigo (dolly zoom) and orbit — they need a moving camera when filming; faking them from a locked-off shot looks cheap.

## Visual Brain — show what is being said (`references/visual_brain.md`)
Every clip carries `"visual": {"label": "SHOW"|"PROVE"|"EXPLAIN"|"EMPHASIZE"|"FEEL"|"NOTHING", "what", "why"}`; top level `"visual_intensity": "calm"|"balanced"|"high"`.
Check with `python3 scripts/visualbrain.py edit.json`.
| Field | Shape | What it does |
|---|---|---|
| `cutaway` | `[{src, start, end?, fit?: "cover"\|"contain", focus?: [x0, y0, x1, y1], zoom_at?, circle?: {at, box?, label?}, tag?: "實際畫面", captions_over?: true}]` | **PROVE / SHOW.** The picture switches to a screenshot / screen recording / photo while the voice keeps going (cut in picture only). `focus` (fractions of the fitted frame) = the part that matters: the shot starts whole, then pushes in until the focus fills the frame at `zoom_at`. `circle` draws a red ring round `box` (default = focus) at `at`, with a label pill. A 「● 實際畫面」 tag marks it as the real thing (`tag: ""` hides it). `contain` shows a landscape screenshot whole on a blurred copy. Effects that need the person (big words, bg, sticker…) pause during a cutaway. |
| `show` | `[{start, end?, src?, title, sub?, side?: "right"\|"left", top?: 470, width?: 330, tilt?, thumb_focus?: [x0, y0, x1, y1]}]` | **SHOW.** A picture card springs in beside the head: the thing that was just named (the person's own picture via `src`, cropped with `thumb_focus`). Stays clear of the Reels buttons and the face. |
| `diagram` | `{start, end?, title?, y?: 1070, items: [{text, sub?, at}], collapse?: {at, items: [{text}], label?}}` | **EXPLAIN.** A flow that builds node by node as each step is said (arrows draw in, tick SFX). `collapse` squeezes it into a shorter flow at `at` with a label pill (「7 步 → 3 步」). Sits between the chin and the captions. |
**Density tiers:** any visual (`cutaway`, `show`, `diagram`, `ui`, `phone`, `chart`, `checklist`, `bg`, `headlines`, `bubbles`, `prompts`, `bigwords`, `punch`, …) may carry `"tier": "core" | "extra" | "bonus"` (default core). `visual_intensity` calm shows core only, balanced core + extra, high everything, so the room's 畫面密度 switch is exact and reversible. Tag the proof and the one big moment core; nice-to-have cards extra; playful extras bonus.
**Other ideas (其他做法):** `"alts": [{"id": "B", "name": "手機畫面", "desc": "<what changes, for the creator>", "patch": {<fields to set>}, "drop": [<fields to remove>]}]` on a clip. `python3 scripts/alts.py edit.json [--beats 4,5]` renders each option of that beat alone (render cache → ~20–40 s each) into `_render/alts/`; `storyboard.py … --alts _render/alts` shows them on the beat card. Choosing one sends `{"beat": n, "alt": "B"}` in room-json; `room_apply.py` swaps it in and keeps the old treatment as an option. Give 2–3 genuinely different options (proof vs. face vs. graphic), not small variations.
**Editor pushback (`guard`, 2.7):** `"guard": {"kind": "keep", "why": "…", "why_en": "…"}` or `{"kind": "trim", "in": 0.9, "out": 5.6, "why": "…"}` on a clip. When the creator tries to remove that beat, the room answers 「我會留著這拍」 (Keep it / Remove anyway) or 「我會修短，不會整拍刪掉」 (Use my cut / Remove anyway). "Use my cut" sends `{"beat": n, "trim": true}` and room_apply.py sets the clip's in/out to the guard's. Use it on ≤ 20 % of beats.
**The Reveal (2.7):** `scripts/reveal.py` (called by storyboard.py) builds the first-watch data: the edited↔original time map, a low-res video of the original takes (Hold R), every decision with its output time, the measured receipt and 4 before/after pairs. `python3 scripts/reveal.py edit.json _render/draft_vN.qa.json` prints the receipt and decisions without building media.
Word anchors (`"@word"`) on these and every other effect are matched against the transcript first, then against the clip's corrected captions, so a misheard word still lands on time.

## App-style UI cards (`ui`) — make a tool demo look like a real product
A clip's `ui` list; cards drop in under the Reels top bar (below a style's header line), ivory with a soft shadow, SFX included.
| kind | shape | what it shows |
|---|---|---|
| `file` | `{kind:"file", start, end?, files:[{name, meta, badge?, thumb?}]}` | one chip per take: thumbnail (default: this clip's frame), badge (PHONE / 4K CAMERA), file name, "1080×1920 · 1:06 · 136 MB"; chips stagger in 0.22 s apart |
| `steps` | `{kind:"steps", start, end?, file?:{name, meta}, items:[{text, at}]}` | the pipeline as a checklist: each item ticks at its word, the current one spins, a counter n/N and a filling bar |
| `install` | `{kind:"install", start, end?, name, sub?, icon?, button?:"Install", busy?, done?:"Installed", click_at}` | an app card; a cursor glides in and clicks at `click_at`, the button fills, then ✓ |
Common: `x` left / center / right, `top`, `width`. Use them when the video is ABOUT a tool or a workflow (one or two per reel); time `at` / `click_at` to words (`"@輸入"`). They sit over the top of the head when the person is framed high — fine for hair, never the eyes (QA's `face_collisions`).

## Premium finish — second camera, loop ending, sound design, signature
| field | what it does |
|---|---|
| `"multicam": true` (or `{"medium": 1.2, "close": 1.42, "min_shot": 1.3, "pattern": ["wide","medium","wide","close"]}`) | one phone take cut like two cameras: on sentence changes the frame jumps wide → medium → close, framed on the face (person matte). Never reframes inside a big word / headline / sticker / phone / pullback, shots ≥ 1.3 s. On by default in impact, editorial, news, product. qa.json `cameras` lists the cuts. |
| `"loop": true` | the last framing matches the first and the last frames whip-blur into frame 1, so the Reel replays without a visible seam (people rewatch without noticing → watch time). |
| `"rewind": {"text": "再看一次", "dur": 1.5}` | after the last line the whole video races backwards as a VHS tape (chroma split, scanlines, tracking band, ◀◀ REWIND, reversed fast voice) and lands exactly on frame 1. Replaces the loop whip; with a teaser use `loop` instead (one rewind per video is enough). Text: plain CJK/latin only (no emoji or arrows). |
| `"teaser": {"why": "…", "text": "先看結果", "rewind_text": "怎麼做到的？", "transition": "vhs" \| "rewind" \| "whip" \| "card", "dur": 2.0}` (or `true`); `"teaser_skip": "<why not>"` when you decide against it | **flash-forward hook**: the video OPENS on its best 2 s (with a 「● 先看結果」 tag), then goes back to frame 1 and the story plays. The way back: `vhs` (0.8 s tape rewind + ◀◀ REWIND), `rewind` (0.7 s clean fast reverse), `whip` (0.4 s motion-blur pan), `card` (0.9 s blurred freeze + serif title card = `rewind_text` or 「從頭說起」). Default per style: impact vhs, news/product whip, editorial/vlog card, minimal rewind; `rewind` overrides the length. `why` / `teaser_skip` are shown on the room card. Only for videos whose ending is the reason to watch — never for punchlines, stories or twists. Auto-picks the last result beat (phone / ui / chart / checklist / compare), else the big moment. Pick it yourself by putting `"teaser": {"at": "@word"}` (or `true` = the beat's last 2 s) on that clip. `rewind_text` = a 3–7 character question that makes them stay (「怎麼做到的？」「為什麼？」). With `loop`, the end whips into the teaser so the replay starts on the payoff. Adds `dur + rewind` seconds before beat 1 — storyboard.py shifts beats and SRT automatically; qa.json `teaser` says which span. `"teaser": false` = off. |
| `"sfx_kit": "cinematic" \| "punchy" \| "subtle"` | risers that peak exactly on the big hits (booms, zoom-through, pullback) + sub hits under them. cinematic = louder (editorial), punchy = lighter (impact / news / product), subtle = nothing added (minimal / vlog). Set by the template. |
| `"signature": {"text": "<their name>", "sub": "@handle", "where": "corner" \| "end", "at": 1.8}` | the creator's own sign-off card (top right, under the header) with a soft chime. Use THEIR name/handle — never 黑牛 for someone else. |
| `"credit": true` (or a string) | small 「剪輯 by 黑牛 AI」 tag in the last 2.4 s. Removable: `"credit": false`. |

## Word-locked timing (how effects land on the right spot)
Set `"words": "words.json"` (the transcribe.py output) at the top of edit.json. Then any time field can name the word instead of a number:
`"at": "@幾千塊"` · `"start": "@工具"` · `"@知道#2"` (the 2nd time it's said in that clip) · `{"word": "6萬", "offset": -0.1}`.
Start-type fields (`at`, `start`, `send`, `show`, `from`…) land 2 frames **before** the word starts — editors cut on anticipation;
end-type fields (`end`, `until`, `to`) land just **after** the word ends. The search stays inside the clip's `in`–`out`.
Rules the engine also enforces: whoosh/swish peaks land exactly on the cut or impact; effects that run to the end of their shot leave with the cut (no fade mid-word); impacts (big words, stamps, slams) get a 5-frame decaying shake; pops overshoot ~6%; punch snaps are motion-blurred. `qa.json` lists `face_collisions` (any caption, card, bubble, chart or phone covering > 6 % of the eyes-to-lower-lip box, measured with face landmarks) — fix every one before delivering.

**Face-aware placement (automatic).** The renderer finds the face with OpenCV YuNet landmarks (bundled in `assets/face`, ≈230 KB — no download; if it can't load, captions keep the style's height and the render goes on). It samples the cut segments 5× a second inside captions (cached per segment, so re-renders skip it) and then: (1) pulls a second-camera close-up back (close → medium → wide) when at that framing no caption could clear the mouth; (2) gives every beat ONE caption height — the style's height when it clears the lower lip, else just under the chin, else locked to the bottom of the safe zone (y ≤ 1455) at up to 20 % smaller. Captions never go to the forehead and never change sides inside a beat. A caption with its own `y` is never moved; `"captions_face": false` turns all of this off. A big word that would hide behind the head drops to `low_y`; if that is the mouth, it goes under the chin or in front of the forehead and replaces the caption while it shows. Shots that show a checklist, app card or chat bubbles are always framed wide, and templates add no punch-ins to them.

## Style templates (風格) — `scripts/template.py`
One cut, six looks, built on the style families top short-form editors and caption tools converge on (impact word-by-word,
editorial serif, minimal, news strip, cinematic vlog, product labels) — in our own look, never a copy of one creator.
Write the base `edit.json` as usual (takes, captions with `keys`, effects chosen by meaning, a one-line `topic`), then:
`template.py edit.json --previews` renders ~3.5 s of the person's own opening in every style (≈ 3–4 min) into `_render/styles/` + `styles.json`;
`storyboard.py edit.json --version 0 --styles _render/styles` is the 選風格 page; `template.py edit.json --apply <id>` rewrites edit.json in that style.
Switching is safe: the template keeps everything it removed in `_off`, marks what it added (`_tpl_keys`, `_tpl` items, `_dropped`), and
`--apply` restores the base before applying the new one. Make content edits on the templated file as normal.

| id | name | captions (`captions_style.look`) | grade | also | picture changes at least every |
|---|---|---|---|---|---|
| `impact` | 衝擊字 | heavy white + thick black outline, 2–5 characters at a time synced to the voice, spoken character yellow, keys green, chunk pops, emoji on up to 3 key ideas (never over the mouth) | `punchy` | punch 1.25× held 0.5 s on keys, freeze 「蛤？」 after the first red-caption beat, shake ×1.5 | 2.5 s |
| `editorial` | 雜誌 | serif line building as it is spoken (characters rise in), keys slanted in accent, accent rule grows under the line | `soft` | masthead (brand · `issue` · topic), glass big words behind the head | 3 s |
| `minimal` | 極簡 | small clean sans, upcoming words faint, each character sharpens out of a blur | `muted` (desaturated, one accent) | strips big graphics, slow push, quiet SFX | 4.5 s |
| `news` | 新聞快報 | white on a black strip that slides in (red edge), spoken character yellow | `crisp` | red 快報 tag + headline bar (`badge`, `topic`), numbers punch, big words in the lower third | 3 s |
| `vlog` | 電影感 Vlog | small letter-spaced serif, whole line fades up from a blur | `film` (lifted blacks) | letterbox bars, film grain (`grain`), date stamp (`place`), slow push, almost no SFX | 5 s |
| `product` | 開箱／業配 | each chunk on an ivory label sliding in (previous lifts away), key chunks on an accent label | `clean` | product label header (`badge`), comment CTA (LINK) on the last clip | 3 s |
Light, outline-free looks get a soft dark scrim so they stay readable over a white shirt; big words switch to ink on bright backgrounds.
Caption timing comes from the transcript (`words`): every character lights when it is spoken, even when the caption text was corrected.
**English captions (automatic).** A caption that is ≥ 80 % Latin letters is English: it uses the bundled Inter faces (`assets/fonts`, OFL; serif looks keep Noto Serif's Latin), 衝擊字 turns it into capitals, and it is shown 2–4 words a line (衝擊字 / 開箱 3 words · 16–18 characters, the line looks 4 words · 24–26), breaking after punctuation or a pause > 0.38 s, never inside a key phrase, with no single word left alone. A whole word lights up / builds in at once (the transcript's word timing is spread over its letters). In Chinese lines an English term keeps its spaces and never splits ("用 Claude Code" stays one card). `spec.lang` (`en` / `zh`, default: what most captions are written in) switches the words the editor draws itself — 先看結果 → RESULT FIRST, 等一下 → WAIT, 蛤？ → WAIT, WHAT?, 留言「X」 → Comment "X", 快報 → BREAKING, the credit, cover and compare defaults.

**Caption colours.** Every look has 5–6 colour sets (`captions.py` `COLOR_SETS`), picked in the review room's 字幕顏色 row (previewed on the person's own frame) or set in `captions_style.colors`:
`"colors": {"look": "impact", "id": "pink", "fill": "#FFFFFF", "active": "#FF5FA2", "key": "#FFD23F"}` — `fill` = the words, `active` = the word being spoken (衝擊字, 新聞快報), `key` = key words, `label_key` = the label behind key words (開箱). Any `#RRGGBB` or `"accent"` (the brand colour in `style.accent`). The colours only apply while `look` matches, so switching style falls back to that style's own colours. One caption can carry its own `fill` / `active` / `key` too. Plain requests map straight onto these: 「字幕改粉紅」 → a pink set or `key`/`active` pink; 「白字黃色亮字」 → `fill` white, `active` yellow.

`captions_style.scale` / `dy` (set by the room's 全片字幕 buttons) resize / move every caption in any look. Per-caption overrides: `look`, `size`, `y`, `emoji` (`"🔥"` or `false`). Spec fields: `header: {kind: bar|label|stamp|masthead|news, text, badge?, y?: 235}` (default y 235 keeps it below Instagram's top bar),
`sfx_gain`, `grain`, `pacing.max_gap`; grades `airy`, `crisp`, `punchy`, `cinema`, `clean`, `muted`, `film`.
