# Visual Brain — 你說到哪，畫面就出現到哪（Show, don't tell）

The question for every sentence is **"what does the viewer need to SEE right now?"**, not "which effect should I add?".
A talking head that shows the thing it is talking about is easier to follow and harder to swipe away. A talking head
covered in decoration is worse than a clean one. The job is to pick the moments where showing beats telling, and to
leave the rest alone.

## 1. Label every beat (step 3b, before choosing any effect)
Read the corrected transcript and write `"visual": {"label", "what", "why"}` on every clip:

| label | 中文 | when | what goes on screen |
|---|---|---|---|
| `PROVE` | 拿證據 | a claim the viewer could doubt: a number, a result, "it found…", "it made…" | `cutaway` to the real screenshot / screen recording, push into the part that matters, red ring + label. `phone` if the person must stay visible |
| `SHOW` | 給他看 | a thing is named: a tool, a file, a product, an app, a place, a person | `show` picture card beside the head, `ui` app cards, `bg` behind the person, a short `cutaway` |
| `EXPLAIN` | 畫給他懂 | a process, steps, a before/after structure, "A becomes B" | `diagram` that builds as each step is said (and `collapse` for "7 steps → 3"), `checklist`, `chart` |
| `EMPHASIZE` | 強調 | the punchline, the surprising word, the number to remember | big word behind the head, `punch`, a stamp — no new picture needed |
| `FEEL` | 留在臉上 | emotion, a confession, a story moment, a pause that carries tension | **nothing.** The face is the content. No cards, no punch |
| `NOTHING` | 不打擾 | connective sentences, setup that is already clear | captions only |

`what` = the thing (「8/18 紅條」), `why` = one line a person would agree with (it shows on the room's beat card as 為什麼這樣剪).
Run `python3 scripts/visualbrain.py edit.json` and fix every ⚠ before the draft render.

## 2. Where the picture comes from (asset ladder)
1. **The creator's own material**: screenshots, screen recordings, product photos, dashboards, analytics, results. Ask for it (素材清單, step 2b) right after transcription: list each PROVE/SHOW beat and the exact file you need ("IG 洞察截圖，有 230 萬觀看那一張").
2. **A capture of the real interface** (their app, their website, the tool's real UI) taken for the video.
3. **Our own graphics**: diagrams, cards, numbers, icons drawn by the engine.
4. Stock / search images: only when the person provides or licenses them.
5. Generated images: illustration only, never as proof. Mark them `"generated": true`; `visualbrain.py` refuses them on PROVE beats.

**No real file → no PROVE.** Downgrade to EMPHASIZE (the number as a big word) and tell the person what would make it stronger.

## 3. Density (visual_intensity)
| setting | feel | budget (showing visuals / 30 s) |
|---|---|---|
| `calm` | face, captions, the occasional proof | 3 |
| `balanced` (default) | proof + diagrams + a few picture cards | 6 |
| `high` | frequent cutaways, cards and animation | 10 |
Visual effects compete with the face. Spend them where they explain or prove something.

## 4. Timing and placement rules
- **First SHOW / PROVE before 3 s.** Viewers decide in the first 3 seconds (v16 data: 45% gone by 3 s). If the proof comes later, open with it (`teaser`).
- Land the visual **on the word** (`"at": "@8月"`): 2 frames before the word starts. Anchors work on the corrected caption text even when the transcript misheard the word.
- **Cutaway = the voice keeps going** (a cut in picture only). Keep it 1.5–4 s; push into the focus so it reads on a phone; ring the exact number.
- **Never over the face**: cards beside or below the head (`top` ≥ the chin), diagrams in the lower third above the captions. `qa.json → face_collisions` must be empty.
- One visual idea at a time. A card leaves before the next one comes in.
- FEEL beats stay clean even when a dead-spot warning fires. Silence on the face is allowed when it carries tension.

## 5. Let the creator choose
- Tag each visual with a tier (core / extra / bonus) so the 畫面密度 switch in 成片質感 works without a re-plan.
- On the beats that matter most (the proof, the hook, a SHOW beat), offer 2–3 **genuinely different** alternatives (`alts`): real proof full screen vs. proof in a phone with the face kept vs. no picture (face + big word). Each has a one-line `desc` that says the trade-off ("比較快，但說服力弱").

## 5b. When the editor pushes back (`guard`)
Put `"guard"` on the few beats whose removal would hurt the video: the setup a payoff depends on, the proof, the comment ask. Use `{"kind": "keep", "why"}` for "I'd keep this", or `{"kind": "trim", "in", "out", "why"}` for "I'd change it, not remove it" (give the shorter in/out you would use). Keep it to about 1 beat in 5. An editor who argues about everything is noise; one who argues about the one thing that matters has taste.

## 6. Tools in edit.json (spec.md → Visual Brain)
`cutaway` · `show` · `diagram`, plus the existing `ui`, `phone`, `bg`, `headlines`, `chart`, `checklist`, `bubbles`, `prompts`, `bigwords`.

## Example: PLUGIN1 (29.6 s, balanced, 5 visuals)
| beat | line | label | on screen |
|---|---|---|---|
| 01 | 你每天重複貼一段 prompt，其實可以不用了 | EMPHASIZE | 「不用了」 behind the head |
| 02 | Claude 現在有 plugin，可以把一整套工作方式包起來 | SHOW | install card for 黑牛週報, clicked on 包起來 |
| 03 | 下一次我只要把新的資料丟給它 | SHOW | this_week.csv file card on 新的資料 |
| 04 | 它就照同一套方法做 | EXPLAIN | diagram 整理數字 → 找重點 → 做成週報 |
| 05 | 結果它自己抓到 8 月 18 號就是有問題 | PROVE | cutaway: whole dashboard → push into the chart on 8月 → red ring 「8/18 營收最低」 on 18號 |
| 06 | 你每天最常重複做的工作是什麼？留言… | SHOW | comment card typing PLUGIN + reply |
