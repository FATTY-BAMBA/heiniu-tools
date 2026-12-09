/* ================= The Reveal (2.7) =================
   First visit: nothing but the video. Watch the cut, see each decision flash as it happens, then a receipt of
   measured facts and Ship it / Review beats. Any time: hold R (or the button) for the ORIGINAL TAKE at the same
   moment, review one beat at a time in a big player with its alternatives, and tell the editor in a sentence what
   should feel different. Nothing here pretends a change is instant: a new version is always a new render. */
(function () {
  "use strict";
  function boot() {
    var H = window.HN; if (!H || H._reveal) return; H._reveal = true;
    var D = H.D, B = H.B, S = H.S, RV = D.reveal || null, EN = LANG === "en";
    var TT = function (zh, en) { return EN ? en : zh; };
    var $ = function (id) { return document.getElementById(id); }, esc = H.esc, fmt = H.fmt;
    var mk = function (tag, cls, html) { var e = document.createElement(tag); if (cls) e.className = cls; if (html != null) e.innerHTML = html; return e; };
    var play = function (v) { var p = v.play(); if (p && p.catch) p.catch(function () {}); };
    var mainV = $("v"), VSRC = H.hasVideo && mainV ? mainV.getAttribute("src") : "";
    var NEDITS = RV ? RV.decisions.length : 0, TOTAL = H.TOTAL;
    var WKEY = "hn-watched-" + D.name + "-v" + D.version, watched = false, seenAll = false;
    try { watched = localStorage.getItem(WKEY) === "1"; seenAll = localStorage.getItem(WKEY + "-all") === "1"; } catch (e) {}
    var markWatched = function () { watched = true; try { localStorage.setItem(WKEY, "1"); } catch (e) {} H.refresh(); };
    var markSeenAll = function () { seenAll = true; try { localStorage.setItem(WKEY + "-all", "1"); } catch (e) {} markWatched(); };
    H.watched = function () { return seenAll; };                 // watched the whole cut once (not skipped) → shipping needs no beat-by-beat pass

    /* ---------- edited time ↔ the same words in the original take ---------- */
    var M = (RV && RV.map) || [], TZ = M.length > 1 && M[0][0] === 0 && M[1][3] === 0, OFF = TZ ? M[1][1] : 0;
    function toRaw(t) {
      for (var i = 0; i < M.length; i++) { var m = M[i]; if (t >= m[0] - 1e-3 && t < m[1]) return m[2] + (t - m[0]) * m[3]; }
      var l = M[M.length - 1]; return l ? l[2] + (l[1] - l[0]) * l[3] : 0;
    }
    function fromRaw(r) {
      var best = null, bd = 1e9;
      for (var i = TZ ? 2 : 0; i < M.length; i++) {
        var m = M[i]; if (!m[3]) continue; var r1 = m[2] + (m[1] - m[0]) * m[3];
        var d = r < m[2] ? m[2] - r : r > r1 ? r - r1 : 0;
        if (d < bd) { bd = d; best = m[0] + (Math.min(Math.max(r, m[2]), r1) - m[2]) / m[3]; }
      }
      return best == null ? 0 : Math.min(best, TOTAL - 0.05);
    }

    /* ---------- hold for the original (one raw <video>, moved into whichever player is active) ---------- */
    var rawV = null;
    if (RV && RV.raw) { rawV = mk("video", "rawv"); rawV.playsInline = true; rawV.preload = "auto"; rawV.src = RV.raw; rawV.hidden = true; rawV.setAttribute("aria-hidden", "true"); }
    var activeHold = null;
    function holdable(stage, getV, mapIn, mapOut) {           // stage: positioned box; getV(): the video now showing
      if (!rawV) return null;
      var tag = mk("div", "origtag", TT("原始素材 · 同一句", "ORIGINAL TAKE · same moment")); stage.appendChild(tag);
      var st = null;
      var api = {
        start: function () {
          var v = getV(); if (!v || st) return; st = { v: v, was: !v.paused, t0: v.currentTime };
          v.pause(); stage.appendChild(rawV); rawV.hidden = false; rawV.muted = v.muted;
          try { rawV.currentTime = Math.max(0, (mapIn || toRaw)(st.t0)); } catch (e) {}
          play(rawV); stage.classList.add("holding"); activeHold = api; api.btns.forEach(function (b) { b.setAttribute("aria-pressed", "true"); });
        },
        end: function () {
          if (!st) return; var r = rawV.currentTime, v = st.v, was = st.was, t0 = st.t0; st = null;
          rawV.pause(); rawV.hidden = true; stage.classList.remove("holding"); activeHold = null; api.btns.forEach(function (b) { b.setAttribute("aria-pressed", "false"); });
          var back = t0 < OFF && !mapOut ? t0 : (mapOut || fromRaw)(r, t0);
          try { v.currentTime = Math.max(0, back); } catch (e) {}
          if (was) play(v);
        },
        btns: []
      };
      return api;
    }
    function holdButton(api, dark) {
      var b = mk("button", "holdb", '<i class="hico"></i>' + TT("按住看原始素材", "Hold for the original") + '<kbd>R</kbd>'); b.type = "button"; b.setAttribute("aria-pressed", "false");
      if (dark) b.style.cssText = "";
      var on = function (e) { e.preventDefault(); api.start(); }, off = function () { api.end(); };
      b.addEventListener("pointerdown", on); b.addEventListener("pointerup", off); b.addEventListener("pointercancel", off); b.addEventListener("pointerleave", off);
      b.addEventListener("keydown", function (e) { if ((e.key === " " || e.key === "Enter") && !e.repeat) { e.preventDefault(); api.start(); } });
      b.addEventListener("keyup", function (e) { if (e.key === " " || e.key === "Enter") api.end(); });
      b.addEventListener("contextmenu", function (e) { e.preventDefault(); });
      api.btns.push(b); return b;
    }
    var holders = [];                                          // [api, isActive()]
    document.addEventListener("keydown", function (e) {
      if (e.key !== "r" && e.key !== "R") return; if (e.repeat || /^(TEXTAREA|INPUT)$/.test(e.target.tagName) || e.metaKey || e.ctrlKey) return;
      for (var i = 0; i < holders.length; i++) if (holders[i][1]()) { e.preventDefault(); holders[i][0].start(); return; }
    });
    document.addEventListener("keyup", function (e) { if ((e.key === "r" || e.key === "R") && activeHold) activeHold.end(); });
    window.addEventListener("blur", function () { if (activeHold) activeHold.end(); });

    /* ---------- edit tags flashed while the cut plays ---------- */
    function tagger(v, layer) {
      var last = -1, live = [];
      function show(txt) {
        var s = mk("span", "", ""); s.textContent = txt; layer.appendChild(s); live.push(s);
        if (live.length > 3) { var o = live.shift(); o.remove(); }
        setTimeout(function () { s.classList.add("out"); setTimeout(function () { s.remove(); live = live.filter(function (x) { return x !== s; }); }, 380); }, 1500);
      }
      function tick() {
        var t = v.currentTime;
        if (t < last - 0.3) last = t - 0.01;                 // looped / sought back
        if (RV && !v.paused) {
          var hits = RV.decisions.filter(function (d) { return d.t > last && d.t <= t + 0.05; });
          var words = []; hits.forEach(function (d) { var w = EN ? d.en : d.zh; if (words.indexOf(w) < 0) words.push(w); });
          if (words.length) show(words.slice(0, 2).join(" · ") + (words.length > 2 ? " +" + (words.length - 2) : ""));
        }
        last = t + 0.05; if (!v.paused) requestAnimationFrame(tick);
      }
      v.addEventListener("play", function () { last = v.currentTime - 0.01; requestAnimationFrame(tick); });
      v.addEventListener("seeked", function () { last = v.currentTime; });
    }

    /* ---------- the reveal overlay ---------- */
    var rv = mk("div", "rv"); rv.setAttribute("role", "dialog"); rv.setAttribute("aria-modal", "true"); rv.setAttribute("aria-label", TT("成片", "Your edit"));
    document.body.appendChild(rv);
    var statsHTML = '<b>' + TOTAL.toFixed(1) + 's</b> · <b>' + B.length + '</b> ' + TT("拍", "beats") + (NEDITS ? ' · <b>' + NEDITS + '</b> ' + TT("個剪輯決定", "edits") : "");
    var hv = null, hapi = null, rvOpen = false;
    function closeRv() { rvOpen = false; rv.classList.remove("show"); document.body.style.overflow = ""; if (hv) hv.pause(); if (activeHold) activeHold.end(); }
    function openRv(phase) {
      rvOpen = true; rv.classList.add("show"); document.body.style.overflow = "hidden"; if (mainV) mainV.pause();
      if (phase === "end") return endPhase();
      var chg = (D.changes && D.changes.length && D.version > 1) ? '<ul class="rv-chg">' + D.changes.map(function (x) { return "<li>" + TT("第 " + esc(x.beat) + " 拍：", "Beat " + esc(x.beat) + ": ") + esc(x.note) + "</li>"; }).join("") + "</ul>" : "";
      rv.innerHTML = '<button class="rv-x" type="button" aria-label="' + TT("關閉", "Close") + '">✕</button><div class="rv-in"><div class="rv-intro">' +
        '<div class="rv-kick">HEINIU EDIT · V' + D.version + '</div>' +
        '<h1>' + (D.version > 1 ? TT("第 " + D.version + " 版剪好了。", "Version " + D.version + " is ready.") : TT("影片剪好了。", "Your edit is ready.")) + '</h1>' +
        '<p class="stats">' + statsHTML + '</p>' + chg +
        '<p class="sub">' + TT("看一次就好。哪裡感覺不對，再停下來告訴我們。", "Watch it once. Stop us anywhere something feels wrong.") + '</p>' +
        '<button class="rv-go" type="button" id="rvGo">▶ ' + TT("看成片", "Watch the cut") + '</button>' +
        '<button class="rv-link" type="button" id="rvSkip">' + TT("直接逐拍審片", "Skip to the beats") + '</button></div></div>';
      rv.querySelector(".rv-x").onclick = function () { markWatched(); closeRv(); };
      $("rvSkip").onclick = function () { markWatched(); closeRv(); };
      $("rvGo").onclick = watchPhase;
    }
    function watchPhase() {
      rv.innerHTML = '<button class="rv-x" type="button" aria-label="' + TT("關閉", "Close") + '">✕</button><div class="rv-in"><div class="rv-watch">' +
        '<div class="hstage" id="rvStage"><video id="rvV" playsinline preload="auto"></video><div class="tags" id="rvTags"></div><div class="bar2"><i id="rvBar"></i></div></div>' +
        '<div class="rv-row" id="rvRow"><button class="rv-link" type="button" id="rvEnd">' + TT("跳到最後", "Skip to the end") + '</button></div></div></div>';
      rv.querySelector(".rv-x").onclick = function () { markWatched(); closeRv(); };
      hv = $("rvV"); hv.src = VSRC; tagger(hv, $("rvTags"));
      hapi = holdable($("rvStage"), function () { return hv; });
      if (hapi) { $("rvRow").insertBefore(holdButton(hapi), $("rvEnd")); holders.unshift([hapi, function () { return rvOpen && !!$("rvV"); }]); }
      hv.addEventListener("timeupdate", function () { var b = $("rvBar"); if (b) b.style.width = (100 * hv.currentTime / (hv.duration || TOTAL)) + "%"; });
      hv.addEventListener("ended", function () { markSeenAll(); endPhase(); });
      hv.addEventListener("click", function () { if (hv.paused) play(hv); else hv.pause(); });
      $("rvEnd").onclick = function () { markWatched(); endPhase(); };
      play(hv);
    }
    function endPhase() {
      if (hv) hv.pause(); holders = holders.filter(function (h) { return h[0] !== hapi; });
      var R = (RV && RV.receipt) || [], P = (RV && RV.biggest) || [];
      rv.innerHTML = '<button class="rv-x" type="button" aria-label="' + TT("關閉", "Close") + '">✕</button><div class="rv-in"><div class="rv-end">' +
        '<div><div class="rv-kick">' + TT("這一版做了什麼", "WHAT CHANGED") + '</div><h2>' + statsHTML.replace(/<\/?b>/g, "") + '</h2></div>' +
        (R.length ? '<ul class="receipt">' + R.map(function (x, k) { return '<li style="animation-delay:' + (k * 70) + 'ms">' + esc(EN ? x.en : x.zh) + '</li>'; }).join("") + '</ul>' : '') +
        (P.length ? '<div><button class="rv-link" type="button" id="rvBig" style="padding-left:0;color:#ff8a45">' + TT("看最大的 " + P.length + " 個改變 →", "See the " + P.length + " biggest changes →") + '</button>' +
          '<div class="pairs" id="rvPairs" hidden>' + P.map(function (p) {
            return '<div class="pair"><div class="ims"><figure><img alt="" src="' + p.before + '"><figcaption>' + TT("原始", "ORIGINAL") + '</figcaption></figure>' +
              '<figure class="after"><img alt="" src="' + p.after + '"><figcaption>' + TT("成片", "EDIT") + '</figcaption></figure></div>' +
              '<div class="cap">' + esc(EN ? p.en : p.zh) + '<span>' + fmt(p.t) + TT(" · 第 " + p.beat + " 拍", " · beat " + p.beat) + '</span></div></div>';
          }).join("") + '</div></div>' : '') +
        '<div class="rv-acts"><button class="btn ok" type="button" id="rvShip">' + (H.hasFix() ? TT("送出修改", "Send my changes") : TT("可以了，輸出完整版", "Ship it")) + '</button>' +
          '<button class="btn ghost" type="button" id="rvRev">' + TT("逐拍看 " + B.length + " 拍", "Review " + B.length + " beats") + '</button>' +
          '<button class="rv-link" type="button" id="rvAgain">↺ ' + TT("再看一次", "Watch again") + '</button></div>' +
        '<p class="rv-note">' + TT("「可以了」＝每一拍都 OK，Claude 會輸出 1080×1920 完整版（約 1–4 分鐘）。", "Ship it = every beat OK; Claude renders the 1080×1920 video (about 1–4 minutes).") + '</p>' +
        '</div></div>';
      rv.querySelector(".rv-x").onclick = closeRv;
      if ($("rvBig")) $("rvBig").onclick = function () { var p = $("rvPairs"); p.hidden = !p.hidden; };
      $("rvAgain").onclick = function () { watchPhase(); };
      $("rvRev").onclick = function () { closeRv(); openFocus(0); };
      $("rvShip").onclick = function () {
        if (!H.hasFix()) B.forEach(function (b) { if (!S.st[b.n]) S.st[b.n] = "ok"; });
        H.save(); H.refresh(); closeRv(); H.deliver(H.hasFix() ? "fix" : "approve");
      };
    }

    /* ---------- focus: one beat in a big player ---------- */
    var fx = mk("div", "fx"); fx.setAttribute("role", "dialog"); fx.setAttribute("aria-modal", "true"); fx.setAttribute("aria-label", TT("逐拍審片", "Beat review"));
    fx.innerHTML = '<div class="fx-top"><span class="n" id="fxN"></span><span class="lab" id="fxLab"></span><button class="x" type="button" id="fxX" aria-label="' + TT("關閉", "Close") + '">✕</button></div>' +
      '<div class="fx-in"><div class="fx-col"><div class="hstage" id="fxStage"><video id="fxV" playsinline preload="auto"></video><video id="fxA" playsinline loop preload="auto" hidden style="position:absolute;inset:0;width:100%;height:100%;object-fit:cover"></video></div><div class="rv-row" id="fxRow"></div></div>' +
      '<div class="fx-side"><blockquote id="fxQ"></blockquote><p class="fx-why" id="fxWhy"></p><div class="fx-alts" id="fxAlts"></div>' +
      '<div class="fx-verdict"><button class="keep" type="button" id="fxKeep">✓ ' + TT("這拍 OK", "Keep") + '</button><button type="button" id="fxChange">✎ ' + TT("要改", "Change") + '</button></div>' +
      '<p class="fx-state" id="fxState"></p>' +
      '<button class="fx-cut" type="button" id="fxCut">✂ ' + TT("整拍刪掉", "Remove this beat") + '</button>' +
      '<div class="fx-nav"><button type="button" id="fxPrev" aria-label="' + TT("上一拍", "Previous beat") + '">‹</button><span id="fxPos"></span><button type="button" id="fxNext" aria-label="' + TT("下一拍", "Next beat") + '">›</button></div></div></div>';
    document.body.appendChild(fx);
    var fV = $("fxV"), fA = $("fxA"), fi = 0, fOpen = false, fAlt = null;
    if (VSRC) fV.src = VSRC;
    fV.addEventListener("timeupdate", function () { var b = B[fi]; if (fOpen && !fAlt && b && fV.currentTime >= b.end - 0.04) { fV.currentTime = b.start + 0.01; } });
    var fapi = holdable($("fxStage"), function () { return fAlt ? fA : fV; },
      function (t) { return toRaw(fAlt ? B[fi].start + t : t); },
      function (r, t0) { var e = fromRaw(r); if (fAlt) return Math.max(0, Math.min(e - B[fi].start, (fA.duration || 99) - 0.05)); return Math.max(B[fi].start, Math.min(e, B[fi].end - 0.05)); });
    if (fapi) { $("fxRow").appendChild(holdButton(fapi)); holders.push([fapi, function () { return fOpen; }]); }
    function curAlt(b) { var d = (S.dir || {})[b.n]; return d && d.alt ? d.alt : null; }
    function paintFocus() {
      var b = B[fi], st = S.st[b.n] || "", d = (S.dir || {})[b.n] || {};
      $("fxN").textContent = TT("第 " + b.n + " 拍 / " + B.length, "BEAT " + b.n + " / " + String(B.length).padStart(2, "0"));
      $("fxLab").textContent = L(b, "shot") || ""; $("fxPos").textContent = fmt(b.start) + "–" + fmt(b.end);
      $("fxQ").textContent = TT("「", "“") + b.line + TT("」", "”");
      var why = L(b, "why"); $("fxWhy").hidden = !why; $("fxWhy").innerHTML = "<b>" + TT("為什麼這樣剪：", "Why: ") + "</b>" + esc(why || "");
      var alts = b.alts || [];
      $("fxAlts").innerHTML = alts.length ? '<span class="altk">' + TT("這一刻的其他剪法", "OTHER WAYS TO CUT THIS MOMENT") + '</span><div class="opts" role="radiogroup">' +
        alts.map(function (o) { var on = (curAlt(b) || "now") === o.id; return '<button type="button" role="radio" data-a="' + esc(o.id) + '" aria-pressed="' + on + '" aria-checked="' + on + '">' + esc(L(o, "name")) + '</button>'; }).join("") +
        '</div><p class="altd" id="fxAltD"></p>' : "";
      var o = alts.filter(function (x) { return x.id === (curAlt(b) || "now"); })[0]; if ($("fxAltD")) $("fxAltD").textContent = o ? (L(o, "desc") || "") : "";
      $("fxKeep").setAttribute("aria-pressed", st === "ok"); $("fxChange").setAttribute("aria-pressed", st === "fix");
      var msgs = []; if (d.cut) msgs.push(TT("這拍會被刪掉", "This beat will be removed")); if (d.trim) msgs.push(TT("會照剪輯師建議修短", "Will use the editor’s trim"));
      if (d.alt) msgs.push(TT("改用：", "Switching to: ") + (o ? L(o, "name") : d.alt));
      $("fxState").textContent = msgs.join(" · "); $("fxCut").textContent = d.cut ? TT("↺ 留下這拍", "↺ Keep this beat after all") : "✂ " + TT("整拍刪掉", "Remove this beat");
      $("fxPrev").disabled = fi === 0; $("fxNext").disabled = fi === B.length - 1;
    }
    function showBeat(i, auto) {
      fi = i; var b = B[i]; H.setCur(i, false);
      var a = curAlt(b), o = a ? (b.alts || []).filter(function (x) { return x.id === a; })[0] : null;
      if (activeHold) activeHold.end();
      if (o) { fAlt = o; fV.pause(); fA.src = o.video; fA.hidden = false; play(fA); }
      else { fAlt = null; fA.pause(); fA.hidden = true; if (VSRC) { try { fV.currentTime = b.start + 0.01; } catch (e) {} if (auto !== false) play(fV); } }
      paintFocus();
    }
    function openFocus(i) { if (!B.length) return; fOpen = true; fx.classList.add("show"); document.body.style.overflow = "hidden"; if (mainV) mainV.pause(); showBeat(i || 0); }
    function closeFocus() { fOpen = false; fx.classList.remove("show"); document.body.style.overflow = ""; fV.pause(); fA.pause(); if (activeHold) activeHold.end(); }
    H.openFocus = openFocus;
    $("fxX").onclick = closeFocus;
    $("fxPrev").onclick = function () { if (fi > 0) showBeat(fi - 1); };
    $("fxNext").onclick = function () { if (fi < B.length - 1) showBeat(fi + 1); };
    $("fxAlts").addEventListener("click", function (e) {
      var t = e.target.closest("[data-a]"); if (!t) return; var b = B[fi], card = H.card(b.n);
      var cb = card && card.querySelector('[data-alt="' + t.dataset.a + '"]'); if (cb) cb.click();         // same state as the card
      var o = (b.alts || []).filter(function (x) { return x.id === t.dataset.a; })[0];
      if (activeHold) activeHold.end();
      if (o && o.id !== "now") { fAlt = o; fV.pause(); fA.src = o.video; fA.hidden = false; play(fA); }
      else { fAlt = null; fA.pause(); fA.hidden = true; try { fV.currentTime = b.start + 0.01; } catch (e2) {} play(fV); }
      paintFocus();
    });
    $("fxKeep").onclick = function () {
      var b = B[fi]; S.st[b.n] = "ok"; H.save(); H.refresh();
      if (fi < B.length - 1) showBeat(fi + 1);
      else { closeFocus(); var s = $("status"); if (s) s.textContent = TT("每一拍都看過了。", "Every beat checked."); var sd = $("send"); if (sd) sd.focus(); }
    };
    $("fxChange").onclick = function () {
      var b = B[fi]; S.st[b.n] = "fix"; H.save(); H.refresh(); closeFocus();
      var card = H.card(b.n); if (card) { card.scrollIntoView({ block: "center", behavior: "smooth" }); setTimeout(function () { var ta = card.querySelector("textarea"); if (ta) ta.focus(); }, 350); }
    };
    $("fxCut").onclick = function () { var card = H.card(B[fi].n); var cb = card && card.querySelector(".cutb"); if (cb) cb.click(); setTimeout(paintFocus, 30); };
    document.addEventListener("keydown", function (e) {
      if (!fOpen || /^(TEXTAREA|INPUT)$/.test(e.target.tagName)) return;
      if (e.key === "Escape") closeFocus();
      if (e.key === "ArrowRight" && fi < B.length - 1) { e.preventDefault(); e.stopPropagation(); showBeat(fi + 1); }
      if (e.key === "ArrowLeft" && fi > 0) { e.preventDefault(); e.stopPropagation(); showBeat(fi - 1); }
      if (e.key === " ") { e.preventDefault(); e.stopPropagation(); var v = fAlt ? fA : fV; if (v.paused) play(v); else v.pause(); }
    }, true);
    document.addEventListener("keydown", function (e) { if (rvOpen && e.key === "Escape") { markWatched(); closeRv(); } });

    /* ---------- the editor pushes back (only on beats Claude marked with "guard") ---------- */
    var gd = mk("div", "gd"); gd.setAttribute("role", "dialog"); gd.setAttribute("aria-modal", "true"); document.body.appendChild(gd);
    H.onGuard = function (b, cb) {
      var g = b.guard || {}, trim = g.kind === "trim";
      gd.innerHTML = '<div class="gd-card"><div class="k">' + TT("剪輯師的意見", "EDITOR’S NOTE") + ' · ' + TT("第 " + b.n + " 拍", "BEAT " + b.n) + '</div>' +
        '<h3>' + (trim ? TT("我會修短，不會整拍刪掉。", "I’d change it, not remove it.") : TT("我會留著這拍。", "I’d keep this.")) + '</h3>' +
        '<p>' + esc(L(g, "why") || "") + '</p><div class="row">' +
        (trim ? '<button class="btn" type="button" data-c="trim">' + TT("用你的修法", "Use my cut") + '</button>' : '<button class="btn" type="button" data-c="keep">' + TT("留著", "Keep it") + '</button>') +
        '<button class="btn ghost" type="button" data-c="remove">' + TT("還是刪掉", "Remove anyway") + '</button></div></div>';
      gd.classList.add("show");
      gd.onclick = function (e) {
        var t = e.target.closest("[data-c]"); if (!t && e.target !== gd) return;
        gd.classList.remove("show"); cb(t ? t.dataset.c : "keep"); if (fOpen) setTimeout(paintFocus, 30);
      };
      var first = gd.querySelector("[data-c]"); if (first) first.focus();
    };
    document.addEventListener("keydown", function (e) { if (e.key === "Escape" && gd.classList.contains("show")) { gd.classList.remove("show"); } });

    /* ---------- main room: hero actions, hold on the stage, big-player buttons, finishing folded ---------- */
    if (!H.PICK) {
      var intro = document.querySelector(".intro");
      if (!D.delivered) {
        intro.querySelector("h1").innerHTML = D.version > 1 ? TT("第 " + D.version + " 版<em>剪好了</em>", "Version " + D.version + " is <em>ready</em>") : TT("影片<em>剪好了</em>", "Your edit is <em>ready</em>");
        intro.querySelector("p").textContent = TT("看一次就好。哪裡感覺不對，停下來說一句；或逐拍看，每一拍按 OK 或要改。", "Watch it once. Stop us anywhere something feels wrong — or go beat by beat and keep or change each one.");
      }
      if (H.hasVideo) {
        var ha = mk("div", "heroacts");
        ha.innerHTML = '<button type="button" class="main" id="hxWatch">▶ ' + TT("看成片", "Watch the cut") + '</button>' + (RV ? '<button type="button" id="hxWhat">' + TT("這一版做了什麼", "What changed") + '</button>' : '') +
          '<button type="button" id="hxFocus">⤢ ' + TT("大畫面逐拍看", "Review beat by beat") + '</button>';
        intro.insertBefore(ha, $("flow"));
        $("hxWatch").onclick = function () { openRv("intro"); watchPhase(); };
        if ($("hxWhat")) $("hxWhat").onclick = function () { openRv("end"); };
        $("hxFocus").onclick = function () { openFocus(0); };
        B.forEach(function (b, i) {
          var card = H.card(b.n), vd = card && card.querySelector(".verdict"); if (!vd) return;
          var bb = mk("button", "bigb", "⤢ " + TT("大畫面", "Big")); bb.type = "button"; bb.onclick = function (e) { e.stopPropagation(); openFocus(i); };
          vd.insertBefore(bb, vd.children[1] || null);
        });
        var sapi = holdable($("screen"), function () { return mainV; });
        if (sapi) { var ctl = document.querySelector(".controls"); var hb = holdButton(sapi); hb.style.justifySelf = "start"; ctl.appendChild(hb); holders.push([sapi, function () { return !rvOpen && !fOpen; }]); }
      }
      var fin = $("finish");
      if (fin && H.FIN && !fin.hidden) {
        fin.classList.add("folded");
        var cnt = (fin.querySelector(".fscore b") || {}).textContent || "";
        var DEN = { calm: TT("安靜", "Calm"), balanced: TT("平衡", "Balanced"), high: TT("豐富", "Rich") }, KITN = { cinematic: TT("電影感音效", "Cinematic sound"), punchy: TT("俐落音效", "Crisp sound"), subtle: TT("安靜音效", "Quiet sound") };
        var ye = mk("div", "yedit");
        ye.innerHTML = '<span class="k">' + TT("你的剪輯", "YOUR EDIT") + '</span><span class="ln">' + esc([D.style ? H.styleName(D.style) : "", DEN[H.fv("visual_intensity")] || "", KITN[H.fv("kit")] || ""].filter(Boolean).join(" · ")) +
          (cnt ? ' <i>· ' + TT(cnt + " 項成片質感已加上", cnt + " finishing choices applied") + '</i>' : '') + '</span><button type="button" id="yeBtn" aria-expanded="false">' + TT("看我們做了什麼 ↓", "See what we did ↓") + '</button>';
        fin.parentNode.insertBefore(ye, fin);
        $("yeBtn").onclick = function () { var open = fin.classList.toggle("folded") === false; this.setAttribute("aria-expanded", String(open)); this.textContent = open ? TT("收起 ↑", "Fold away ↑") : TT("看我們做了什麼 ↓", "See what we did ↓"); };
      }
    }

    /* ---------- direct the editor: a sentence → the editor's plan → a new version (a real render) ---------- */
    var dockIn = document.querySelector(".dock .in"), sample = null;
    if (!H.PICK && dockIn) {
      var form = mk("form", "ask"); form.setAttribute("autocomplete", "off");
      form.innerHTML = '<input id="askq" maxlength="240" placeholder="' + TT("哪裡感覺不對？說一句，例如：開頭再兇一點", "What should feel different? e.g. make the first 5 seconds more aggressive") + '" aria-label="' + TT("告訴剪輯師", "Tell the editor") + '"><button type="submit">' + TT("問剪輯師", "Ask the editor") + '</button>';
      var panel = mk("div", "askp"); panel.hidden = true; panel.setAttribute("role", "status");
      dockIn.insertBefore(panel, dockIn.firstChild); dockIn.insertBefore(form, panel.nextSibling);
      if (window.claude && typeof window.claude.use === "function") window.claude.use("sample").then(function (s) { sample = s; }).catch(function () {});
      var unlight = function () { document.querySelectorAll(".beat.lit, .scrub .s.lit").forEach(function (x) { x.classList.remove("lit"); }); };
      var light = function (ns) { unlight(); var segs = document.querySelectorAll(".scrub .s"); ns.forEach(function (n) { var i = B.findIndex(function (b) { return +b.n === +n; }); if (i < 0) return; var c = H.card(B[i].n); if (c) c.classList.add("lit"); if (segs[i]) segs[i].classList.add("lit"); }); };
      var ctlr = null;
      function sendPlan(q, plan) {
        (plan || []).forEach(function (p) { var b = B.filter(function (x) { return +x.n === +p.n; })[0]; if (!b) return; var prev = (S.note[b.n] || "").trim(); S.note[b.n] = (prev ? prev + TT("；", "; ") : "") + p.plan; S.st[b.n] = "fix"; var ta = document.getElementById("t" + b.n); if (ta) ta.value = S.note[b.n]; });
        S.direction = q; H.save(); H.refresh(); panel.hidden = true; unlight(); $("askq").value = ""; H.deliver("fix");
      }
      function ownWords(q) {
        panel.hidden = false;
        panel.innerHTML = '<span class="k">' + TT("給剪輯師", "TO THE EDITOR") + '</span><p class="reply">' + TT("會把這句原話交給剪輯師：", "This goes to the editor as you wrote it:") + ' “' + esc(q) + '”</p>' +
          '<p class="honest">' + TT("現在還沒有任何改變。送出後會重算新的一版（大約一分鐘），改過的拍會標示出來。", "Nothing has changed yet. Sending starts a new version (about a minute); the changed beats will be marked.") + '</p>' +
          '<div class="row"><button class="btn" type="button" id="askSend">' + TT("送給剪輯師", "Send to the editor") + '</button><button class="btn ghost" type="button" id="askX">' + TT("取消", "Cancel") + '</button></div>';
        $("askSend").onclick = function () { sendPlan(q, []); }; $("askX").onclick = function () { panel.hidden = true; };
      }
      form.addEventListener("submit", async function (e) {
        e.preventDefault(); var q = $("askq").value.trim(); if (!q) return;
        if (!sample) return ownWords(q);
        if (ctlr) ctlr.abort(); ctlr = new AbortController();
        panel.hidden = false; panel.innerHTML = '<span class="k">' + TT("剪輯師", "THE EDITOR") + '</span><p class="think">' + TT("正在看這 " + B.length + " 拍", "Reading your " + B.length + " beats") + '</p><div class="row"><button class="btn ghost" type="button" id="askStop">' + TT("停止", "Stop") + '</button></div>';
        $("askStop").onclick = function () { ctlr.abort(); panel.hidden = true; };
        var lines = B.map(function (b) {
          return b.n + " · " + b.start.toFixed(1) + "–" + b.end.toFixed(1) + "s · " + (b.label || "-") + " · on screen: " + (b.acts_en || b.acts || []).filter(function (a) { return !/^(Why it|為什麼這樣剪)/.test(a); }).slice(0, 4).join("; ") +
            " · says: \"" + b.line + "\"" + (b.why ? " · why: " + (b.why_en || b.why) : "") + (b.guard ? " · KEEP-GUARD: " + (b.guard.why_en || b.guard.why || "") : "") + (S.st[b.n] === "ok" ? " · creator marked OK" : "");
        }).join("\n");
        var prompt = "You are the editor of a short vertical talking-head video (9:16, " + TOTAL.toFixed(1) + "s, " + B.length + " beats). The captions and the video stay in the speaker's language. " +
          (TZ ? "It opens with a " + OFF.toFixed(1) + "s result-first teaser (a moment from beat " + (M[0][4] + 1) + ") before beat 01. " : "") +
          "The creator watched the rough cut and wrote: \"" + q + "\"\n\nBeats (number · time · visual label · what is on screen · spoken line · why it is edited this way):\n" + lines + "\n\n" +
          "Decide which beats to change (usually 1–3) and exactly how, using things a video editor can do: trim or remove lines, pace, punch-ins, captions, big words, picture cards, proof cutaways of real material, diagrams, transitions, sound. " +
          "Never invent footage, screenshots or results the creator has not provided. If part of the request would hurt the video (for example cutting a setup the payoff depends on, or a beat marked KEEP-GUARD), say so plainly and propose the better change instead. " +
          "Write in " + (EN ? "English" : "Traditional Chinese (Taiwan)") + ". Reply with only JSON: {\"reply\": \"one or two sentences to the creator, as the editor, first person\", \"beats\": [{\"n\": 2, \"plan\": \"one concrete sentence\"}], \"pushback\": \"optional one sentence, empty if you agree\"}";
        try {
          var r = await sample.json(prompt, { modelTier: "quick", signal: ctlr.signal });
          var plan = Array.isArray(r && r.beats) ? r.beats.filter(function (p) { return p && p.n && p.plan; }).slice(0, 6) : [];
          light(plan.map(function (p) { return p.n; }));
          panel.innerHTML = '<span class="k">' + TT("剪輯師的計畫", "THE EDITOR’S PLAN") + '</span>' + (r.reply ? '<p class="reply">' + esc(r.reply) + '</p>' : '') +
            (r.pushback ? '<p class="push">' + esc(r.pushback) + '</p>' : '') +
            (plan.length ? '<ul>' + plan.map(function (p) { return '<li><b>' + TT("第 " + String(p.n).padStart(2, "0") + " 拍", "Beat " + String(p.n).padStart(2, "0")) + '</b> ' + esc(p.plan) + '</li>'; }).join("") + '</ul>' : '') +
            '<p class="honest">' + TT("現在還沒有任何改變。送出後剪輯師會照這個計畫重算新的一版（大約一分鐘），改過的拍會標示出來。", "Nothing has changed yet. Sending starts a new version built from this plan (about a minute); the changed beats will be marked.") + '</p>' +
            '<div class="row"><button class="btn" type="button" id="askSend">' + TT("照這樣改", "Send to the editor") + '</button><button class="btn ghost" type="button" id="askX">' + TT("取消", "Cancel") + '</button></div>';
          $("askSend").onclick = function () { sendPlan(q, plan); }; $("askX").onclick = function () { panel.hidden = true; unlight(); };
        } catch (err) {
          if (err && err.code === "cancelled") return;
          if (err && /^(not_granted|sampling_disabled|not_declared|capability_disabled|capability_removed)$/.test(err.code)) sample = null;
          ownWords(q);
        }
      });
    }

    H.refresh();
    /* ---------- first visit: the reveal opens by itself ---------- */
    if (RV && H.hasVideo && !H.PICK && !D.delivered && !H.pending() && !watched) openRv("intro");
  }
  if (window.HN) boot(); else document.addEventListener("hn-ready", boot);
})();
