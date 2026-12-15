(() => {
  'use strict';
  const prompts = {
    "en": {
      "bannerStart": "Create a finished wide 16:9 personal branding banner from my uploaded photo. Keep my facial proportions, age, complexion, hairline, hair texture and natural skin detail. Preserve my likeness and do not smooth or reshape my face.",
      "layout": "Place me on the RIGHT half, my eyes about three quarters of the way across. Leave the left 45% quiet, uncluttered and continuous with the background. No split panels. Center my name in that left area just above mid-height, with plenty of space around it.",
      "line": "Print exactly “{N}” once on one line in a thin modern sans-serif with generous letter spacing. Leave a clear space between words. Let the name span about one third of the whole canvas. Reduce the size for long names.",
      "exact": "Copy the spelling, case, accents and characters exactly. No quotation marks, extra text, logos or borders. Deliver one edge-to-edge landscape image.",
      "correct": "Keep the last image, face, lighting and layout unchanged. Correct only the name on the left. It must read exactly “{N}”. Keep all characters in order, with no quotes or extra text.",
      "styles": [
        {
          "title": "Timeless black & white",
          "description": "A turn of the shoulder, soft side light and a velvet-black backdrop.",
          "scene": "Make a black-and-white studio portrait of me in a fitted black turtleneck against matte black. Frame me chest-up with my body turned slightly away, looking back at the lens over one shoulder. Use soft side light, subtle catchlights and a faint rim on the shoulder. Keep natural skin texture and deep, detailed shadows.",
          "color": "Use soft silver-white type on solid matte black."
        },
        {
          "title": "Modern CEO",
          "description": "An open collar and cool window light for a professional profile.",
          "scene": "Photograph me in a contemporary office with softly blurred glass and pale stone in the distance. Dress me in a tailored midnight-navy blazer and a crisp white open-collar shirt. Make this an eye-level, chest-up business portrait with relaxed shoulders angled slightly away, eyes looking directly into the lens and a subtle closed-mouth smile. Light my face with a tall window and a gentle white bounce. Keep natural skin color, clear catchlights and the fine weave of the suit visible.",
          "color": "Use deep charcoal type on pale frosted glass."
        },
        {
          "title": "Luxury editorial",
          "description": "Sculptural cream tailoring against a warm, sunlit wall.",
          "scene": "Create a waist-up fashion editorial portrait in a minimalist studio. Seat me at a slight angle in a structured ivory suit with wide lapels over a cream fine-knit top. Let one elbow rest on the arm of a low chair, chin slightly lifted, eyes on the camera. Use warm sand-colored plaster as a backdrop with a single diagonal sun shadow on the wall. Keep my face in soft, even light. Let the texture of the tailoring and a confident, unforced pose carry the picture.",
          "color": "Use dark espresso type on warm cream."
        },
        {
          "title": "Taipei after rain",
          "description": "Amber streetlight, blue hour and raindrops on glass.",
          "scene": "Make a cinematic still in Taipei just after rain at blue hour. I am under a covered sidewalk in a dark navy jacket, shoulders angled away, looking just past the camera. Put rain-speckled glass behind me with a soft blur of passing scooters and warm shop lights. Let an amber streetlamp skim one cheek while cool dusk light fills the other. Keep the face naturally exposed, the eyes in sharp focus and the skin tone realistic. Frame from the chest up. Keep signs unreadable.",
          "color": "Use pale silver type on deep midnight blue."
        },
        {
          "title": "Creative entrepreneur",
          "description": "A relaxed moment at a worktable in a bright studio.",
          "scene": "Capture a candid personal-brand portrait in a bright creative studio. Dress me in an open olive linen overshirt over a white T-shirt. I am seated at an oak worktable, leaning slightly toward the lens as if a friend has just made me laugh. Give me a warm, easy smile, keeping my natural mouth shape and my lips together if the reference does not show teeth. Use soft morning window light, a few out-of-focus books and a leafy plant. Frame from mid-torso up with the eyes in crisp focus.",
          "color": "Use dark olive type on a light, softly blurred wall."
        }
      ]
    },
    "zh": {
      "bannerStart": "請以我上傳的照片為依據，直接生成一張橫式 16:9 的個人品牌形象橫幅。保留本人的五官比例、年齡感、膚色、髮際線、髮質與自然皮膚紋理。請勿磨皮或改變臉型。",
      "layout": "把我安排在畫面右半部，雙眼的位置約在整張圖從左往右四分之三處。左側約 45% 延伸相同的背景，保持乾淨，整張照片不要分割。將姓名置中排在左側留白區，位置略高於水平中線，文字周圍保留充足空間。",
      "line": "只在同一行印出一次「{N}」。使用細緻的現代無襯線字體，拉開字距，保留字詞間的空格。姓名總寬約佔畫面三分之一。名字較長時請縮小字級。",
      "exact": "逐字保留姓名原本的字形、拼法、大小寫和重音符號，不得翻譯或轉換繁簡體。不要印出引號，也不要加上其他文字、商標或邊框。只輸出一張滿版橫幅。",
      "correct": "保留上一張照片的人像、構圖和光線，只修正左側姓名。文字必須是「{N}」。請逐字照寫，不要印出引號或加入其他文字。",
      "styles": [
        {
          "title": "經典黑白",
          "description": "微微回眸，讓柔和的側光勾勒出五官和肩線。",
          "scene": "請拍出黑白棚拍人像的質感。我穿合身的黑色高領針織衫，背景為霧黑色。取景到胸口，身體微側背向鏡頭，自然地回眸看向鏡頭。使用柔和側光，保留眼神光、肩膀邊緣的輪廓光、真實膚質和暗部細節。",
          "color": "純霧黑背景配柔和的銀白色文字。"
        },
        {
          "title": "俐落商務",
          "description": "深藍西裝搭配窗邊自然光，適合工作用的大頭照。",
          "scene": "請以現代辦公室為場景，遠處的玻璃隔間和淺色石牆柔和失焦。讓我穿剪裁合身的深藍色西裝外套，內搭白襯衫，領口自然敞開。鏡頭與雙眼同高，取景到胸口。肩膀放鬆、身體微側，直視鏡頭，嘴角微微上揚，笑不露齒。用大片窗光照亮臉部，另一側以白色反光板輕輕補光，保留自然膚色、眼神光和西裝的布料紋理。",
          "color": "淺色霧面玻璃背景配深灰色文字。"
        },
        {
          "title": "時尚雜誌",
          "description": "奶油白西裝配上暖沙色牆面，像雜誌裡的時裝專訪。",
          "scene": "請拍一張取景到腰部的時尚雜誌人像。讓我穿象牙白寬領西裝，內搭米白色細針織上衣，身體微側坐在低背椅上，一手手肘自然靠著扶手，下巴微抬，眼睛看向鏡頭。攝影棚裡有一面暖沙色灰泥牆，陽光在牆上投下一道斜影。臉部光線保持柔和均勻。強調布料質感和俐落的剪裁，姿勢自然、有自信。",
          "color": "暖米白色背景配深咖啡色文字。"
        },
        {
          "title": "雨後台北",
          "description": "騎樓、雨滴和暖黃路燈，像從電影裡截下來的一幕。",
          "scene": "請拍出一張電影劇照。台北剛下過雨，天色還帶著一點藍。我穿深藍色外套站在騎樓下，身體微側，目光望向鏡頭旁。身後是沾著雨滴的玻璃，遠處經過的機車和店家的燈光化成柔和的光點。暖黃色路燈輕輕照亮一側臉頰，另一側由傍晚的冷色天光補光。取景到胸口，雙眼清晰對焦，臉部曝光和膚色自然，背景招牌上的字模糊到無法辨識。",
          "color": "深夜藍背景配淡銀色文字。"
        },
        {
          "title": "創作者日常",
          "description": "在工作桌前自然地笑，拍出親切又有個性的形象照。",
          "scene": "請拍出像朋友隨手捕捉到的個人品牌形象照。場景是明亮的工作室，我穿敞開的橄欖綠亞麻襯衫，內搭白色 T 恤，坐在橡木工作桌前，身體微微靠向鏡頭，像是剛被朋友逗笑。讓笑容自然溫暖，保留原本的嘴形。如果參考照沒有露齒，請保持微笑不露齒。用柔和的晨光照亮臉部，背景有幾本書和一盆綠色植物，略微失焦。取景到上腹部，雙眼清晰。",
          "color": "柔焦的淺色牆面配深橄欖綠色文字。"
        }
      ]
    }
  };

  const tool = document.getElementById('portraits');
  if (!tool) return;

  const byId = key => document.getElementById('portrait-' + key);
  const picker = byId('picker');
  const input = byId('name');
  const prompt = byId('text');
  const correction = byId('correction');
  const english = () => document.documentElement.lang === 'en';
  const local = (zh, en) => english() ? en : zh;
  const number = i => String(i + 1).padStart(2, '0');
  const imagePath = i => '../assets/portraits/' + number(i) + '.webp';
  // A copied link can select a style. Keep the visitor’s name out of the URL.
  const requested = Number(new URLSearchParams(location.search).get('look'));
  let index = Number.isInteger(requested) && requested >= 1 && requested <= prompts.en.styles.length
    ? requested - 1 : 0;

  function updatePrompt() {
    const p = prompts[english() ? 'en' : 'zh'];
    const style = p.styles[index];
    const name = input.value.trim() || local('[姓名]', '[NAME]');
    const personalize = text => text.replace('{N}', () => name);
    prompt.value = [
      p.bannerStart, style.scene, p.layout,
      [personalize(p.line), style.color, p.exact].join(' ')
    ].join('\n\n');
    correction.value = personalize(p.correct);
    correction.hidden = true;
    input.removeAttribute('aria-invalid');
    byId('status').textContent = '';
    byId('fix-status').textContent = '';
  }

  function render() {
    byId('share-status').textContent = '';
    byId('link').hidden = true;
    byId('link').value = '';
    byId('share').title = local('複製風格連結', 'Copy style link');
    const styles = prompts[english() ? 'en' : 'zh'].styles;
    picker.setAttribute('aria-label', local('選擇形象照風格', 'Choose a portrait style'));
    Array.from(picker.children).forEach((button, i) => {
      button.title = styles[i].title;
      button.setAttribute('aria-label', number(i) + ' ' + button.title);
      button.setAttribute('aria-pressed', String(i === index));
    });
    input.placeholder = local('例：陳宜庭 或 YI-TING CHEN', 'e.g. Alex Chen');
    byId('image').src = imagePath(index);
    byId('image').alt = 'Abdoulie Fatty · ' + styles[index].description;
    byId('style').textContent = styles[index].title;
    byId('count').textContent = number(index) + ' / ' + number(styles.length - 1);
    updatePrompt();
  }

  async function copyText(field, status, message) {
    const text = field.value;
    try {
      await navigator.clipboard.writeText(text);
    } catch {
      // In-app browsers can restrict clipboard access. Keep the text selectable.
      if (text !== field.value) return;
      const details = field.closest('details');
      if (details) details.open = true;
      field.hidden = false;
      field.focus();
      field.select();
      field.setSelectionRange(0, text.length);
      field.scrollIntoView({ block: 'center' });
      status.textContent = local('請長按反白的文字，再選「複製」。', 'Press and hold the selected text, then choose Copy.');
      return;
    }
    if (text === field.value) status.textContent = message;
  }

  function copy(isCorrection) {
    if (!input.value.trim()) {
      input.setAttribute('aria-invalid', 'true');
      byId('status').textContent = local('請先填上要顯示的名字。', 'Enter your name first.');
      input.focus();
      return;
    }
    const field = isCorrection ? correction : prompt;
    const status = byId(isCorrection ? 'fix-status' : 'status');
    const message = isCorrection
      ? local('已複製。請貼回原本的 Gemini 對話。', 'Copied. Paste this in the same Gemini chat.')
      : local('已複製！到 Gemini 上傳照片，貼上提示詞。', 'Copied! Open Gemini, upload your photo and paste.');
    copyText(field, status, message);
  }

  byId('share').hidden = false;
  byId('share').addEventListener('click', () => {
    const url = new URL(location.pathname, location.origin);
    url.searchParams.set('lang', english() ? 'en' : 'zh');
    url.searchParams.set('look', String(index + 1));
    const field = byId('link');
    field.value = url.href;
    copyText(field, byId('share-status'), local('已複製風格連結，不含姓名。', 'Style link copied without your name.'));
  });

  prompts.en.styles.forEach((_, i) => {
    const button = document.createElement('button');
    button.type = 'button';
    const image = new Image();
    image.alt = '';
    image.loading = 'lazy';
    image.src = imagePath(i);
    button.append(image);
    button.addEventListener('click', () => {
      index = i;
      render();
      const url = new URL(location.href);
      url.searchParams.set('look', String(i + 1));
      history.replaceState(history.state, '', url);
    });
    picker.append(button);
  });

  input.addEventListener('input', updatePrompt);
  input.addEventListener('keydown', event => {
    if (event.key === 'Enter' && !event.isComposing) copy(false);
  });
  byId('copy').addEventListener('click', () => copy(false));
  byId('fix').addEventListener('click', () => copy(true));
  document.addEventListener('heiniu:languagechange', render);
  render();
  tool.querySelector('.portrait-editor').hidden = false;
})();
