/* Platform layer: the link between the interface and the Android app around it.
   The app (MainActivity) injects window.VIPTVAndroid, a Java bridge, and this file adds:
   - remote keys the WebView does not pass to the page (BACK, colour keys, media and channel
     keys), delivered by the app as keydown events with the codes of Core.KEY;
   - the on-screen keyboard: OK on a text field opens it (the app is told when a field has focus);
   - exit;
   - NativeVideo: an element with the HTMLVideoElement API used by js/player.js, played by
     ExoPlayer (Media3) under or over the WebView, so HLS, MPEG-TS, H.265 and Dolby audio go
     through the device's hardware decoders.
   Opened in a desktop browser (development, tests) there is no bridge and nothing here is active. */
(function (window, document) {
  'use strict';
  var bridge = window.VIPTVAndroid || null;
  var P = { android: !!bridge };
  window.VIPTVPlatform = P;
  if (!bridge) { P.exit = function () { return false; }; return; }

  function call(fn) {
    try { return fn(); } catch (e) { if (window.console) console.warn('VIPTVAndroid: ' + (e && e.message)); }
    return undefined;
  }
  P.exit = function () { call(function () { bridge.exit(); }); return true; };
  P.hideKeyboard = function () { call(function () { bridge.hideKeyboard(); }); };

  /* ---------- Remote keys from the app ---------- */
  function keydown(code) {
    var e;
    try { e = new KeyboardEvent('keydown', { bubbles: true, cancelable: true }); }
    catch (_) { e = document.createEvent('Event'); e.initEvent('keydown', true, true); }
    /* keyCode cannot be set through the constructor: an own getter shadows the prototype's. */
    try {
      Object.defineProperty(e, 'keyCode', { get: function () { return code; } });
      Object.defineProperty(e, 'which', { get: function () { return code; } });
    } catch (_) {}
    return e;
  }
  /* Returns 'ok' so the app knows the page handled the key (it closes the app when the page
     never loaded and BACK finds nothing to call). */
  P.key = function (code) {
    var target = document.activeElement || document.body || document.documentElement;
    target.dispatchEvent(keydown(code));
    return 'ok';
  };

  /* Colour keys as a menu (OK held down on the remote, see MainActivity): the chosen key is then
     sent to the element that had the focus, exactly as if it had been pressed. */
  P.colorMenu = function () {
    var UI = window.VIPTVUI, I18n = window.VIPTVI18n;
    if (!UI || !I18n || UI.dialogs.length) return 'busy';
    var t = I18n.t, rows = [[403, 'remote.red', 'hint.moveUp'], [404, 'remote.green', 'hint.favorite'], [405, 'remote.yellow', 'hint.replay'], [406, 'remote.blue', 'hint.remove']];
    UI.pick({ title: t('remote.colorKeys'), options: rows.map(function (r) { return { value: r[0], label: t(r[1]), detail: t(r[2]) }; }) }).then(function (code) {
      if (typeof code === 'number') setTimeout(function () { P.key(code); }, 0);
    });
    return 'ok';
  };

  /* ---------- On-screen keyboard ---------- */
  var NOT_TEXT = ['checkbox', 'radio', 'button', 'submit', 'reset', 'range', 'color', 'file', 'hidden', 'image'];
  function isTextField(el) {
    if (!el || el.disabled || el.readOnly) return false;
    if (el.tagName === 'TEXTAREA') return true;
    return el.tagName === 'INPUT' && NOT_TEXT.indexOf(String(el.getAttribute('type') || 'text').toLowerCase()) < 0;
  }
  document.addEventListener('focusin', function (e) { var on = isTextField(e.target); call(function () { bridge.fieldFocus(on); }); }, true);
  document.addEventListener('focusout', function () { call(function () { bridge.fieldFocus(false); }); }, true);

  /* ---------- NativeVideo ---------- */
  var videos = Object.create(null), seq = 0, fullOwner = 0;
  function setFull(id, on) {
    var el = document.documentElement, has = /\bnative-full\b/.test(el.className);
    if (on) { fullOwner = id; if (!has) el.className += ' native-full'; }
    else if (fullOwner === id) { fullOwner = 0; if (has) el.className = el.className.replace(/\s*\bnative-full\b/g, ''); }
  }
  function fire(el, type) {
    var e;
    try { e = new Event(type); } catch (_) { e = document.createEvent('Event'); e.initEvent(type, false, false); }
    el.dispatchEvent(e);
  }

  P.createVideo = function () {
    var el = document.createElement('div'), id = ++seq;
    var st = { src: '', loaded: false, paused: true, autoplay: false, muted: false, controls: false, time: 0, duration: NaN,
      buffered: 0, width: 0, height: 0, error: null, codecs: '', limit: '', audio: [], text: [], textSel: -1, metaSent: false,
      layoutKey: '', timer: 0, ended: false };
    el.className = 'native-video';
    videos[id] = el;

    function prop(name, get, set) { Object.defineProperty(el, name, { configurable: true, get: get, set: set }); }
    prop('src', function () { return st.src; }, function (v) { st.src = String(v || ''); });
    prop('paused', function () { return st.paused; });
    prop('ended', function () { return st.ended; });
    prop('seeking', function () { return false; });
    prop('autoplay', function () { return st.autoplay; }, function (v) { st.autoplay = !!v; });
    prop('controls', function () { return st.controls; }, function (v) { st.controls = !!v; });
    prop('muted', function () { return st.muted; }, function (v) {
      st.muted = !!v;
      if (st.loaded) call(function () { bridge.playerMute(id, st.muted); });
    });
    prop('currentTime', function () { return st.time; }, function (v) {
      v = Number(v);
      if (!isFinite(v) || v < 0) return;
      st.time = v;
      if (st.loaded) call(function () { bridge.playerSeek(id, Math.round(v * 1000)); });
    });
    prop('duration', function () { return st.duration; });
    prop('videoWidth', function () { return st.width; });
    prop('videoHeight', function () { return st.height; });
    prop('error', function () { return st.error; });
    prop('nativeCodecs', function () { return st.codecs; });
    prop('nativeLimit', function () { return st.limit; });
    prop('audioTracks', function () { return st.audio; });
    prop('textTracks', function () { return st.text; });
    prop('buffered', function () {
      var end = Math.max(st.time, st.buffered);
      return { length: st.loaded ? 1 : 0, start: function () { return st.time; }, end: function () { return end; } };
    });
    el.canPlayType = function () { return ''; };
    el.removeAttribute = function (name) {
      if (name === 'src') st.src = '';
      return HTMLElement.prototype.removeAttribute.call(el, name);
    };

    function start(play) {
      st.loaded = true; st.error = null; st.ended = false; st.metaSent = false;
      st.paused = !play;
      var format = el.getAttribute('data-format') || '';
      call(function () { bridge.playerLoad(id, JSON.stringify({ url: st.src, format: format, play: !!play, muted: st.muted })); });
      st.layoutKey = '';
      layout();
      clearInterval(st.timer);
      st.timer = setInterval(layout, 250);
    }
    function stop() {
      clearInterval(st.timer); st.timer = 0;
      setFull(id, false);
      if (!st.loaded) return;
      st.loaded = false; st.paused = true;
      call(function () { bridge.playerStop(id); });
    }
    el.play = function () {
      if (!st.src) return Promise.reject(new Error('no source'));
      if (!st.loaded) start(true);
      else if (st.paused) { st.paused = false; call(function () { bridge.playerPlay(id); }); }
      return Promise.resolve();
    };
    el.pause = function () {
      if (!st.loaded || st.paused) return;
      st.paused = true;
      call(function () { bridge.playerPause(id); });
      setTimeout(function () { if (videos[id]) fire(el, 'pause'); }, 0);
    };
    /* load(): restarts with the current source (autoplay decides whether it plays); with no
       source it stops the native player (js/player.js does this when it releases the element). */
    el.load = function () {
      if (st.loaded) stop();
      if (st.src) start(st.autoplay);
      else delete videos[id];
    };
    /* External subtitles (WebVTT text): added to the media item by the native player. */
    el.addSubtitles = function (vtt, label) {
      if (!st.loaded) return false;
      call(function () { bridge.playerAddSubtitle(id, String(vtt), String(label || '')); });
      return true;
    };

    /* Where the element is on screen. Full screen: the native video is drawn under the WebView and
       the page becomes transparent (class native-full). A smaller box (the Live preview): the native
       video is drawn over the WebView at the same place, and hidden while something covers it
       (a dialog, a message). */
    function unobstructed(r) {
      var pts = [[0.5, 0.5], [0.15, 0.15], [0.85, 0.15], [0.15, 0.85], [0.85, 0.85]], host = el.parentNode;
      for (var i = 0; i < pts.length; i++) {
        var hit = document.elementFromPoint(r.left + r.width * pts[i][0], r.top + r.height * pts[i][1]);
        if (!hit || !(hit === el || el.contains(hit) || (host && host.contains(hit)))) return false;
      }
      return true;
    }
    function layout() {
      if (!st.loaded) return;
      var attached = document.documentElement.contains(el), r = attached ? el.getBoundingClientRect() : null;
      var vw = window.innerWidth || 1, vh = window.innerHeight || 1;
      var visible = !!(r && r.width > 2 && r.height > 2 && !document.hidden);
      var full = visible && r.width >= vw * 0.95 && r.height >= vh * 0.9;
      if (visible && !full) visible = unobstructed(r);
      var cls = (el.parentNode && el.parentNode.className) || '';
      var fit = /\bfit-cover\b/.test(cls) ? 'cover' : /\bfit-fill\b/.test(cls) ? 'fill' : 'contain';
      var box = r ? [Math.round(r.left * 10) / 10, Math.round(r.top * 10) / 10, Math.round(r.width * 10) / 10, Math.round(r.height * 10) / 10] : [0, 0, 0, 0];
      var key = [visible ? 1 : 0, full ? 1 : 0, box.join(':'), vw, vh, fit].join(',');
      setFull(id, full);
      if (key === st.layoutKey) return;
      st.layoutKey = key;
      var spec = JSON.stringify({ visible: visible, full: full, x: box[0], y: box[1], w: box[2], h: box[3], vw: vw, vh: vh, fit: fit });
      call(function () { bridge.playerLayout(id, spec); });
    }

    /* Called right after the element moves (Live preview taken over by the full player), so the
       picture follows at once instead of at the next check. */
    el.relayout = function () { st.layoutKey = ''; layout(); };

    function tracks(d) {
      st.audio = (d.audio || []).map(function (a, n) {
        var tr = { id: String(n), kind: 'main', label: a.label || '', language: a.lang || '' }, on = !!a.on;
        Object.defineProperty(tr, 'enabled', { enumerable: true, get: function () { return on; }, set: function (v) {
          if (!v) { on = false; return; }
          if (on) return;
          st.audio.forEach(function (o) { if (o !== tr) o._off(); });
          on = true;
          call(function () { bridge.playerSelectTrack(id, 'audio', a.g, a.i); });
        } });
        tr._off = function () { on = false; };
        return tr;
      });
      st.textSel = -1;
      st.text = (d.text || []).map(function (s, n) {
        if (s.on) st.textSel = n;
        var tr = { kind: 'subtitles', label: s.label || '', language: s.lang || '' };
        Object.defineProperty(tr, 'mode', { enumerable: true, get: function () { return st.textSel === n ? 'showing' : 'disabled'; }, set: function (v) {
          if (v === 'showing') {
            if (st.textSel === n) return;
            st.textSel = n;
            call(function () { bridge.playerSelectTrack(id, 'text', s.g, s.i); });
          } else if (st.textSel === n) {
            st.textSel = -1;
            call(function () { bridge.playerSelectTrack(id, 'text', -1, -1); });
          }
        } });
        return tr;
      });
    }
    function times(d) {
      var duration = d.d < 0 ? Infinity : d.d, changed = duration !== st.duration && !(isNaN(duration) && isNaN(st.duration));
      st.time = d.t; st.buffered = d.b; st.width = d.w || 0; st.height = d.h || 0;
      if (changed) { st.duration = duration; if (st.metaSent) fire(el, 'durationchange'); }
    }
    el._event = function (type, d) {
      if (!st.loaded) return;
      d = d || {};
      if (type === 'meta') {
        times(d);
        if (!st.metaSent) { st.metaSent = true; fire(el, 'durationchange'); fire(el, 'loadedmetadata'); }
        layout();
      } else if (type === 'time') { times(d); fire(el, 'timeupdate'); }
      else if (type === 'playing') { st.paused = false; fire(el, 'playing'); }
      else if (type === 'waiting') fire(el, 'waiting');
      else if (type === 'paused') { if (!st.paused) { st.paused = true; fire(el, 'pause'); } }
      else if (type === 'ended') { st.paused = true; st.ended = true; fire(el, 'ended'); }
      else if (type === 'error') { st.error = { code: d.code || 4, message: String(d.msg || '') }; fire(el, 'error'); }
      else if (type === 'tracks') tracks(d);
      else if (type === 'codecs') { st.codecs = String(d.s || ''); st.limit = String(d.limit || ''); }
    };
    return el;
  };
  /* Events from the native player: session id, type, data. */
  P._ev = function (id, type, data) {
    var el = videos[id];
    if (el && el._event) el._event(type, data);
  };
}(window, document));
