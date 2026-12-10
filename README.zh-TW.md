<p align="center">
  <img src="media/editor/hero_before_after.webp" alt="左邊是有重講和停頓的手機原始檔，右邊是剪好的版本：俐落剪接、推近鏡頭和英文字幕" width="540">
</p>

<h1 align="center">黑牛 AI 剪輯 · Heiniu Video Editor</h1>

<p align="center">
  <b>不用任何 API Key 的口播短影音剪輯器，直接在 Claude 裡用。支援英文、繁中和中英混合字幕。</b><br>
  丟進原始素材（講錯、重講都沒關係），拿回一支上好字幕的 9:16 Reels。想改哪裡，講一句話就好。
</p>

<p align="center">
  <a href="README.md">English</a> ·
  <a href="https://fattybamba.com/edit/">教學網站</a> ·
  <a href="#快速開始">快速開始</a> ·
  <a href="#運作方式">運作方式</a> ·
  <a href="plugins/heiniu-video-editor/skills/heiniu-video-editor/SKILL.md">SKILL.md</a>
</p>

---

## 為什麼用黑牛剪輯

- **不用 API Key、不用設定 `.env`。** 語音辨識（SenseVoice）就在 Claude 自己的沙盒裡跑，不用註冊任何服務。
- **一般的 Claude 對話就能用**，不一定要開終端機：打開程式碼執行，附上影片，輸入 `/heiniu-video-editor`。
- **像剪輯師一樣審片。** 審片室一拍一拍播放剪好的版本，告訴你每拍怎麼剪、還有哪些其他做法，標出節奏太慢的地方，每一拍都能留修改意見。
- **英文、繁中、中英混合字幕都處理到位。** 中文句子裡的「Claude Code」不會被拆開；字型不會變成方塊；字幕會避開嘴巴和眼睛。

## 成品範例

| 英文 | 繁體中文 | 中英混合 |
|:---:|:---:|:---:|
| <img src="media/editor/showcase_en.webp" width="230" alt="英文字幕，整個單字一起亮"> | <img src="media/editor/showcase_zh.webp" width="230" alt="中文字幕，大字在頭後面"> | <img src="media/editor/showcase_mix.webp" width="230" alt="中文句子夾英文術語"> |

一次拍攝的原始素材，它會：

| | |
|---|---|
| **挑出好的 take** | 讀精簡版逐字稿（`takes_packed.md`），重講 ↺、講一半 ✂、贅字都標好，每句留最乾淨的那次，其他刪掉。 |
| **剪得乾淨** | 渲染前先用原始音訊檢查每個剪點，成品出來再檢查一次：不切到字尾或字頭、沒有空白、沒有爆音或閃一格。有問題的剪點會自動移動，只重算那幾段。 |
| **整理人聲** | 依每段雜音程度降噪、輕度錄音室 EQ、去齒音、壓縮，響度調到 Reels / TikTok 的 −14 LUFS。 |
| **畫面有節奏** | 依字詞時間切第二機位推近、慢推和插入畫面。如果特寫會讓字幕沒地方放，鏡頭就退回比較寬的景。 |
| **把你講的東西秀出來** | 真實截圖插入、頭旁邊的圖卡、一個字一個字長出來的步驟圖、頭後面的超大字。 |
| **字幕** | 逐字亮起。英文每行 2–4 個字，整個單字一起亮。每一段固定一個高度：下巴下方或安全區底部，絕不放額頭。每種風格 5–6 組配色，也可以自訂顏色。 |
| **收尾** | 封面圖、可選「先看成果」開頭、留言 CTA 結尾、無縫循環、音效。 |
| **自我檢查** | 對嘴、剩下的停頓、字幕是否在 IG / TikTok 安全區內、有沒有擋到臉、每個剪點。 |

## 六種風格

| 衝擊字 | 雜誌 | 極簡 | 新聞快報 | 電影感 Vlog | 開箱 |
|:---:|:---:|:---:|:---:|:---:|:---:|
| <img src="media/editor/style_impact.webp" width="130" alt="衝擊字"> | <img src="media/editor/style_editorial.webp" width="130" alt="雜誌"> | <img src="media/editor/style_minimal.webp" width="130" alt="極簡"> | <img src="media/editor/style_news.webp" width="130" alt="新聞快報"> | <img src="media/editor/style_vlog.webp" width="130" alt="電影感 Vlog"> | <img src="media/editor/style_product.webp" width="130" alt="開箱"> |

剪第一刀之前，六種風格都會直接套在**你自己的影片**上給你看；之後隨時可以換風格，或只換字幕顏色。

## 一句話修改

```
剪緊一點
字幕再大一點
重點字改成粉紅色
第 3 段刪掉
換成極簡風
開頭做成雜誌封面
hook 改成「我差點放棄」
```

或打開審片室，一段一段播放，標 **OK** 或 **要改**，選好字幕顏色，按送出。

## 快速開始

**Claude App（不用終端機）**
1. 打開 **設定 → 功能 → 程式碼執行與檔案建立**。
2. **自訂 → 外掛 → 新增 → 新增市集** → `FATTY-BAMBA/heiniu-tools` → 加入 **heiniu-video-editor**，之後會自動更新。
3. 附上影片，輸入 `/heiniu-video-editor`。

**Claude Code**
```bash
claude plugin marketplace add FATTY-BAMBA/heiniu-tools
claude plugin install heiniu-video-editor@heiniu-tools
```

<details>
<summary>免費方案、手動安裝、需求</summary>

- **免費方案：** 下載 [`heiniu-video-editor.zip`](edit/heiniu-video-editor.zip)（不要解壓縮）→ **自訂 → 技能 → ＋ → 上傳技能**。有新版本時重新下載。
- **上傳外掛：** [`heiniu-video-editor-plugin.zip`](edit/heiniu-video-editor-plugin.zip) → **自訂 → 外掛 → 新增 → 上傳外掛**。（技能 zip 不能放進外掛欄位。）
- **需求：** ffmpeg、Python 3 加 numpy、opencv、Pillow、soundfile——Claude 沙盒裡都有。`scripts/check_env.py` 會告訴你缺什麼，只在需要時從 PyPI 安裝 Python 套件。
- **檔案太大：** 4K 影片可能超過對話上傳上限，請先輸出成 1080p，或連接資料夾。
</details>

## 運作方式

```
原始素材 ─▶ 語音辨識（SenseVoice，本機）─▶ takes_packed.md ─▶ Claude 規劃剪輯（edit.json）─▶ 剪點檢查（原始音訊）
        ─▶ 風格預覽 ─▶ 初剪 ─▶ 審片室 ─▶ 修改意見 ─▶ 只重算有改的段落
        ─▶ 完成版 ─▶ 品質檢查 + 剪點檢查（成品）─▶ MP4 + 封面 + SRT
```

- **`edit.json` 是唯一的剪輯依據。** 每個剪點、字幕和特效都是看得懂的 JSON，你或 Claude 都能直接改（[規格](plugins/heiniu-video-editor/skills/heiniu-video-editor/references/spec.md)）。
- **渲染：** ffmpeg 精準到格的剪接，每一段聲音和畫面誤差在 40 毫秒內。
- **影像辨識：** 人像去背讓文字可以放在頭後面；YuNet 臉部特徵點讓字幕和圖卡不壓到嘴巴和眼睛。
- **速度：** 每個剪點、每段完成的片段都有快取，改一段大約一分鐘就重算好。
- **字型：** 中文用系統的 Noto CJK，英文字幕用內建的 Inter。

### 它執行什麼、傳送什麼、下載什麼

- **執行：** 只在 Claude 的程式碼執行沙盒裡跑 Python 和 ffmpeg，只讀你附上的檔案。
- **傳送：** 不會傳任何東西給作者或第三方：沒有分析追蹤、帳號或 API Key。審片室只會把你的修改意見送回你自己的 Claude 對話。
- **第一次使用時下載一次**兩個開源模型（GitHub releases）：SenseVoice 語音辨識（透過 sherpa-onnx）和 u2net 人像去背。下載不了的話會改用輕量模式，請你提供 `.srt`。
- **內建檔案**全都是文字檔：審片室模板、RNNoise 降噪模型，以及用 base64 文字分段存放、第一次使用時才還原的 YuNet 臉部模型（MIT）和 Inter 字型（OFL）。

## 什麼時候該用別的工具

- 從零做動態圖像或說明動畫：[HyperFrames](https://github.com/heygen-com/hyperframes) 或 [Remotion skills](https://github.com/remotion-dev/skills)。
- 長影片、用 ElevenLabs 逐字稿：[video-use](https://github.com/browser-use/video-use)。

黑牛剪輯只專心做一件事：把手機拍的原始口播素材，剪成像真的剪輯師審過的 Reels。

## 授權

MIT。作者 黑牛 Heiniu（[@fatty_bamba](https://www.instagram.com/fatty_bamba)）· [fattybamba.com/edit](https://fattybamba.com/edit/)
